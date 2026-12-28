// Compress raw Blender GLBs: node blender/pack.mjs  (needs @gltf-transform/{core,functions,extensions}, meshoptimizer; TOOLS=dir with node_modules)
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'; import { pathToFileURL } from 'url'
const req = createRequire(path.join(process.env.TOOLS || process.cwd(), 'x.js')), imp = n => import(pathToFileURL(req.resolve(n)).href)
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = await imp('meshoptimizer')
await MeshoptEncoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const root = path.resolve(import.meta.dirname, '..')
for (const n of process.argv.slice(2).length ? process.argv.slice(2) : ['car', 'car_lod', 'world', 'props']) {
  const src = `${root}/blender/out/${n === 'car_lod' ? 'car' : n}.glb`; if (!fs.existsSync(src)) continue
  const d = await io.read(src)
  await d.transform(F.dedup({ propertyTypes: ['Accessor', 'Mesh', 'Texture'] }), F.weld(), ...(n === 'car_lod' ? [F.simplify({ simplifier: MeshoptSimplifier, ratio: .22, error: .003 })] : []), F.meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }))
  await io.write(`${root}/public/assets/${n}.glb`, d); console.log(n, fs.statSync(src).size, '->', fs.statSync(`${root}/public/assets/${n}.glb`).size)
}
const files = {}; for (const f of fs.readdirSync(`${root}/public/assets`).sort()) if (f !== 'manifest.json') files[f] = fs.statSync(`${root}/public/assets/${f}`).size
fs.writeFileSync(`${root}/public/assets/manifest.json`, JSON.stringify({ files })); console.log('total', Object.values(files).reduce((a, b) => a + b) / 1e6, 'MB')
