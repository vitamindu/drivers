// Packs dist/ into the Worker itself, for places where Wrangler's static asset upload cannot be used
// (it signs in with a second, short-lived token, which a credential-injecting proxy overwrites).
// Same Worker, same storage: `wrangler deploy` can take over from it at any time.
import fs from 'node:fs'
import path from 'node:path'
import { createHash } from 'node:crypto'

const root = path.join(import.meta.dirname, '..'), dist = path.join(root, 'dist'), out = path.join(root, '.embed')
const TYPES = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json', webp: 'image/webp', png: 'image/png', svg: 'image/svg+xml', glb: 'model/gltf-binary', woff2: 'font/woff2', wasm: 'application/wasm' }
fs.rmSync(out, { recursive: true, force: true })
fs.mkdirSync(out)
const files = fs.readdirSync(dist, { recursive: true }).filter(f => fs.statSync(path.join(dist, f)).isFile() && f !== '_headers')
const imports = [], rows = []
files.forEach((f, i) => {
  const data = fs.readFileSync(path.join(dist, f)), url = '/' + f.split(path.sep).join('/')
  fs.writeFileSync(path.join(out, `f${i}.bin`), data)
  imports.push(`import f${i} from './f${i}.bin'`)
  const cache = /\/manifest\.json$/.test(url) ? 'no-cache' : /\/thumb\.webp$/.test(url) ? 'public, max-age=86400' : /^\/(code|assets)\//.test(url) ? 'public, max-age=31536000, immutable' : 'no-cache' // same rules as public/_headers
  rows.push(`  ${JSON.stringify(url)}: [f${i}, ${JSON.stringify(TYPES[url.split('.').pop()] || 'application/octet-stream')}, ${JSON.stringify(cache)}, '"${createHash('sha256').update(data).digest('hex').slice(0, 20)}"'],`)
})
fs.writeFileSync(path.join(out, 'index.js'), `${imports.join('\n')}
import app from '../server/index.js'
export { Accounts, Hub } from '../server/index.js'
const FILES = {
${rows.join('\n')}
}
const ASSETS = { fetch(req) {
  const p = new URL(req.url).pathname, f = Object.hasOwn(FILES, p === '/' ? '/index.html' : p) && FILES[p === '/' ? '/index.html' : p]
  if (!f) return new Response('not found', { status: 404 })
  if (req.method !== 'GET' && req.method !== 'HEAD') return new Response(null, { status: 405 })
  const headers = { 'Content-Type': f[1], 'Cache-Control': f[2], ETag: f[3], 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'same-origin' }
  if (req.headers.get('If-None-Match')?.replace('W/', '') === f[3]) return new Response(null, { status: 304, headers })
  return new Response(req.method === 'HEAD' ? null : f[0], { headers })
} }
export default { fetch: (req, env) => app.fetch(req, { ACCOUNTS: env.ACCOUNTS, HUBS: env.HUBS, ASSETS }) }
`)
const config = JSON.parse(fs.readFileSync(path.join(root, 'wrangler.jsonc'), 'utf8').replace(/^\s*\/\/.*$/gm, ''))
delete config.assets
delete config.$schema
config.main = 'index.js'
config.rules = [{ type: 'Data', globs: ['**/*.bin'], fallthrough: false }]
fs.writeFileSync(path.join(out, 'wrangler.json'), JSON.stringify(config, null, 2))
const mb = files.reduce((a, f) => a + fs.statSync(path.join(dist, f)).size, 0) / 1e6
console.log(files.length, 'files embedded,', mb.toFixed(1), 'MB')
if (mb > 60) throw new Error('A Worker may hold at most 64 MB; use `npm run deploy` (static assets) instead')
