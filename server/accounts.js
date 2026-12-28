// Accounts, saves and the leaderboard, in one SQLite-backed object.
import { DurableObject } from 'cloudflare:workers'

const WEEK = 7 * 864e5, SESSION = 12 * WEEK
const FIELDS = ['lap', 'r1', 'r2', 'r3', 'r4', 'r5'], MIN_TIME = 30000, MAX_TIME = 3600000
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('')
const bytes = h => new Uint8Array(h.match(/../g).map(x => parseInt(x, 16)))
const random = n => hex(crypto.getRandomValues(new Uint8Array(n)))
const sha = async s => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))
async function derive(password, salt) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(password.normalize('NFC')), 'PBKDF2', false, ['deriveBits'])
  return hex(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: bytes(salt), iterations: 100000 }, key, 256))
}
function equal(a, b) { let d = a.length ^ b.length; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0 }
const json = (data, status = 200, headers = {}) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ...headers } })

export class Accounts extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env)
    this.sql = ctx.storage.sql
    this.sql.exec(`CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, hash TEXT NOT NULL, created INTEGER NOT NULL, rev INTEGER NOT NULL DEFAULT 0, save TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, uid TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tries (k TEXT PRIMARY KEY, n INTEGER NOT NULL, until INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS board (uid TEXT PRIMARY KEY, nickname TEXT NOT NULL, lap INTEGER, r1 INTEGER, r2 INTEGER, r3 INTEGER, r4 INTEGER, r5 INTEGER);`)
  }
  #one(q, ...a) { return this.sql.exec(q, ...a).toArray()[0] }

  /** At most `max` counted events per key in 10 minutes. Stored, because this object is unloaded when idle. */
  #blocked(key, max) { return (this.#one('SELECT n FROM tries WHERE k = ? AND until > ?', key, Date.now())?.n || 0) >= max }
  #count(key) {
    const t = Date.now()
    this.sql.exec('DELETE FROM tries WHERE until <= ?', t)
    this.sql.exec('INSERT INTO tries VALUES (?, 1, ?) ON CONFLICT (k) DO UPDATE SET n = n + 1', key, t + 6e5)
  }

  async fetch(req) {
    const url = new URL(req.url), route = req.method + ' ' + url.pathname.slice(5), ip = req.headers.get('CF-Connecting-IP') || 'local'
    let body = {}
    if (req.method !== 'GET') {
      const raw = await req.text()
      if (raw.length > 20000) return json({ error: 'too_big' }, 413)
      try { body = JSON.parse(raw || '{}') } catch { return json({ error: 'bad_request' }, 400) }
      if (!body || typeof body !== 'object') return json({ error: 'bad_request' }, 400)
    }
    const cookie = (secure => (token, age) => ({ 'Set-Cookie': `session=${token}; Path=/api; HttpOnly; SameSite=Strict; Max-Age=${age}${secure ? '; Secure' : ''}` }))(url.protocol === 'https:')
    const token = /(?:^|;\s*)session=([0-9a-f]{64})/.exec(req.headers.get('Cookie') || '')?.[1]

    if (route === 'POST signup' || route === 'POST login') {
      const name = String(body.name ?? '').toLowerCase(), pw = body.password
      if (!/^[a-z0-9_]{4,20}$/.test(name) || typeof pw !== 'string' || pw.length < 8 || pw.length > 100) return json({ error: 'invalid' }, 400)
      let uid
      if (route === 'POST signup') {
        if (this.#blocked('new:' + ip, 40)) return json({ error: 'slow_down' }, 429)
        const salt = random(16), hash = await derive(pw, salt)
        if (this.#one('SELECT 1 FROM users WHERE name = ?', name)) return json({ error: 'taken' }, 409)
        this.#count('new:' + ip)
        uid = random(12)
        this.sql.exec('INSERT INTO users (id, name, salt, hash, created) VALUES (?, ?, ?, ?, ?)', uid, name, salt, hash, Date.now())
      } else {
        const pair = `pw:${name}:${ip}`
        if (this.#blocked(pair, 10) || this.#blocked('ip:' + ip, 200) || this.#blocked('nm:' + name, 30)) return json({ error: 'slow_down' }, 429)
        const u = this.#one('SELECT id, salt, hash FROM users WHERE name = ?', name)
        const hash = await derive(pw, u?.salt || '00'.repeat(16)) // same work either way
        if (!u || !equal(hash, u.hash)) { for (const k of [pair, 'ip:' + ip, 'nm:' + name]) this.#count(k); return json({ error: 'wrong' }, 401) }
        uid = u.id
      }
      const t = random(32)
      this.sql.exec('DELETE FROM sessions WHERE expires < ?', Date.now())
      this.sql.exec('INSERT INTO sessions VALUES (?, ?, ?)', await sha(t), uid, Date.now() + SESSION)
      return json(this.#state(uid), 200, cookie(t, SESSION / 1000))
    }
    const hashed = token && await sha(token), s = hashed && this.#one('SELECT uid FROM sessions WHERE token = ? AND expires > ?', hashed, Date.now()), uid = s?.uid

    if (route === 'GET board') {
      const f = url.searchParams.get('f')
      if (!FIELDS.includes(f)) return json({ error: 'bad_request' }, 400)
      return json(this.sql.exec(`SELECT uid, nickname, ${f} AS ms FROM board WHERE ${f} IS NOT NULL ORDER BY ${f} LIMIT 100`).toArray().map(r => ({ me: r.uid === uid, nickname: r.nickname, ms: r.ms })))
    }
    if (route === 'POST logout') { if (hashed) this.sql.exec('DELETE FROM sessions WHERE token = ?', hashed); return json({}, 200, cookie('', 0)) }
    if (route === 'GET me') return json(uid ? this.#state(uid) : { id: null })
    if (!uid) return json({ error: 'signed_out' }, 401)

    if (route === 'PUT save') {
      const u = this.#one('SELECT rev FROM users WHERE id = ?', uid)
      if (!body.save || typeof body.save !== 'object') return json({ error: 'bad_request' }, 400)
      if (body.rev !== u.rev) return json(this.#state(uid), 409) // another device saved first: merge and retry
      this.sql.exec('UPDATE users SET save = ?, rev = rev + 1 WHERE id = ?', JSON.stringify(body.save), uid)
      this.#board(uid, body.save)
      return json({ rev: u.rev + 1 })
    }
    if (route === 'POST delete') { // the account and everything kept about it
      const u = this.#one('SELECT name, salt, hash FROM users WHERE id = ?', uid), key = 'del:' + uid
      if (this.#blocked(key, 10)) return json({ error: 'slow_down' }, 429)
      if (typeof body.password !== 'string' || !equal(await derive(body.password.slice(0, 100), u.salt), u.hash)) { this.#count(key); return json({ error: 'wrong' }, 403) }
      for (const q of ['DELETE FROM users WHERE id = ?', 'DELETE FROM sessions WHERE uid = ?', 'DELETE FROM board WHERE uid = ?']) this.sql.exec(q, uid)
      return json({}, 200, cookie('', 0))
    }
    return json({ error: 'not_found' }, 404)
  }
  #state(uid) { const u = this.#one('SELECT id, name, rev, save FROM users WHERE id = ?', uid); return u ? { id: u.id, name: u.name, rev: u.rev, save: u.save ? JSON.parse(u.save) : null } : { id: null } }
  #board(uid, save) {
    const nick = typeof save.nickname === 'string' ? save.nickname.normalize('NFC').replace(/\s+/g, ' ').trim() : ''
    const t = FIELDS.map(f => { const v = save.records?.[f]; return Number.isInteger(v) && v >= MIN_TIME * (f === 'lap' ? 1 : +f[1]) && v <= MAX_TIME ? v : null })
    if (save.board === false || !/^[\p{L}\p{N} _.-]{2,12}$/u.test(nick) || t.every(v => v == null)) { this.sql.exec('DELETE FROM board WHERE uid = ?', uid); return }
    this.sql.exec('INSERT OR REPLACE INTO board VALUES (?, ?, ?, ?, ?, ?, ?, ?)', uid, nick, ...t)
  }
}
