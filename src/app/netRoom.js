// Client for server/hub.js: who is connected, and the presence object each of them keeps up to date.
// Reconnects by itself under the same id and sends its whole presence again.
import { CIRCUITS } from './maps.js'

const key = Array.from(crypto.getRandomValues(new Uint8Array(24)), b => (b % 36).toString(36)).join('') // one per open page
const LAG = import.meta.env.DEV ? +new URLSearchParams(location.search).get('lag') || 0 : 0

export class NetRoom {
  peer = ''
  connected = false
  #all = new Map(); #mine = {}; #out = null; #subs = { peers: new Set(), connection: new Set(), closed: new Set() }
  #tries = 0; #left = false; #list = null
  constructor(name) { this.name = name; this.#open() }

  #open() {
    const ws = this.ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/${this.name}?k=${key}&v=${CIRCUITS}`)
    let seen = Date.now(), opened = false
    const beat = setInterval(() => { if (Date.now() - seen > 25000) ws.close(); else if (ws.readyState === 1) ws.send('ping') }, 10000)
    const early = setTimeout(() => { if (!opened) ws.close() }, 8000)
    ws.onmessage = e => {
      seen = Date.now()
      if (e.data === 'pong') return
      LAG ? setTimeout(() => this.#take(JSON.parse(e.data)), LAG) : this.#take(JSON.parse(e.data))
      opened = true
    }
    ws.onclose = e => {
      clearInterval(beat); clearTimeout(early)
      if (this.#left) return
      if (this.connected) { this.connected = false; this.#fire('connection', false) }
      this.#tries++
      if (e.code === 4001 || (!this.peer && this.#tries > 3)) return this.#end()
      this.timer = setTimeout(() => this.#open(), Math.min(8000, 400 * 2 ** this.#tries) * (0.7 + Math.random() * 0.6))
    }
  }
  #end() { this.#left = true; this.#fire('closed') }
  #take(m) {
    if (this.#left) return
    if (m.t === 'hi') {
      this.peer = m.peer
      this.#all = new Map(Object.entries(m.peers))
      this.#tries = 0
      this.connected = true
      this.#out = { ...this.#mine }
      this.#flush()
      this.#fire('connection', true)
    } else if (m.t === 'x') this.#all.delete(m.id)
    else if (m.t === 'p') this.#all.set(m.id, apply(this.#all.get(m.id) || {}, m.d))
    this.#list = null
    this.#fire('peers')
  }
  #fire(kind, v) { for (const f of [...this.#subs[kind]]) f(v) }
  #on(kind, f) { this.#subs[kind].add(f); return () => this.#subs[kind].delete(f) }
  onPeers(f) { queueMicrotask(f); return this.#on('peers', f) }
  onConnection(f) { queueMicrotask(() => f(this.connected)); return this.#on('connection', f) }
  /** The server cannot be reached at all, or this seat was taken by another connection. */
  onClosed(f) { return this.#on('closed', f) }

  /** Everyone here, this page included. */
  peers() {
    return this.#list ||= [{ peer: this.peer, me: true, presence: this.#mine }, ...[...this.#all].map(([peer, presence]) => ({ peer, me: false, presence }))]
  }
  /** Change some of my fields (null removes one). Changes within a few frames go out as one message. */
  presence(patch) {
    this.#mine = apply(this.#mine, patch)
    this.#list = null
    this.#out = { ...this.#out, ...patch }
    this.timerOut ||= setTimeout(() => { this.timerOut = 0; this.#flush() }, 25)
  }
  #flush() {
    if (this.ws.readyState !== 1 || !this.connected || !this.#out) return
    if (Object.keys(this.#out).length) this.ws.send(JSON.stringify(this.#out))
    this.#out = null
  }
  leave() { this.#left = true; clearTimeout(this.timer); this.ws.close() }
}
function apply(old, patch) {
  const m = new Map(Object.entries(old))
  for (const [k, v] of Object.entries(patch || {})) v === null ? m.delete(k) : m.set(k, v)
  return Object.fromEntries(m)
}
