// A group of connected players who see each other's presence (the lobby, or one race party).
//   server -> client  {t:'hi', peer, peers:{id: presence}}   {t:'p', id, d: patch}   {t:'x', id}
//   client -> server  a patch object; null removes a field
import { DurableObject } from 'cloudflare:workers'

const MAX_BYTES = 4096, RATE = 60
const VOLATILE = 's' // car state, sent ~16 times a second: relayed, never persisted

export class Hub extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env)
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'))
    this.live = new Map() // socket -> {id, presence, tokens, at}
    for (const ws of ctx.getWebSockets()) { const a = ws.deserializeAttachment(); if (a) this.live.set(ws, { ...a, tokens: RATE, at: 0 }) }
  }
  async fetch(req) {
    const url = new URL(req.url), key = url.searchParams.get('k') || ''
    if (!/^[a-z0-9]{16,40}$/i.test(key)) return new Response('bad key', { status: 400 })
    // The public id is a hash, so nobody can take over another player's seat by knowing it.
    const id = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key)))].slice(0, 6).map(b => b.toString(16).padStart(2, '0')).join('')
    for (const [ws, p] of this.live) if (p.id === id) { this.live.delete(ws); try { ws.close(4001, 'replaced') } catch { /* gone */ } }
    if (this.live.size >= (url.pathname === '/ws/lobby' ? 500 : 8)) return new Response('full', { status: 409 })
    const [client, ws] = Object.values(new WebSocketPair())
    this.ctx.acceptWebSocket(ws)
    const me = { id, presence: {}, tokens: RATE, at: Date.now() }
    ws.serializeAttachment({ id, presence: {} })
    ws.send(JSON.stringify({ t: 'hi', peer: id, peers: Object.fromEntries([...this.live.values()].map(p => [p.id, p.presence])) }))
    this.live.set(ws, me)
    this.#send({ t: 'p', id, d: {} }, ws)
    return new Response(null, { status: 101, webSocket: client })
  }
  webSocketMessage(ws, raw) {
    const me = this.live.get(ws)
    if (!me || typeof raw !== 'string' || raw.length > MAX_BYTES) return
    const t = Date.now()
    me.tokens = Math.min(RATE, me.tokens + (t - me.at) / 1000 * RATE)
    me.at = t
    if (me.tokens < 1) return
    me.tokens--
    let patch
    try { patch = JSON.parse(raw) } catch { return }
    if (!patch || typeof patch !== 'object' || Array.isArray(patch)) return
    const next = new Map(Object.entries(me.presence))
    let keep = false
    for (const [k, v] of Object.entries(patch)) { if (k !== VOLATILE) keep = true; v === null ? next.delete(k) : next.set(k, v) }
    const presence = Object.fromEntries(next)
    if (JSON.stringify(presence).length > MAX_BYTES) return
    me.presence = presence
    if (keep) ws.serializeAttachment({ id: me.id, presence: { ...presence, [VOLATILE]: undefined } })
    this.#send({ t: 'p', id: me.id, d: patch }, ws)
  }
  webSocketClose(ws) { this.#gone(ws) }
  webSocketError(ws) { this.#gone(ws) }
  #gone(ws) {
    const me = this.live.get(ws)
    if (!me) return
    this.live.delete(ws)
    this.#send({ t: 'x', id: me.id })
  }
  #send(msg, except) {
    const s = JSON.stringify(msg)
    for (const ws of this.live.keys()) if (ws !== except) try { ws.send(s) } catch { /* closing */ }
  }
}
