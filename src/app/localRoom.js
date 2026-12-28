// Development stand-in for the `room` capability: tabs of one browser over BroadcastChannel (?local=1).
export default function localRoom() {
  const peer = Math.random().toString(36).slice(2, 12), lag = +new URLSearchParams(location.search).get('lag') || 0
  const open = name => {
    const ch = new BroadcastChannel('drivers-' + name), all = new Map(), subs = new Set()
    const self = () => ({ peer, by: peer, isMe: true, sameTab: true, kind: 'viewer', guest: false, presence: mine })
    let mine = {}, closed = false, queued = false
    const post = m => setTimeout(() => closed || ch.postMessage(m), lag)
    const fire = () => { for (const f of subs) f({ peers: api.peers() }) }
    ch.onmessage = ({ data: m }) => {
      if (m.bye) all.delete(m.peer)
      else { all.set(m.peer, { peer: m.peer, by: m.peer, isMe: false, sameTab: false, kind: 'viewer', guest: false, presence: m.presence, at: Date.now() }); if (m.hello) post({ peer, presence: mine }) }
      fire()
    }
    post({ peer, presence: mine, hello: true })
    const beat = setInterval(() => { post({ peer, presence: mine }); for (const [k, p] of all) if (Date.now() - p.at > 8000) { all.delete(k); fire() } }, 2000)
    const bye = () => { if (!closed) ch.postMessage({ peer, bye: true }) }
    addEventListener('pagehide', bye)
    const api = {
      name, connected: () => true, peers: () => [self(), ...all.values()],
      onPeers: f => { subs.add(f); queueMicrotask(fire); return () => subs.delete(f) },
      onConnection: f => { queueMicrotask(() => f(true)); return () => {} },
      presence: async patch => {
        mine = { ...mine, ...patch }
        for (const k in mine) if (mine[k] === null) delete mine[k]
        if (JSON.stringify(mine).length > 4096) throw Object.assign(new Error('too big'), { code: 'invalid_argument' })
        if (!queued) { queued = true; setTimeout(() => { queued = false; post({ peer, presence: mine }); fire() }, 33) }
      },
      leave: async () => { bye(); closed = true; clearInterval(beat); subs.clear(); ch.close() },
    }
    return api
  }
  const lobby = open('lobby')
  lobby.join = async name => open(name)
  return lobby
}
