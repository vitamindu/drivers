// Friends, requests, who is online, and party invitations. Part of the Accounts object.
//
// Other people only ever see an account's `code` (random, public) and nickname. A request to an id that does not
// exist, or to someone who declined or blocked the sender, is stored and answered like any other (live = 0).
//   POST friends/add {name}|{code}   accept, decline, remove, block, unblock {code}   cancel {k}
//   POST friends/invite {code, room}   answer {id, yes}   GET friends: everything
//   GET live: WebSocket. client -> {s, r, o}: menu | party | race, the party, whether it can be joined
//   server -> {t:'all', ...} {t:'f', c, n?, s?, r?} {t:'inv', ...} {t:'uninv', id, done} {t:'ans', c, n, yes} {t:'new', n} {t:'yes', n}
const MAX_FRIENDS = 100, MAX_PENDING = 50, MAX_BLOCKED = 200, MAX_TABS = 6
const DAY = 864e5, QUIET = 7 * DAY, FOREVER = 9e15, INVITE = 60000, STALE = 150000
const STATES = ['menu', 'party', 'race']
const CODE = /^[0-9a-f]{20}$/, ROOM = /^r[a-z0-9]{6}$/

export class Social {
  constructor(ctx, limits, random) {
    this.ctx = ctx; this.sql = ctx.storage.sql; this.limits = limits; this.random = random
    this.talk = new WeakMap()
    this.sql.exec(`CREATE TABLE IF NOT EXISTS codes (uid TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS friends (a TEXT NOT NULL, b TEXT NOT NULL, since INTEGER NOT NULL, PRIMARY KEY (a, b)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS requests (src TEXT NOT NULL, k TEXT NOT NULL, dst TEXT, live INTEGER NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (src, k)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS requests_dst ON requests (dst);
CREATE TABLE IF NOT EXISTS blocks (uid TEXT NOT NULL, other TEXT NOT NULL, until INTEGER NOT NULL, PRIMARY KEY (uid, other)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS invites (id TEXT PRIMARY KEY, src TEXT NOT NULL, dst TEXT NOT NULL, room TEXT NOT NULL, until INTEGER NOT NULL);`)
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'))
  }
  #all(q, ...a) { return this.sql.exec(q, ...a).toArray() }
  #one(q, ...a) { return this.#all(q, ...a)[0] }
  #n(q, ...a) { return this.#one('SELECT COUNT(*) AS n FROM ' + q, ...a).n }

