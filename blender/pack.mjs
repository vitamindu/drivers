// Compress raw Blender GLBs: node blender/pack.mjs  (needs @gltf-transform/{core,functions,extensions}, meshoptimizer; TOOLS=dir with node_modules)
import { createRequire } from 'module'; import path from 'path'; import { createHash } from 'crypto'; import fs from 'fs'; import { pathToFileURL } from 'url'
const req = createRequire(path.join(process.env.TOOLS || process.cwd(), 'x.js')), imp = n => import(pathToFileURL(req.resolve(n)).href)
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), F = await imp('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = await imp('meshoptimizer')
await MeshoptEncoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const root = path.resolve(import.meta.dirname, '..')
// arguments: 'car' (car + distant car) or map ids; only the manifests are rewritten without any
const pack = async (src, dst, extra = []) => {
  if (!fs.existsSync(src)) return console.warn('missing', src)
  const d = await io.read(src)
  await d.transform(F.dedup({ propertyTypes: ['Accessor', 'Mesh', 'Texture'] }), F.weld(), ...extra, F.meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }))
  await io.write(dst, d); console.log(path.relative(root, dst), fs.statSync(src).size, '->', fs.statSync(dst).size)
}
// The car as few draw calls: small parts and whole wheels become one mesh with the material's number in COLOR_0.g (see PARTS in shading.js).
const PARTS = ['Paint', 'Carbon', 'Dark', 'Glass', 'Rim', 'Tyre', 'Disc', 'Caliper', 'Chrome', 'HeadLight', 'TailLight'], OWN = ['Paint', 'Carbon', 'Glass', 'Lens']
const packCar = async (dst, ratio) => { // ratio 1: as modelled; <1 simplified; 0: one mesh of a few thousand triangles for distance and shadows
  const d = await io.read(`${root}/blender/out/car.glb`); await d.transform(F.dedup({ propertyTypes: ['Accessor', 'Mesh'] }), F.weld())
  if (ratio && ratio < 1) await d.transform(F.simplify({ simplifier: MeshoptSimplifier, ratio, error: .003 }))
  const g = d.getRoot(), buf = g.listBuffers()[0] || d.createBuffer(), mat = d.createMaterial('Parts')
  const merge = list => { // [prim, matrix-free offset, mirrored]
    const P = [], N = [], C = [], I = []
    for (const [p, o, turn] of list) {
      const a = p.getAttribute('POSITION'), n = p.getAttribute('NORMAL'), c = p.getAttribute('COLOR_0'), base = P.length / 3, id = PARTS.indexOf(p.getMaterial().getName()), v = [0, 0, 0], w = [1, 1, 1, 1], s = turn ? -1 : 1
      for (let i = 0; i < a.getCount(); i++) { a.getElement(i, v); P.push(v[0] * s + o[0], v[1] + o[1], v[2] * s + o[2]); n.getElement(i, v); N.push(v[0] * s, v[1], v[2] * s); if (c) c.getElement(i, w); C.push(w[0], id / 16, 1, 1) }
      const ix = p.getIndices(); for (let i = 0; i < ix.getCount(); i++) I.push(base + ix.getScalar(i))
    }
    return { P: new Float32Array(P), N: new Float32Array(N), C: new Float32Array(C), I: new Uint32Array(I) }
  }
  const prim = m => { const acc = (t, a) => d.createAccessor().setType(t).setArray(a).setBuffer(buf); return d.createPrimitive().setMaterial(mat).setIndices(acc('SCALAR', m.I)).setAttribute('POSITION', acc('VEC3', m.P)).setAttribute('NORMAL', acc('VEC3', m.N)).setAttribute('COLOR_0', acc('VEC4', m.C)) }
  const node = n => g.listNodes().find(x => x.getName().split('.')[0] === n), body = node('Body'), bt = body.getTranslation(), wheel = { WheelF: node('WheelF'), WheelR: node('WheelR') }
  if (ratio) {
    const bm = body.getMesh(), small = bm.listPrimitives().filter(p => !OWN.includes(p.getMaterial().getName())); bm.addPrimitive(prim(merge(small.map(p => [p, [0, 0, 0]])))); small.forEach(p => { bm.removePrimitive(p); p.dispose() })
    for (const w of Object.values(wheel)) { const m = w.getMesh(), all = m.listPrimitives(); const q = prim(merge(all.map(p => [p, [0, 0, 0]]))); all.forEach(p => { m.removePrimitive(p); p.dispose() }); m.addPrimitive(q) }
  } else {
    const list = body.getMesh().listPrimitives().filter(p => p.getMaterial().getName() !== 'Lens').map(p => [p, bt])
    for (const [n, x, z, r] of [['WheelF', 1.38, .855, .345], ['WheelF', 1.38, -.855, .345], ['WheelR', -1.32, .84, .36], ['WheelR', -1.32, -.84, .36]]) for (const p of wheel[n].getMesh().listPrimitives()) list.push([p, [x, r, z], z > 0])
    const m = merge(list), st = m.P.length / 3, A = new Float32Array(st * 4); for (let i = 0; i < st; i++) A.set([m.N[i * 3], m.N[i * 3 + 1], m.N[i * 3 + 2], m.C[i * 4 + 1] * 16], i * 4)
    const [ix] = MeshoptSimplifier.simplifyWithAttributes(m.I, m.P, 3, A, 4, [.4, .4, .4, .5], null, 4200 * 3, .05, ['Permissive', 'Prune']); m.I = ix
    for (const x of g.listNodes()) if (x !== body) x.dispose(); body.setTranslation([0, 0, 0]).setMesh(d.createMesh('Far').addPrimitive(prim(m))).setName('Far')
  }
  await d.transform(F.prune(), F.weld(), F.meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10, quantizeColor: 8 }))
  await io.write(dst, d); console.log(path.relative(root, dst), fs.statSync(dst).size, g.listMeshes().map(m => m.getName() + ' ' + m.listPrimitives().map(p => p.getMaterial().getName() + ':' + p.getIndices().getCount() / 3)).join(' | '))
}
const manifest = dir => { const files = {}; for (const f of fs.readdirSync(dir).sort()) if (f !== 'manifest.json' && fs.statSync(`${dir}/${f}`).isFile()) files[f] = { size: fs.statSync(`${dir}/${f}`).size, hash: createHash('sha256').update(fs.readFileSync(`${dir}/${f}`)).digest('hex').slice(0, 10) }
  fs.writeFileSync(`${dir}/manifest.json`, JSON.stringify({ files })); console.log(path.relative(root, dir), (Object.values(files).reduce((a, b) => a + b.size, 0) / 1e6).toFixed(2), 'MB') }
const A = `${root}/public/assets`
for (const n of process.argv.slice(2)) {
  if (n === 'car') { await packCar(`${A}/car.glb`, 1); await packCar(`${A}/car_lod.glb`, .22); await packCar(`${A}/car_far.glb`, 0) }
  else for (const g of ['world', 'props']) await pack(`${root}/blender/out/${n}/${g}.glb`, `${A}/maps/${n}/${g}.glb`)
}
manifest(A); for (const m of fs.readdirSync(`${A}/maps`)) manifest(`${A}/maps/${m}`)
