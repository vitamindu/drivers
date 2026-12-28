// Who is playing, and where their save lives.
//   guest  : localStorage (memory when storage is denied)
//   claude : the viewer's Claude identity (`user` capability) with the save in the artifact database
//            at data/users/<id>/profile, which only that person can read
// The public leaderboard is one document per person at leaderboard/<id>.
import * as store from './store.js'
import { blank, load, merge, same, hasProgress, validTime, checkNickname } from './profile.js'

const LOAD_LIMIT = 10000
const wait = ms => new Promise(r => setTimeout(r, ms))

/** Writes one document: one write at a time, bursts coalesced, retried once when the store is busy. */
class Writer {
  constructor(ref, build, onstate) { Object.assign(this, { ref, build, onstate, timer: 0, busy: false, dirty: false, dead: false }) }
  touch(delay = 700) {
    if (this.dead) return
    this.dirty = true
    clearTimeout(this.timer)
    this.timer = setTimeout(() => this.flush(), delay)
  }
  async flush() {
    if (this.busy || !this.dirty || this.dead) return
    this.busy = true; this.dirty = false
    this.onstate('saving')
    const body = this.build() // null means the document should not exist
    for (let attempt = 0; ; attempt++) {
      try {
        await (body ? this.ref.set(body) : this.ref.delete())
        this.onstate('saved')
        break
      } catch (e) {
        const code = e?.code
        if (['invalid_argument', 'quota_exceeded', 'revoked', 'not_granted', 'capability_disabled', 'capability_removed'].includes(code)) {
          this.dead = true
          this.onstate(code === 'invalid_argument' ? 'readonly' : code === 'quota_exceeded' ? 'full' : 'offline')
          break
        }
        if (attempt) { this.onstate('offline'); break } // the next change carries this one too
        await wait(1500 + Math.random() * 2000)
      }
    }
    this.busy = false
    if (this.dirty) this.touch(this.closed ? 0 : 700)
  }
  /** Fix the final body now (the profile is about to go away) and send it if anything is unsent. */
  close() {
    const last = this.build()
    this.build = () => last
    this.closed = true
    clearTimeout(this.timer)
    this.flush()
  }
}

export class Auth extends EventTarget {
  kind = null          // 'guest' | 'claude' | null
  profile = null
  cloud = 'checking'   // availability of the Claude account: checking | ready | none
  sync = ''            // account save state: saving | saved | readonly | full | offline
  boardSync = ''
  #db = null; #uid = null; #unsub = null; #writer = null; #board = null; #boardSent = null

  constructor() {
    super()
    this.device = store.read('device') || store.uid()
    store.write('device', this.device)
    this.#connect()
  }
  #emit(type = 'change') { this.dispatchEvent(new Event(type)) }