  // ---- people
  #code(uid) {
    const c = this.#one('SELECT code FROM codes WHERE uid = ?', uid)?.code
    if (c) return c
    const code = this.random(10)
    this.sql.exec('INSERT INTO codes VALUES (?, ?)', uid, code)
    return code
  }
  #who(code) { return CODE.test(code) ? this.#one('SELECT uid FROM codes WHERE code = ?', code)?.uid : undefined }
  #nick(uid) {
    const n = this.#one("SELECT json_extract(save, '$.nickname') AS n FROM users WHERE id = ?", uid)?.n
    return cleanNick(n) || '이름 없음'
  }
  #friends(a, b) { return !!this.#one('SELECT 1 FROM friends WHERE a = ? AND b = ?', a, b) }
  #person(uid) { return { c: this.#code(uid), n: this.#nick(uid) } }

  // ---- sockets
  open(uid, hash, expires) {
    const [client, ws] = Object.values(new WebSocketPair())
    if (!uid) { ws.accept(); ws.close(4401, 'signed_out'); return new Response(null, { status: 101, webSocket: client }) }
    const old = this.#sockets(uid)
    for (const [w] of old.slice(0, Math.max(0, old.length - MAX_TABS + 1))) close(w, 4001, 'too many')
    const before = this.#state(uid)
    this.ctx.acceptWebSocket(ws, [uid])
    ws.serializeAttachment({ uid, hash: hash.slice(0, 16), expires, at: Date.now(), s: 'menu' })
    ws.send(JSON.stringify({ t: 'all', ...this.everything(uid) }))
    this.#announce(uid, before)
    return new Response(null, { status: 101, webSocket: client })
  }
  /** Live sockets of one account with their attachments, oldest first. */
  #sockets(uid, except) {
    const t = Date.now(), out = []
    for (const ws of this.ctx.getWebSockets(uid)) {
      if (ws === except || ws.readyState !== 1) continue
      const a = ws.deserializeAttachment()
      if (!a) continue
      if (a.expires < t) { close(ws, 4401, 'signed_out'); continue }
      if (t - Math.max(a.at, +this.ctx.getWebSocketAutoResponseTimestamp(ws) || 0) < STALE) out.push([ws, a])
    }
    return out.sort((x, y) => x[1].at - y[1].at)
  }
  /** What friends see, from the busiest open page. */
  #state(uid, except) {
    let best = null
    for (const [, a] of this.#sockets(uid, except)) if (!best || STATES.indexOf(a.s) > STATES.indexOf(best.s)) best = a
    return best ? { s: best.s, r: best.s === 'party' && best.o && best.r || null } : { s: 'off', r: null }
  }
  #push(uid, msg) { const s = JSON.stringify(msg); for (const [ws] of this.#sockets(uid)) try { ws.send(s) } catch { /* closing */ } }
  #sync(...uids) { for (const u of uids) if (this.#sockets(u).length) this.#push(u, { t: 'all', ...this.everything(u) }) }
  #announce(uid, before, except) {
    const now = this.#state(uid, except)
    if (before.s === now.s && before.r === now.r) return
    const list = this.#all('SELECT b FROM friends WHERE a = ?', uid)
    if (!list.length) return
    const msg = { t: 'f', c: this.#code(uid), ...now }
    for (const { b } of list) this.#push(b, msg)
  }
  message(ws, raw) {
    if (typeof raw !== 'string' || raw.length > 200) return
    const t = Date.now(), k = this.talk.get(ws) || { n: 20, at: t } // 20 at once, then one a second
    k.n = Math.min(20, k.n + (t - k.at) / 1000); k.at = t
    this.talk.set(ws, k)
    if (k.n < 1) return
    k.n--
    let m
    try { m = JSON.parse(raw) } catch { return }
    const a = ws.deserializeAttachment()
    if (!a || !STATES.includes(m?.s)) return
    if (a.expires < t) return close(ws, 4401, 'signed_out')
    const before = this.#state(a.uid)
    ws.serializeAttachment({ ...a, at: t, s: m.s, r: ROOM.test(m.r) ? m.r : null, o: m.o === true })
    this.#announce(a.uid, before)
    this.#dropInvites(a.uid)
  }
  closed(ws) {
    const a = ws.deserializeAttachment()
    if (!a) return
    // This one no longer counts; compare with what it was worth until now.
    const now = this.#state(a.uid, ws), was = STATES.indexOf(a.s) > STATES.indexOf(now.s) ? { s: a.s, r: a.s === 'party' && a.o && a.r || null } : now
    this.#announce(a.uid, was, ws)
    this.#dropInvites(a.uid, ws)
  }
  /** Signing out (one session), or removing the account (all of them). */
  signOut(uid, hash) { for (const [ws, a] of this.#sockets(uid)) if (!hash || a.hash === hash.slice(0, 16)) close(ws, 4401, 'signed_out') }

  // ---- lists
  everything(uid) {
    const t = Date.now()
    return {
      me: this.#code(uid),
      friends: this.#all('SELECT b FROM friends WHERE a = ?', uid).map(({ b }) => ({ ...this.#person(b), ...this.#state(b) })),
      in: this.#all('SELECT src, k FROM requests WHERE dst = ? AND live = 1 ORDER BY at DESC', uid).map(r => ({ ...this.#person(r.src), id: r.k[0] === 'n' })),
      out: this.#all('SELECT k, dst FROM requests WHERE src = ? ORDER BY at DESC', uid).map(r => ({ k: r.k, n: r.k[0] === 'n' ? r.k.slice(2) : this.#nick(r.dst) })),
      blocked: this.#all('SELECT other FROM blocks WHERE uid = ? AND until = ?', uid, FOREVER).map(r => this.#person(r.other)),
      invites: this.#all('SELECT id, src, room, until FROM invites WHERE dst = ? AND until > ?', uid, t).map(i => ({ id: i.id, ...this.#person(i.src), room: i.room, left: i.until - t })),
    }
  }
  renamed(uid) {
    const msg = { t: 'f', c: this.#code(uid), n: this.#nick(uid) }
    for (const { b } of this.#all('SELECT b FROM friends WHERE a = ?', uid)) this.#push(b, msg)
  }

  // ---- actions: [status, body]
  act(uid, what, body) {
    if (this.limits.blocked('soc:' + uid, 200)) return [429, { error: 'slow_down' }]
    this.limits.count('soc:' + uid)
    if (what === 'add') return this.#add(uid, body)
    if (what === 'cancel') return this.#cancel(uid, String(body.k ?? ''))
    if (what === 'answer') return this.#answer(uid, String(body.id ?? ''), body.yes === true)
    const other = this.#who(String(body.code ?? ''))
    if (!other || other === uid) return [404, { error: 'gone' }]
    const f = { accept: this.#accept, decline: this.#decline, remove: this.#remove, block: this.#block, unblock: this.#unblock, invite: this.#invite }
    return Object.hasOwn(f, what) ? f[what].call(this, uid, other, body) : [404, { error: 'not_found' }]
  }
  #block_(uid, other, until) { this.sql.exec('INSERT INTO blocks VALUES (?, ?, ?) ON CONFLICT (uid, other) DO UPDATE SET until = MAX(until, excluded.until)', uid, other, until) }
  #add(uid, { name, code }) {
    const byName = name !== undefined, id = String((byName ? name : code) ?? '').trim().toLowerCase()
    if (byName ? !/^[a-z0-9_]{4,20}$/.test(id) : !CODE.test(id)) return [400, { error: 'invalid' }]
    if (this.limits.blocked('add:' + uid, 30)) return [429, { error: 'slow_down' }]
    this.limits.count('add:' + uid)
    const dst = byName ? this.#one('SELECT id FROM users WHERE name = ?', id)?.id : this.#who(id), k = (byName ? 'n:' : 'c:') + id, t = Date.now()
    if (dst === uid) return [409, { error: 'self' }]
    if (!byName && !dst) return [200, {}]
    if (dst && this.#friends(uid, dst)) return [409, { error: 'already' }]
    if (this.#n('friends WHERE a = ?', uid) >= MAX_FRIENDS) return [409, { error: 'full' }]
    const mine = this.#one('SELECT live FROM requests WHERE src = ? AND k = ?', uid, k)
    if (!mine && this.#n('requests WHERE src = ?', uid) >= MAX_PENDING) return [409, { error: 'too_many' }]
    if (dst) {
      if (this.#one('SELECT 1 FROM requests WHERE src = ? AND dst = ? AND live = 1', dst, uid)) return this.#accept(uid, dst) // they asked first
      this.sql.exec('DELETE FROM blocks WHERE uid = ? AND (other = ? OR until < ?)', uid, dst, t)
    }
    const live = dst && !this.#one('SELECT 1 FROM blocks WHERE uid = ? AND other = ? AND until > ?', dst, uid, t)
      && !this.#one('SELECT 1 FROM requests WHERE src = ? AND dst = ? AND live = 1 AND k != ?', uid, dst, k)
      && (mine?.live || this.#n('requests WHERE dst = ? AND live = 1', dst) < MAX_PENDING)
    this.sql.exec('INSERT INTO requests VALUES (?, ?, ?, ?, ?) ON CONFLICT (src, k) DO UPDATE SET dst = excluded.dst, live = excluded.live', uid, k, dst ?? null, live ? 1 : 0, t)
    if (live && !mine?.live) { this.#sync(dst); this.#push(dst, { t: 'new', n: this.#nick(uid) }) }
    this.#sync(uid)
    return [200, {}]
  }
  #cancel(uid, k) {
    const r = this.#one('SELECT dst, live FROM requests WHERE src = ? AND k = ?', uid, k)
    this.sql.exec('DELETE FROM requests WHERE src = ? AND k = ?', uid, k)
    this.#sync(uid)
    if (r?.live) this.#sync(r.dst)
    return [200, {}]
  }
  #accept(uid, src) {
    if (!this.#one('SELECT 1 FROM requests WHERE src = ? AND dst = ? AND live = 1', src, uid)) return [404, { error: 'gone' }]
    if (this.#n('friends WHERE a = ?', uid) >= MAX_FRIENDS) return [409, { error: 'full' }]
    if (this.#n('friends WHERE a = ?', src) >= MAX_FRIENDS) return [409, { error: 'their_full' }]
    const t = Date.now()
    this.sql.exec('INSERT OR IGNORE INTO friends VALUES (?, ?, ?), (?, ?, ?)', uid, src, t, src, uid, t)
    for (const [a, b] of [[uid, src], [src, uid]]) { this.sql.exec('DELETE FROM requests WHERE src = ? AND dst = ?', a, b); this.sql.exec('DELETE FROM blocks WHERE uid = ? AND other = ?', a, b) }
    this.#sync(uid, src)
    this.#push(src, { t: 'yes', n: this.#nick(uid) })
    return [200, { friend: this.#nick(src) }]
  }
  /** The sender is not told, and cannot ask again for a week. */
  #decline(uid, src) {
    if (this.#one('SELECT 1 FROM requests WHERE src = ? AND dst = ? AND live = 1', src, uid)) {
      this.sql.exec('UPDATE requests SET live = 0 WHERE src = ? AND dst = ?', src, uid)
      this.#block_(uid, src, Date.now() + QUIET)
    }
    this.#sync(uid)
    return [200, {}]
  }
  #part(uid, other) {
    this.sql.exec('DELETE FROM friends WHERE (a = ? AND b = ?) OR (a = ? AND b = ?)', uid, other, other, uid)
    for (const i of this.#all('DELETE FROM invites WHERE (src = ? AND dst = ?) OR (src = ? AND dst = ?) RETURNING id, dst', uid, other, other, uid)) this.#push(i.dst, { t: 'uninv', id: i.id })
  }
  #remove(uid, other) { this.#part(uid, other); this.#sync(uid, other); return [200, {}] }
  #block(uid, other) {
    if (this.#n('blocks WHERE uid = ? AND until = ?', uid, FOREVER) >= MAX_BLOCKED) return [409, { error: 'too_many' }]
    const were = this.#friends(uid, other)
    this.#part(uid, other)
    this.sql.exec('DELETE FROM requests WHERE src = ? AND dst = ?', uid, other)
    this.sql.exec('UPDATE requests SET live = 0 WHERE src = ? AND dst = ?', other, uid)
    this.#block_(uid, other, FOREVER)
    this.#sync(uid)
    if (were) this.#sync(other)
    return [200, {}]
  }
  #unblock(uid, other) { this.sql.exec('DELETE FROM blocks WHERE uid = ? AND other = ?', uid, other); this.#sync(uid); return [200, {}] }

  // ---- invitations
  #invite(uid, dst, { room }) {
    if (!ROOM.test(room)) return [400, { error: 'invalid' }]
    if (!this.#friends(uid, dst)) return [404, { error: 'gone' }]
    const pair = `inv:${uid}:${dst}`, all = 'inv:' + uid
    if (this.limits.blocked(pair, 5) || this.limits.blocked(all, 40)) return [429, { error: 'slow_down' }]
    if (!this.#sockets(dst).length) return [409, { error: 'offline' }]
    this.limits.count(pair); this.limits.count(all)
    const t = Date.now(), id = this.random(8)
    for (const i of this.#all('DELETE FROM invites WHERE until <= ? OR (src = ? AND dst = ?) RETURNING id, dst, until', t, uid, dst)) if (i.until > t) this.#push(i.dst, { t: 'uninv', id: i.id, done: true })
    this.sql.exec('INSERT INTO invites VALUES (?, ?, ?, ?, ?)', id, uid, dst, room, t + INVITE)
    this.#push(dst, { t: 'inv', id, ...this.#person(uid), room, left: INVITE })
    return [200, { left: INVITE }]
  }
  #answer(uid, id, yes) {
    const i = this.#one('DELETE FROM invites WHERE id = ? AND dst = ? RETURNING src, room, until', id, uid)
    if (!i || i.until <= Date.now()) return [410, { error: 'expired' }]
    this.#push(uid, { t: 'uninv', id, done: true }) // other pages of this account
    this.#push(i.src, { t: 'ans', ...this.#person(uid), yes })
    return [200, { room: i.room }]
  }
  /** Invitations to a party the sender is no longer in are taken back. */
  #dropInvites(uid, except) {
    const mine = this.#all('SELECT id, dst, room FROM invites WHERE src = ?', uid)
    if (!mine.length) return
    const rooms = new Set(this.#sockets(uid, except).map(([, a]) => a.r))
    for (const i of mine) if (!rooms.has(i.room)) { this.sql.exec('DELETE FROM invites WHERE id = ?', i.id); this.#push(i.dst, { t: 'uninv', id: i.id }) }
  }

  /** Everything about a removed account. Requests to its id look like requests to an id nobody has. */
  forget(uid) {
    const others = this.#all('SELECT b AS u FROM friends WHERE a = ? UNION SELECT dst FROM requests WHERE src = ? AND live = 1', uid, uid).map(r => r.u)
    this.signOut(uid)
    this.sql.exec('DELETE FROM friends WHERE a = ? OR b = ?', uid, uid)
    this.sql.exec("DELETE FROM requests WHERE src = ? OR (dst = ? AND k LIKE 'c:%')", uid, uid)
    this.sql.exec('UPDATE requests SET dst = NULL, live = 0 WHERE dst = ?', uid)
    this.sql.exec('DELETE FROM blocks WHERE uid = ? OR other = ?', uid, uid)
    this.sql.exec('DELETE FROM invites WHERE src = ? OR dst = ?', uid, uid)
    this.sql.exec('DELETE FROM codes WHERE uid = ?', uid)
    this.#sync(...others)
  }
}
const close = (ws, code, why) => { try { ws.close(code, why) } catch { /* gone */ } }
export const cleanNick = v => {
  const n = typeof v === 'string' ? v.normalize('NFC').replace(/\s+/g, ' ').trim() : ''
  return /^[\p{L}\p{N} _.-]{2,12}$/u.test(n) ? n : ''
}
