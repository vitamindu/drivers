// Routes: /api/* -> accounts, leaderboards and friends (with their socket, /api/live), /ws/<name> -> a presence hub, everything else -> static files.
export { Accounts } from './accounts.js'
export { Hub } from './hub.js'

export default {
  async fetch(req, env) {
    const url = new URL(req.url)
    const ws = url.pathname.match(/^\/ws\/(lobby|r[a-z0-9]{6})$/)
    if (!ws && !url.pathname.startsWith('/api/')) return env.ASSETS.fetch(req)
    // Only pages from this site may change anything or open a socket.
    const origin = req.headers.get('Origin')
    const socket = ws || url.pathname === '/api/live'
    if ((socket || req.headers.has('Upgrade') || req.method !== 'GET') && origin !== url.origin) return new Response('forbidden', { status: 403 })
    if (socket && req.headers.get('Upgrade') !== 'websocket') return new Response('websocket only', { status: 426 })
    if (ws) return env.HUBS.get(env.HUBS.idFromName(ws[1])).fetch(req)
    return env.ACCOUNTS.get(env.ACCOUNTS.idFromName('main')).fetch(req)
  },
}
