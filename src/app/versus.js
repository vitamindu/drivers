// Online races between people who have the game open, through server/hub.js.
//   lobby      : everyone here. A room's host advertises it in their own presence as `rm`.
//   named room : one race party. All state travels as presence, so late joiners see the current state. Everything received is untrusted and cleaned here.
// The host is whoever joined first; if they leave, the next one takes over. Race time runs on the host's clock,
// which every client estimates from request/echo pairs, keeping the sample with the smallest round trip.
import { NetRoom } from './netRoom.js'
import { WEATHERS } from './settings.js'
import { mapId, FIRST_MAP, MAP_IDS } from './maps.js'

export const MAX_PLAYERS = 6
const GRID_LEAD = 1500 // ms between the host pressing start and the intro, so everyone hears about it first
const now = () => performance.now()
const str = (v, n) => (typeof v === 'string' ? v.replace(/[\p{Cc}\p{Cf}]/gu, '').trim().slice(0, n) : '')
const fin = (v, a, b, d) => (Number.isFinite(v) ? Math.min(b, Math.max(a, v)) : d)
const rid = () => 'r' + Array.from(crypto.getRandomValues(new Uint8Array(6)), b => (b % 36).toString(36)).join('')

function cleanPaint(p) {
  return { color: /^#[0-9a-f]{6}$/i.test(p?.color) ? p.color : '#8a8f94', metal: fin(p?.metal, 0, 1, 0.5), rough: fin(p?.rough, 0.05, 1, 0.3) }
}
function cleanState(s) {
  if (!Array.isArray(s) || s.length < 9 || !s.every(Number.isFinite)) return null
  return [s[0], fin(s[1], -2000, 1e6), fin(s[2], -12, 12), fin(s[3], -20, 140), fin(s[4], -7, 7), fin(s[5], -40, 40), s[6] & 31, fin(s[7], -1, 1), fin(s[8], -2, 2)]
}
function cleanGo(g) {
  if (!g || typeof g.id !== 'string' || !Number.isFinite(g.at) || !Array.isArray(g.order)) return null
  return { id: g.id.slice(0, 24), at: g.at, map: mapId(g.map), laps: Math.round(fin(g.laps, 1, 5, 2)), weather: WEATHERS.includes(g.weather) ? g.weather : 'clear', order: [...new Set(g.order.filter(x => typeof x === 'string'))].slice(0, MAX_PLAYERS) }
}

export class Versus extends EventTarget {
  status = 'checking' // checking | ready | none | lost
  room = null
  cfg = { laps: 2, map: FIRST_MAP }
  known = false       // the party's settings have arrived (or are ours to choose)
  #maps = { lm: null, lf: null } // the map this page has ready, or could not load
  #sync = null

  connect() {
    this.api = new NetRoom('lobby')
    this.api.onPeers(() => this.#changed())
    this.api.onConnection(on => { this.status = on ? 'ready' : this.status === 'checking' ? 'checking' : 'lost'; this.#changed() })
    this.api.onClosed(() => { this.status = 'none'; this.#changed() })
  }
  #changed() { this.dispatchEvent(new Event('change')) }

  /** Pages with the game open. */
  get online() { return this.api?.peers().length || 0 }
  /** Parties advertised in the lobby. */
  get rooms() {
    const out = new Map()
    for (const p of this.api?.peers() || []) {
      const r = p.presence.rm
      if (p.me || !r || typeof r.id !== 'string' || !/^r[a-z0-9]{6}$/.test(r.id)) continue
      out.set(r.id, { id: r.id, map: MAP_IDS.includes(r.map) ? r.map : null, host: str(r.host, 12) || '이름 없음', n: Math.round(fin(r.n, 1, MAX_PLAYERS, 1)), racing: r.racing === true })
    }
    return [...out.values()].sort((a, b) => a.racing - b.racing || b.n - a.n)
  }

  async create(me) { await this.join(rid(), me) }
  /** First open party, or a new one. */
  async quick(me) { const r = this.rooms.find(r => !r.racing && r.n < MAX_PLAYERS); await this.join(r ? r.id : rid(), me) }

  async join(id, me) {
    await this.leave()
    const room = new NetRoom(id)
    this.room = room
    this.id = id
    this.me = me
    this.go = this.race = null
    this.echo = {}
    this.best = null
    this.known = false
    this.cfg = { ...this.cfg, map: mapId(me.map) } // stands only if this page ends up as the host
    this.mine = { n: str(me.name, 12), p: me.paint, u: me.code || null, r: false, ...this.#maps }
    room.onPeers(() => this.#peers())
    room.onClosed(() => this.#dropped())
    for (let i = 0; i < 100 && !room.connected && this.room === room; i++) await new Promise(r => setTimeout(r, 80))
    if (this.room !== room) return
    if (!room.connected) { await this.leave(); throw new Error('unreachable') }
    // Give the others a moment to appear before choosing a place in the queue.
    await new Promise(r => setTimeout(r, 500))
    if (this.room !== room) return
    const others = room.peers().filter(p => !p.me).map(p => fin(p.presence.j, 0, 1e9, 0))
    this.mine.j = others.length ? Math.max(...others) + 1 : 1
    if (!others.length) this.known = true
    this.#push({ ...this.mine, c: this.cfg, q: Math.round(now()) })
    this.#sync = setInterval(() => this.#tick(), 700)
    this.#peers()
    if (this.players.length > MAX_PLAYERS && this.players.findIndex(p => p.me) >= MAX_PLAYERS) { await this.leave(); throw Object.assign(new Error('full'), { code: 'full' }) }
  }
  async leave() {
    const r = this.room
    clearInterval(this.#sync)
    this.room = this.race = this.go = null
    this.api?.presence({ rm: null })
    this.advert = ''
    r?.leave()
    this.#changed()
  }
  #dropped() { if (this.room) { this.room = null; clearInterval(this.#sync); this.dispatchEvent(new Event('dropped')); this.#changed() } }
  #push(patch) { this.room?.presence(patch) }

  /** What this page has loaded: the start waits for everyone who is ready. */
  setMap(loaded, failed) { this.#maps = { lm: loaded, lf: failed }; Object.assign(this.mine ||= {}, this.#maps); this.#push(this.#maps); this.#changed() }

  /** Everyone in the party, host first. */
  get players() {
    if (!this.room) return []
    return this.room.peers().filter(p => p.me ? this.mine.j : Number.isFinite(p.presence.j))
      .map(p => ({ p, d: p.me ? this.mine : p.presence }))
      .map(({ p, d }) => ({ id: p.peer, me: p.me, name: str(d.n, 12) || '이름 없음', paint: cleanPaint(d.p), ready: d.r === true, j: d.j, raw: p.presence,
        code: typeof d.u === 'string' && /^[0-9a-f]{20}$/.test(d.u) ? d.u : null, loaded: d.lm === this.cfg.map, failed: d.lf === this.cfg.map }))
      .sort((a, b) => a.j - b.j || (a.id < b.id ? -1 : 1))
  }
  get host() { return this.players[0] || null }
  get isHost() { return !!this.host?.me }

  setReady(on) { this.mine.r = on; this.#push({ r: on }); this.#changed() }
  setCfg(patch) { this.cfg = { ...this.cfg, ...patch }; this.#push({ c: this.cfg }); this.#changed() }
  /** Who would race now, and who is ready but still has no map. */
  get grid() { return this.players.filter(p => (p.me || p.ready) && p.loaded) }
  get waiting() { return this.players.filter(p => !p.me && p.ready && !p.loaded) }
  get canStart() { const g = this.grid; return this.isHost && g.length > 1 && g.some(p => p.me) }
  start(weather) {
    if (!this.canStart) return
    const order = this.grid.slice(0, MAX_PLAYERS).map(p => p.id)
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]] } // a fair grid
    this.go = { id: rid(), at: Math.round(now() + GRID_LEAD), map: this.cfg.map, laps: this.cfg.laps, weather, order }
    this.#push({ go: this.go })
    this.#begin(this.go, 0)
  }

  // ---- clock: q = my send time, a = the host's echoes [q, host time]
  #tick() {
    if (!this.room) return
    if (this.isHost) {
      const a = {}
      for (const p of this.players) if (!p.me && Number.isFinite(p.raw.q)) { const e = this.echo[p.id]; a[p.id] = [p.raw.q, e && e.q === p.raw.q ? Math.round(now() - e.t) : 0, Math.round(now())] }
      this.#push({ a })
    } else this.#push({ q: Math.round(now()) })
    this.#advertise()
  }
  #advertise() {
    const ad = this.isHost ? { id: this.id, host: this.mine.n, map: this.cfg.map, n: this.players.length, racing: !!this.race && !this.race.over } : null, key = JSON.stringify(ad)
    if (key !== this.advert) { this.advert = key; this.api?.presence({ rm: ad }) }
  }
  #peers() {
    if (!this.room) return
    const t = now(), host = this.host
    for (const p of this.players) if (!p.me && Number.isFinite(p.raw.q) && this.echo[p.id]?.q !== p.raw.q) this.echo[p.id] = { q: p.raw.q, t }
    if (host?.me) this.known = true
    if (host && !host.me) {
      if (this.clockOf !== host.id) { this.clockOf = host.id; this.best = null }
      const self = this.players.find(p => p.me), a = self && host.raw.a?.[self.id]
      if (Array.isArray(a) && a.length === 3 && a.every(Number.isFinite) && a[2] !== this.seen) {
        this.seen = a[2]
        const rtt = t - a[0] - a[1]; // minus the time the host sat on it
        if (rtt >= 0 && rtt < 5000 && (!this.best || rtt < this.best.rtt || t - this.best.t > 20000)) this.best = { rtt, t, off: a[2] + rtt / 2 - t }
      }
      const c = host.raw.c
      if (c) { this.cfg = { laps: Math.round(fin(c.laps, 1, 5, 2)), map: mapId(c.map) }; this.known = true }
      const go = cleanGo(host.raw.go)
      if (go && go.id !== this.go?.id) {
        const mine = !!self && go.order.includes(self.id)
        // Wait for the clock before acting on a start; it arrives within a second or two of joining.
        if (!mine || this.best) {
          this.go = go
          // One that is well under way is a race this page left earlier.
          if (mine && t + this.best.off - go.at < 4000) this.#begin(go, this.best.off)
        }
      }
    }
    if (this.race) for (const id of this.race.ids) {
      const p = this.players.find(p => p.id === id), S = this.race.st[id] ||= {}
      if (!p) { S.lost ||= t; S.gone = t - S.lost > 4000 } else if (!p.me && p.raw.gid === this.race.id) {
        S.lost = 0; S.gone = p.raw.out === true
        const s = cleanState(p.raw.s)
        if (s) S.s = s
        if (Number.isFinite(p.raw.f) && p.raw.f > 5000) S.f = p.raw.f
      }
    }
    this.#advertise()
    this.#changed()
  }
  #begin(go, off) {
    const players = go.order.map(id => this.players.find(p => p.id === id)).filter(Boolean).map(({ id, me, name, paint, code }) => ({ id, me, name, paint, code }))
    if (players.length < 2 || !players.some(p => p.me)) return
    const race = this.race = { id: go.id, ids: players.map(p => p.id), st: {}, over: false }
    this.mine.r = false
    this.#push({ r: false, s: null, f: null, out: null, gid: go.id })
    const at = go.at - off // on this device's clock
    const net = {
      players,
      elapsed: () => (now() - at) / 1000,
      state: id => { const S = race.st[id]; if (S?.lost && now() - S.lost > 4000) S.gone = true; return S },
      send: s => { if (this.race === race) this.#push({ s }) },
      finish: ms => { if (this.race === race) this.#push({ f: ms }) },
    }
    this.dispatchEvent(new CustomEvent('race', { detail: { map: go.map, laps: go.laps, weather: go.weather, net, race } }))
  }
  /** Back to the party screen: from a finished race, or giving up on one. */
  endRace() { if (this.race) { this.race.over = true; this.race = null; this.#push({ out: true, s: null }); this.#changed() } }
}
