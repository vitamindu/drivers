// The scene: things that stay (sky, sun, water, shared materials) and one map at a time in W.root.
import * as THREE from 'three'
import { makeMaterials, makeWater, makeFoliage, adopt, U } from './shading.js'

// Light by time of day and weather. sun/i: directional light, env: image based light, k: sun disc and glow, skyK: sky brightness,
// fog/fd: haze colour and density, haze: glow towards the sun, hor: horizon band, wet/rain/head/sh: wetness, rain, headlights, shadow strength, ex: exposure
const CLOUD = { sun: [.86, .92, 1], i: 1.1, env: 1.25, fog: [.43, .47, .52], fd: .00055, haze: [.62, .64, .68], hor: [.80, .85, .92], k: .04, skyK: 1, wet: .25, rain: 0, head: .5, sh: .55, ex: 1.3, storm: 1 }
const RAIN = { sun: [.80, .88, 1], i: .55, env: 1.05, fog: [.33, .37, .42], fd: .00135, haze: [.42, .45, .50], hor: [.62, .68, .76], k: 0, skyK: 1, wet: 1, rain: 1, head: 1, sh: .4, ex: 1.3, storm: 1 }
const LIGHT = {
  sunset: { clear: { sun: [1, .70, .43], i: 7.2, env: 1.35, fog: [.46, .54, .66], fd: .00026, haze: [2.1, 1.25, .62], hor: [1.2, .95, .78], k: 1, skyK: 1, wet: .55, rain: 0, head: 0, sh: 1, ex: 1.3 }, cloud: CLOUD, rain: RAIN },
  day: { clear: { sun: [1, .92, .78], i: 6.6, env: 1.35, fog: [.56, .64, .75], fd: .00022, haze: [1.15, 1.08, .95], hor: [.95, 1, 1.08], k: .5, skyK: 1.1, wet: .5, rain: 0, head: 0, sh: 1, ex: 1.25 }, cloud: CLOUD, rain: RAIN },
  dusk: { clear: { sun: [.62, .66, 1], i: .7, env: 1.3, fog: [.115, .14, .23], fd: .00034, haze: [.50, .30, .26], hor: [.42, .28, .27], k: 0, skyK: .38, wet: .62, rain: 0, head: .8, sh: .6, ex: 1.65 } },
  night: { clear: { sun: [.52, .64, 1], i: .42, env: 1.4, fog: [.034, .038, .062], fd: .00042, haze: [.07, .06, .09], hor: [.11, .08, .12], k: 0, skyK: .13, wet: .72, rain: 0, head: 1, sh: .5, ex: 1.95 } },
}
for (const t of ['dusk', 'night']) {
  const c = LIGHT[t].clear, dim = (a, k) => a.map(v => v * k), q = c.skyK
  LIGHT[t].cloud = { ...c, i: c.i * .5, skyK: q * .8, fd: c.fd * 1.8, wet: .45, storm: 1, fog: dim(c.fog, 1.05), haze: dim(c.fog, 1.4), hor: dim(c.fog, 1.8) }
  LIGHT[t].rain = { ...LIGHT[t].cloud, skyK: q * .7, fd: .0015, wet: 1, rain: 1, head: 1 }
}