  async #connect() {
    const use = globalThis.claude?.use
    if (typeof use !== 'function') { this.cloud = 'none'; return }
    // Either answer may take a minute or more; the guest path never waits for this.
    try {
      const [user, db] = await Promise.all([claude.use('user'), claude.use('db')])
      this.#db = db
      this.#uid = user ? await user.id() : null
    } catch { /* same as unavailable */ }
    this.cloud = this.#db && this.#uid ? 'ready' : 'none'
    this.#emit()
  }

  // ---- guest
  get guestSave() { try { return load(store.read('guest')) } catch { return null } }
  loginGuest() {
    this.#leave()
    this.kind = 'guest'
    this.profile = this.guestSave || blank()
    // Each guest save counts its own earnings, so importing it into an account adds up correctly.
    this.counter = store.read('guest.counter') || 'g' + store.uid()
    store.write('guest.counter', this.counter)
    store.write('session', 'guest')
    this.#emit()
  }
  dropGuest() { store.remove('guest'); store.remove('guest.counter') }

  // ---- Claude account
  /** Resolves 'ok', or 'timeout' / 'newer' / 'error' with nothing signed in. */
  async loginClaude() {
    if (this.cloud !== 'ready') return 'error'
    this.#leave()
    const id = this.#uid, key = 'account.' + id
    let cached = null
    try { cached = load(store.read(key)) } catch { return 'newer' }
    const ref = this.#db.doc(`data/users/${id}/profile`)

    // Only an answer confirmed by the server may be treated as "nothing saved yet".
    const first = await new Promise(resolve => {
      let done = false
      const settle = r => { if (!done) { done = true; clearTimeout(t); resolve(r) } }
      const t = setTimeout(() => settle({ state: 'timeout' }), LOAD_LIMIT)
      this.#unsub = ref.onSnapshot(snap => {
        if (snap.metadata?.fromCache) return
        let remote = null
        try { remote = snap.exists ? load(snap.data()) : null } catch { return settle({ state: 'newer' }) }
        if (!done) settle({ state: 'ok', remote })
        else this.#incoming(remote)
      }, () => { settle({ state: 'error' }); this.#setSync('offline') })
    })
    if (first.state === 'newer' || (first.state !== 'ok' && !cached)) { this.#stopListening(); return first.state }

    this.kind = 'claude'
    this.counter = this.device
    this.#writer = new Writer(ref, () => structuredClone(this.profile), s => this.#setSync(s))
    this.#board = new Writer(this.#db.doc('leaderboard/' + id), () => this.#boardEntry(), s => { this.boardSync = s; this.#emit() })
    this.confirmed = first.state === 'ok'
    this.profile = cached && first.remote ? merge(cached, first.remote) : first.remote || cached || blank()
    this.sync = this.confirmed ? 'saved' : 'offline'
    store.write('session', 'claude')
    this.#keepLocal()
    if (this.confirmed && this.profile.nickname && !(first.remote && same(first.remote, this.profile))) this.#push()
    this.#emit()
    return 'ok'
  }

  /** Another device saved, or a late first answer arrived. */
  #incoming(remote) {
    if (this.kind !== 'claude') return
    const late = !this.confirmed
    this.confirmed = true
    if (remote) {
      const next = merge(this.profile, remote)
      const changed = !same(next, this.profile)
      this.profile = next
      if (changed) { this.#keepLocal(); this.#emit() }
    }
    if (late) { this.#setSync('saved'); if (!remote || !same(remote, this.profile)) this.#push() }
  }
  #setSync(s) { this.sync = s; this.#emit() }
  #keepLocal() { store.write(this.kind === 'guest' ? 'guest' : 'account.' + this.#uid, this.profile) }
  #push() { if (this.confirmed) { this.#writer.touch(); this.#touchBoard() } }

  // ---- saves
  /** Call after changing `profile`. */
  save() {
    this.profile.updatedAt = Date.now()
    this.#keepLocal()
    if (this.kind === 'claude') this.#push()
    this.#emit()
  }

  /** A guest save with progress that this account has not taken in or declined yet. */
  guestToImport() {
    const g = this.kind === 'claude' && this.guestSave
    return g && hasProgress(g) && store.read('declined.' + this.#uid) !== store.read('guest.counter') ? g : null
  }
  declineGuest() { store.write('declined.' + this.#uid, store.read('guest.counter')) }
  importGuest() {
    const g = this.guestSave
    if (!g) return
    const nickname = this.profile.nickname || g.nickname
    this.profile = { ...merge(this.profile, g), nickname }
    this.save()
    this.dropGuest()
  }

  logout() {
    this.#leave()
    store.remove('session')
    this.#emit()
  }
  #stopListening() { this.#unsub?.(); this.#unsub = null }
  #leave() {
    this.#stopListening()
    this.#writer?.close()
    this.#board?.close()
    this.#writer = this.#board = this.#boardSent = null
    this.kind = this.profile = null
    this.sync = this.boardSync = ''
  }

  // ---- leaderboard
  #boardEntry() {
    const p = this.profile
    if (!p?.board || !p.nickname) return null
    const r = Object.fromEntries(['lap', 'r1', 'r2', 'r3', 'r4', 'r5'].filter(k => p.records[k] != null).map(k => [k, p.records[k]]))
    return Object.keys(r).length ? { nickname: p.nickname, ...r } : null
  }
  #touchBoard() {
    const key = JSON.stringify(this.#boardEntry())
    if (key === this.#boardSent || (key === 'null' && this.#boardSent == null && this.profile.board)) return
    this.#boardSent = key
    this.#board.touch()
  }
  get canReadBoard() { return this.cloud === 'ready' }
  /** Rows for one field ('lap', 'r1'..'r5'), fastest first. Rejects when the store cannot answer. */
  async leaderboard(field) {
    const query = this.#db.collection('leaderboard').orderBy(field, 'asc').limit(100)
    const late = new Promise((_, no) => setTimeout(() => no(new Error('timeout')), LOAD_LIMIT))
    const snap = await Promise.race([query.get(), late])
    return snap.docs.map(d => {
      const x = d.data() || {}
      return { me: d.id === this.#uid, nickname: checkNickname(x.nickname).value || '이름 없음', ms: validTime(x[field]) }
    }).filter(r => r.ms != null).sort((a, b) => a.ms - b.ms)
  }
}
