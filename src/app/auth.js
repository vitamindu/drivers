// Who is playing, and where their save lives.
//   guest   : localStorage (memory when storage is denied)
//   account : id and password on this site's own server (server/accounts.js), mirrored locally
import * as store from './store.js'
import { blank, load, merge, same, hasProgress, validTime, checkNickname } from './profile.js'

export async function api(method, path, body) {
  const res = await fetch('/api/' + path, { method, credentials: 'same-origin', signal: AbortSignal.timeout(12000), headers: body && { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) })
  if (!res.headers.get('Content-Type')?.includes('json')) throw new Error('no server')
  return { status: res.status, data: await res.json() }
}

export class Auth extends EventTarget {
  kind = null          // 'guest' | 'account' | null
  profile = null
  cloud = 'checking'   // the account server: checking | ready | none
  sync = ''            // account save state: saving | saved | offline
  #uid = null; #rev = 0; #timer = 0; #busy = false; #dirty = false; #run = 0

  constructor() {
    super()
    this.device = store.read('device') || store.uid()
    store.write('device', this.device)
    this.connected = this.#connect()
    addEventListener('online', () => { if (this.kind === 'account' && this.#dirty) this.#flush() })
  }
  get id() { return this.#uid }
  /** The server no longer knows this session. */
  expire() { if (this.kind === 'account' && !this.expired) { this.expired = true; this.#setSync('expired') } }
  #emit(type = 'change') { this.dispatchEvent(new Event(type)) }

  /** Finds the server, and the session this browser is still signed in with. */
  async #connect() {
    try {
      const { status, data } = await api('GET', 'me')
      this.cloud = status === 200 ? 'ready' : 'none'
      this.session = data?.id ? data : null
    } catch { this.cloud = 'none' }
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
    this.#emit()
  }
  dropGuest() { store.remove('guest'); store.remove('guest.counter') }

  // ---- account
  /** mode: 'login' | 'signup'. Resolves 'ok' or an error code: wrong, taken, invalid, slow_down, newer, error. */
  async sign(mode, name, password) {
    try {
      const { status, data } = await api('POST', mode, { name, password })
      return status === 200 ? this.open(data) : data.error || 'error'
    } catch { return 'error' }
  }
  /** Start playing with an account state the server returned. */
  open(state) {
    this.#leave()
    let remote, cached = null
    try { remote = load(state.save) } catch { return 'newer' }
    try { cached = load(store.read('account.' + state.id)) } catch { /* ignore */ }
    this.kind = 'account'
    this.session = null
    this.name = state.name
    this.counter = this.device
    this.#uid = state.id
    this.#rev = state.rev
    this.profile = cached && remote ? merge(cached, remote) : remote || cached || blank()
    this.sync = 'saved'
    this.#keepLocal()
    if (this.profile.nickname && !(remote && same(remote, this.profile))) this.#touch()
    this.#emit()
    return 'ok'
  }
  #setSync(s) { this.sync = s; this.#emit() }
  #keepLocal() { store.write(this.kind === 'guest' ? 'guest' : 'account.' + this.#uid, this.profile) }
  #touch() { this.#dirty = true; clearTimeout(this.#timer); this.#timer = setTimeout(() => this.#flush(), 500) }
  async #flush() {
    if (this.#busy || !this.#dirty || this.kind !== 'account') return
    const run = this.#run
    this.#busy = true
    this.#setSync('saving')
    let ok = false, wait = 0
    try {
      for (let i = 0; i < 4 && !ok; i++) {
        this.#dirty = false
        const { status, data } = await api('PUT', 'save', { rev: this.#rev, save: this.profile })
        if (run !== this.#run) return
        if (status === 200) { this.#rev = data.rev; ok = true }
        else if (status === 409) { // another device saved first
          this.#rev = data.rev
          const theirs = load(data.save)
          if (theirs) { this.profile = merge(this.profile, theirs); this.#keepLocal() }
        } else if (status === 401) { this.#busy = false; this.expired = true; return this.#setSync('expired') }
        else break
      }
    } catch { /* offline, or a save from a newer version */ }
    finally { if (run === this.#run) this.#busy = false }
    if (run !== this.#run) return
    if (!ok) { this.#dirty = true; wait = 15000 }
    this.#setSync(ok ? 'saved' : 'offline')
    if (this.#dirty) { clearTimeout(this.#timer); this.#timer = setTimeout(() => this.#flush(), wait || 500) }
  }

  /** Call after changing `profile`. */
  save() {
    this.profile.updatedAt = Date.now()
    this.#keepLocal()
    if (this.kind === 'account') this.#touch()
    this.#emit()
  }

  /** A guest save with progress that this account has not taken in or declined yet. */
  guestToImport() {
    const g = this.kind === 'account' && this.guestSave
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

  async logout() {
    const account = this.kind === 'account'
    if (account && this.#dirty) await Promise.race([this.#flush(), new Promise(r => setTimeout(r, 2500))])
    this.#leave()
    this.session = null
    if (account) await api('POST', 'logout', {}).catch(() => {})
    this.#emit()
  }
  /** Removes the account, its save and its leaderboard entry. Resolves 'ok' or an error code. */
  async remove(password) {
    try {
      const { status, data } = await api('POST', 'delete', { password })
      if (status !== 200) return data.error || 'error'
    } catch { return 'error' }
    store.remove('account.' + this.#uid)
    this.#leave()
    this.#emit()
    return 'ok'
  }
  #leave() {
    this.#run++
    clearTimeout(this.#timer)
    this.#busy = this.#dirty = false
    this.kind = this.profile = this.#uid = null
    this.sync = ''
    this.expired = false
  }

  // ---- leaderboard
  get canReadBoard() { return this.cloud === 'ready' }
  /** Rows for one field ('lap', 'r1'..'r5') of one map, fastest first. */
  async leaderboard(field, map) {
    const { status, data } = await api('GET', `board?f=${field}&m=${map}`)
    if (status !== 200) throw new Error('board')
    return data.map(x => ({ me: x.me, nickname: checkNickname(x.nickname).value || '이름 없음', ms: validTime(x.ms) })).filter(r => r.ms != null)
  }
}