export function buildWorld(T, renderer) {
  const scene = new THREE.Scene(), W = { scene, sunDir: new THREE.Vector3(0, 1, 0), head: 0, ex: 1.3, foliage: [], grass: [], root: null }
  scene.fog = new THREE.FogExp2(new THREE.Color(.46, .54, .66), .00026)
  const skyTex = t => { t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.colorSpace = THREE.NoColorSpace; return t }
  if (T.sky_storm) skyTex(T.sky_storm)
  const skyU = { value: T.sky_storm }, uHor = { value: new THREE.Vector3(1.2, .95, .78) }
  // sky dome (Blender render, sqrt encoded) + matching image based light
  const skyMat = g => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: !g, uniforms: { t: skyU, uSunDir: U.uSunDir, uSunK: U.uSunK, uSkyK: U.uSkyK, uSkyR: U.uSkyR, uHor }, vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform sampler2D t; uniform vec3 uSunDir, uHor; uniform float uSunK, uSkyK, uSkyR; void main() { vec3 n = normalize( d ); float v = asin( clamp( n.y, 0., 1. ) ) / 1.5707963; vec3 c = textureLod( t, vec2( .5 + atan( n.z, n.x ) / 6.2831853, v * .998 + .001 ), ${g ? '3.' : '0.'} ).rgb; c = c * c * uSkyR * uSkyK;
 ${g ? 'c = min( c, vec3( 5. ) ); float k = smoothstep( .02, -.10, n.y ); c = mix( c, mix( vec3( .10, .12, .13 ), vec3( .17, .13, .09 ), .5 + .5 * n.x ) * min( uSkyK, 1. ), k );' : 'float s = max( dot( n, uSunDir ), 0. ); c += uSunK * vec3( 1., .62, .3 ) * ( pow( s, 24. ) * .35 + pow( s, 5000. ) * 30. ); c = mix( c, uHor * ( .55 + .5 * uSunK * pow( s, 3. ) ), smoothstep( .05, .0, n.y ) * .55 );'} gl_FragColor = vec4( c, 1. ); }` })
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), skyMat(false)); dome.frustumCulled = false; dome.renderOrder = 5; scene.add(dome)
  const es = new THREE.Scene(), ed = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), skyMat(true)); ed.frustumCulled = false; es.add(ed); const pm = new THREE.PMREMGenerator(renderer)
  const dl = W.sun = new THREE.DirectionalLight(new THREE.Color(1, .70, .43), 7.2); dl.castShadow = true; dl.shadow.mapSize.set(2048, 2048); dl.shadow.bias = -.0004; dl.shadow.normalBias = .035; dl.shadow.radius = 2; const sc = dl.shadow.camera; sc.near = 1; sc.far = 420; scene.add(dl, dl.target); W.shadowR = 62
  const M = W.mats = makeMaterials(T, renderer.capabilities.getMaxAnisotropy())
  W.water = new THREE.Mesh(new THREE.PlaneGeometry(14000, 14000, 1, 1).rotateX(-Math.PI / 2), makeWater(T, skyU)); scene.add(W.water)
  // Solid things need no texture in the shadow pass (three would otherwise hold on to the last map's textures in its shared depth material)
  const solid = new THREE.MeshDepthMaterial(), noMap = (r, o, c, sc, g, depth) => { depth.map = null }, solidShadow = o => { if (!o.material.alphaTest && !o.material.alphaToCoverage) { o.customDepthMaterial = solid; o.onBeforeShadow = noMap } }
  const keep = new Set([solid, ...Object.values(M), ...Object.values(T)])
  let sky = null, light = LIGHT.sunset, env = {}, envs = {}, own = [], small = [], kinds = []

  /** Replace the map. `A`: { world, props, propsJson, track, foliage, scatter, tex: { sky, foliage_c, foliage_n } } */
  W.setMap = A => {
    W.clearMap()
    const track = A.track, root = W.root = new THREE.Group(), adopted = new Map(); env = track.env || {}; light = LIGHT[env.time] || LIGHT.sunset
    root.matrixAutoUpdate = false; own = Object.values(A.tex); sky = skyTex(A.tex.sky)
    W.sunDir.set(...track.sunDir).normalize(); U.uSunDir.value.copy(W.sunDir); U.uTunU.value = track.tunnelU || 24; U.uHalf.value = track.half; U.uLampS.value.set(...(track.tunLamp || [6.4, 7])); U.uGround.value.set(...(env.ground || [1, 1, 1]))
    if (track.tunnel) U.uTunS.value.set(track.tunnel[0] * track.ds, track.tunnel[1] * track.ds); else U.uTunS.value.set(-99, -99)
    U.uNeon.value.set(-99, -99, -99, -99); (env.neon || []).forEach((v, i) => U.uNeon.value.setComponent(i, v * track.ds))
    const setup = o => { const n = o.material.name, hasC = !!o.geometry.attributes.color; if (M[n]) { o.material = M[n]; return } const key = o.material.uuid + hasC; let m = adopted.get(key); if (!m) { m = o.material.clone(); if (/^(window|neon)/i.test(n)) m.emissiveIntensity = Math.max(2.2, m.emissiveIntensity); adopt(m, hasC); adopted.set(key, m) } o.material = m }
    const colorFix = o => { const a = o.geometry.attributes.color; if (a && a.itemSize === 3) { const b = new Float32Array(a.count * 4); for (let i = 0; i < a.count; i++) { b[i * 4] = a.getX(i); b[i * 4 + 1] = a.getY(i); b[i * 4 + 2] = a.getZ(i); b[i * 4 + 3] = 1 } o.geometry.setAttribute('color', new THREE.BufferAttribute(b, 4)) } }
    const flat = new Set([M.Road, M.Curb, M.Lamp, M.TunnelWall, M.Terrain]) // these cast nothing worth drawing: their sun visibility is baked
    A.world.scene.updateMatrixWorld(true)
    A.world.scene.traverse(o => { if (!o.isMesh) return; colorFix(o); setup(o); const far = /^F_/.test(o.name) || /^F_/.test(o.parent?.name || ''); o.receiveShadow = !far && o.material !== M.Lamp; o.castShadow = !far && !flat.has(o.material); solidShadow(o); o.matrixAutoUpdate = false; o.updateMatrix() })
    root.add(A.world.scene)
    if (A.foliage) plant(A, root, track)
    if (A.props && A.propsJson) furnish(A, root, setup, colorFix)
    scene.add(root); W.weather = null; W.setWeather('clear')
  }
  /** Free everything that belongs to the current map only. */
  W.clearMap = () => {
    if (!W.root) return
    scene.remove(W.root); const gone = new Set()
    W.root.traverse(o => { if (o.isInstancedMesh) o.dispose(); if (o.geometry) gone.add(o.geometry); if (o.material && !keep.has(o.material)) { gone.add(o.material); if (o.customDepthMaterial && !keep.has(o.customDepthMaterial)) gone.add(o.customDepthMaterial); for (const k of ['map', 'normalMap', 'emissiveMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'alphaMap']) if (o.material[k] && !keep.has(o.material[k])) gone.add(o.material[k]) } })
    for (const t of own) gone.add(t); for (const g of gone) { g.dispose(); g.image?.close?.() }
    for (const e of Object.values(envs)) e.dispose()
    envs = {}; own = []; small = []; kinds = []; last.x = 1e9; sky = null; W.root = null; W.foliage = []; W.grass = []; scene.environment = null; skyU.value = T.sky_storm
  }

  function plant(A, root, track) {
    const F = makeFoliage(A.tex.foliage_c, A.tex.foliage_n, A.foliage), D = A.scatter, n = D.length / 7, cells = new Map(), kn = track.kinds, base = new THREE.PlaneGeometry(1, 1); base.translate(0, .5, 0)
    const at = A.tex.foliage_c; at.colorSpace = THREE.SRGBColorSpace; at.wrapS = at.wrapT = THREE.ClampToEdgeWrapping; at.anisotropy = 4; F.material.alphaToCoverage = true
    const lit = env.lamp ? roadDistance(track) : null
    for (let i = 0; i < n; i++) { const k = kn[D[i * 7]], m = A.foliage.kinds[k]; if (!m) continue; const g = k === 'grass', C = g ? 90 : 230, key = (g ? 'g' : 't') + Math.floor(D[i * 7 + 1] / C) + ',' + Math.floor(D[i * 7 + 3] / C); (cells.get(key) || cells.set(key, []).get(key)).push([i, m, g]) }
    const [cw, ch] = A.foliage.cell, ia = (a, k) => new THREE.InstancedBufferAttribute(a, k), v = new THREE.Vector3()
    for (const [key, L] of cells) {
      const g = new THREE.InstancedBufferGeometry(); g.index = base.index; for (const a of ['position', 'normal', 'uv']) g.attributes[a] = base.attributes[a]
      const N = L.length, p = new Float32Array(N * 3), u = new Float32Array(N * 4), dm = new Float32Array(N * 4), s = new Float32Array(N), t = new Float32Array(N), la = new Float32Array(N), bb = new THREE.Box3()
      L.forEach(([i, m, gr], j) => { const o = i * 7, r1 = D[o + 4], r2 = D[o + 5], sc = .72 + r1 * .6, view = Math.floor(r2 * 997) % m.views, w = m.cell ? m.cell[0] : cw, h = m.cell ? m.cell[1] : ch; p.set([D[o + 1], D[o + 2], D[o + 3]], j * 3); u.set([(m.u0 ?? 0) + view * w, m.v0 ?? m.row * h, w, h], j * 4); dm.set([m.w * sc, m.h * sc, gr ? 1 : 0, r2 > .5 ? 1 : -1], j * 4); s[j] = D[o + 6]; t[j] = (r1 * 7.3 + r2 * 3.1) % 1; if (lit) la[j] = .75 * Math.max(0, 1 - Math.max(0, lit(D[o + 1], D[o + 3]) - 13) / 26); bb.expandByPoint(v.set(D[o + 1], D[o + 2], D[o + 3])) })
      g.setAttribute('iPos', ia(p, 3)); g.setAttribute('iUv', ia(u, 4)); g.setAttribute('iDim', ia(dm, 4)); g.setAttribute('iSun', ia(s, 1)); g.setAttribute('iTint', ia(t, 1)); g.setAttribute('iLamp', ia(la, 1)); g.instanceCount = N; bb.expandByScalar(9); bb.max.y += 12; g.boundingSphere = bb.getBoundingSphere(new THREE.Sphere()); g.boundingBox = bb
      const m = new THREE.Mesh(g, F.material); m.customDepthMaterial = F.depth; m.castShadow = key[0] === 't'; m.receiveShadow = true; m.matrixAutoUpdate = false; root.add(m); if (key[0] === 'g') { W.grass.push(m); small.push([m, g.boundingSphere, 100]) } else W.foliage.push(m)
    }
  }
  /** Distance from a point to the centre line, for points near it (99 beyond ~50 m). */
  function roadDistance(t) {
    const C = 50, H = new Map(), k = (a, b) => Math.floor(a / C) + ',' + Math.floor(b / C); for (let i = 0; i < t.n; i += 3) { const q = k(t.x[i], t.z[i]); (H.get(q) || H.set(q, []).get(q)).push(i) }
    return (x, z) => { let b = 99 * 99; for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) for (const i of H.get(k(x + a * C, z + c * C)) || []) b = Math.min(b, (x - t.x[i]) ** 2 + (z - t.z[i]) ** 2); return Math.sqrt(b) }
  }
  // Props: one InstancedMesh per prototype part. As the camera moves it is refilled with the instances worth drawing, nearest first.
  function furnish(A, root, setup, colorFix) {
    const P0 = new THREE.Object3D(), mm = new THREE.Matrix4(), protos = {}; A.props.scene.updateMatrixWorld(true); A.props.scene.traverse(o => { if (A.propsJson[o.name] && !protos[o.name]) protos[o.name] = o })
    for (const [k, list] of Object.entries(A.propsJson)) {
      const P = protos[k]; if (!P) { console.warn('prop missing', k); continue } if (!list.length) continue
      const size = new THREE.Box3().setFromObject(P).getSize(new THREE.Vector3()).length(), n = list.length, bake = new Float32Array(n * 2), kind = { n, size, far: Math.min(1700, Math.max(140, size * 130)), pos: new Float32Array(n * 3), bake, parts: [], near: 0, count: 0 }
      list.forEach((q, i) => { kind.pos.set([q[0], q[1], q[2]], i * 3); bake[i * 2] = q[5] ?? 1; bake[i * 2 + 1] = q[6] ?? 1 })
      P.traverse(c => { if (!c.isMesh) return; colorFix(c); setup(c); const local = c.matrixWorld // prototypes stand at the origin; their nodes carry the packed file's scale
        const im = new THREE.InstancedMesh(c.geometry, c.material, n), all = new Float32Array(n * 16), ib = new THREE.InstancedBufferAttribute(new Float32Array(n * 2), 2)
        list.forEach((q, i) => { P0.position.set(q[0], q[1], q[2]); P0.rotation.set(0, q[3], 0); P0.scale.setScalar(q[4] ?? 1); P0.updateMatrix(); mm.multiplyMatrices(P0.matrix, local).toArray(all, i * 16) })
        c.geometry.setAttribute('iBake', ib); im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); ib.setUsage(THREE.DynamicDrawUsage); im.frustumCulled = false; im.matrixAutoUpdate = false; im.receiveShadow = true; im.castShadow = size > .8; im.count = 0; solidShadow(im); const plain = !!im.customDepthMaterial
        im.onBeforeShadow = (r, o, c, sc, g, depth) => { im.count = kind.near; if (plain) depth.map = null }; im.onAfterShadow = () => { im.count = kind.count }
        root.add(im); kind.parts.push({ im, all, ib }) })
      kinds.push(kind)
    }
  }
  const last = new THREE.Vector4(1e9, 0, 0, 0), dir = new THREE.Vector3()
  /** Choose what is worth drawing from here: small things only nearby, nothing well behind the camera. */
  W.cull = cam => {
    const p = cam.position; for (const [m, s, far] of small) m.visible = m.userData.off !== true && p.distanceTo(s.center) < s.radius + far
    cam.getWorldDirection(dir); if (Math.hypot(p.x - last.x, p.z - last.y) < 8 && dir.x * last.z + dir.z * last.w > .985) return
    last.set(p.x, p.z, dir.x, dir.z)
    for (const K of kinds) {
      const L = [], q = K.pos; for (let i = 0; i < K.n; i++) { const x = q[i * 3] - p.x, z = q[i * 3 + 2] - p.z, d = Math.hypot(x, z); if (d < K.far && (d < 70 + K.size || x * dir.x + z * dir.z > d * .28)) L.push([d, i]) }
      L.sort((a, b) => a[0] - b[0]); K.count = L.length; K.near = 0; while (K.near < L.length && L[K.near][0] < W.shadowR * 1.7 + K.size) K.near++
      for (const { im, all, ib } of K.parts) { const M4 = im.instanceMatrix, a = M4.array; L.forEach(([, i], j) => { for (let k = 0; k < 16; k++) a[j * 16 + k] = all[i * 16 + k]; ib.array[j * 2] = K.bake[i * 2]; ib.array[j * 2 + 1] = K.bake[i * 2 + 1] }); im.count = L.length; im.visible = L.length > 0; for (const t of [M4, ib]) { t.clearUpdateRanges(); t.addUpdateRange(0, L.length * t.itemSize); t.needsUpdate = true } }
    }
  }

  W.setWeather = w => {
    if (W.weather === w) return; W.weather = w; const p = { ...(light[w] || light.clear) }
    if (w === 'clear') { if (env.sunI != null) p.i = env.sunI; if (env.envI != null) p.env = env.envI; if (env.fogD != null) p.fd = env.fogD; for (const k of ['sun', 'fog', 'haze', 'hor']) if (env[k]) p[k] = env[k] }
    skyU.value = p.storm && T.sky_storm ? T.sky_storm : sky; uHor.value.set(...p.hor); U.uSunK.value = p.k; U.uSkyK.value = p.skyK; U.uSkyR.value = skyU.value === T.sky_storm ? 4 : 16
    if (!envs[w]) envs[w] = pm.fromScene(es, 0, .1, 10)
    scene.environment = envs[w].texture; scene.environmentIntensity = p.env; dl.color.setRGB(...p.sun); dl.intensity = p.i; dl.shadow.intensity = p.sh; scene.fog.color.setRGB(...p.fog); scene.fog.density = p.fd; U.uHaze.value.set(...p.haze); U.uWet.value = p.wet; U.uRain.value = p.rain; W.head = p.head; W.ex = p.ex
    const l = env.lamp || [0, 0, 0], li = env.lampI ?? 1; U.uLamp.value.set(...l).multiplyScalar(li * 1.6); W.lamp = env.lamp ? li : 0; U.uNeonK.value = env.neon ? (w === 'rain' ? 1.5 : 1) * (env.neonI ?? 1) : 0
  }
  const tmp = new THREE.Vector3(), rr = new THREE.Vector3(), uu = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), sun = W.sunDir
  W.follow = (x, y, z, fx, fz) => {                           // texel-snapped shadow window ahead of the car
    const R = W.shadowR, c = dl.shadow.camera; if (c.right !== R) { c.left = -R; c.right = R; c.top = R * .62; c.bottom = -R * .62; c.updateProjectionMatrix() }
    tmp.set(x + fx * R * .62, y, z + fz * R * .62); const tx = 2 * R / dl.shadow.mapSize.x; rr.crossVectors(up, sun).normalize(); uu.crossVectors(sun, rr); const a = Math.round(tmp.dot(rr) / tx) * tx, b = Math.round(tmp.dot(uu) / tx) * tx, d = tmp.dot(sun); tmp.set(0, 0, 0).addScaledVector(rr, a).addScaledVector(uu, b).addScaledVector(sun, d); dl.target.position.copy(tmp); dl.position.copy(tmp).addScaledVector(sun, 260); dl.target.updateMatrixWorld(); dl.updateMatrixWorld()
  }
  return W
}
