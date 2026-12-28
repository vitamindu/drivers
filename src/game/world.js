import * as THREE from 'three'
import { makeMaterials, makeWater, makeFoliage, adopt, U } from './shading.js'
export function buildWorld(A, renderer) {
  const scene = new THREE.Scene(), W = { scene }; const sun = new THREE.Vector3(...A.track.sunDir).normalize(); U.uSunDir.value.copy(sun); W.sunDir = sun
  scene.fog = new THREE.FogExp2(new THREE.Color(.46, .54, .66), .00026); scene.fog.density = .00026
  // sky dome (Blender render, sqrt encoded) + matching image based light
  const st = A.tex.sky; st.wrapS = THREE.RepeatWrapping; st.minFilter = THREE.LinearMipmapLinearFilter; st.colorSpace = THREE.NoColorSpace
  const skyU = { value: st }, uHor = { value: new THREE.Vector3(1.2, .95, .78) }; for (const t of [st, A.tex.sky_storm]) if (t) { t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.colorSpace = THREE.NoColorSpace }
  const skyMat = g => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: !g, uniforms: { t: skyU, uSunDir: U.uSunDir, uSunK: U.uSunK, uHor }, vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform sampler2D t; uniform vec3 uSunDir, uHor; uniform float uSunK; void main() { vec3 n = normalize( d ); float v = asin( clamp( n.y, 0., 1. ) ) / 1.5707963; vec3 c = ${g ? 'textureLod' : 'textureLod'}( t, vec2( .5 + atan( n.z, n.x ) / 6.2831853, v * .998 + .001 ), ${g ? '3.' : '0.'} ).rgb; c = c * c * 16.;
 ${g ? 'c = min( c, vec3( 5. ) ); float k = smoothstep( .02, -.10, n.y ); c = mix( c, mix( vec3( .10, .12, .13 ), vec3( .17, .13, .09 ), .5 + .5 * n.x ), k );' : 'float s = max( dot( n, uSunDir ), 0. ); c += uSunK * vec3( 1., .62, .3 ) * ( pow( s, 24. ) * .35 + pow( s, 5000. ) * 30. ); c = mix( c, uHor * ( .55 + .5 * uSunK * pow( s, 3. ) ), smoothstep( .05, .0, n.y ) * .55 );'} gl_FragColor = vec4( c, 1. ); }` })
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), skyMat(false)); dome.frustumCulled = false; dome.renderOrder = 5; dome.position.set(0, 0, 0); scene.add(dome)
  const es = new THREE.Scene(), ed = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), skyMat(true)); ed.frustumCulled = false; es.add(ed); const pm = new THREE.PMREMGenerator(renderer); W.env = pm.fromScene(es, 0, .1, 10).texture; scene.environment = W.env; scene.environmentIntensity = 1.35
  const dl = W.sun = new THREE.DirectionalLight(new THREE.Color(1, .70, .43), 7.2); dl.castShadow = true; dl.shadow.mapSize.set(2048, 2048); dl.shadow.bias = -.0004; dl.shadow.normalBias = .035; dl.shadow.radius = 2; const sc = dl.shadow.camera; sc.near = 1; sc.far = 420; scene.add(dl, dl.target); W.shadowR = 62
  // static geometry
  const M = W.mats = makeMaterials(A.tex, renderer.capabilities.getMaxAnisotropy()); const adopted = new Map(); const world = A.world.scene
  const setup = o => { if (!o.isMesh) return; const n = o.material.name; const hasC = !!o.geometry.attributes.color; if (M[n]) { o.material = M[n] } else { let m = adopted.get(o.material.uuid + hasC); if (!m) { m = o.material.clone(); if (/window/i.test(n)) m.emissiveIntensity = Math.max(2.2, m.emissiveIntensity); adopt(m, hasC); adopted.set(o.material.uuid + hasC, m) } o.material = m } }
  const colorFix = o => { const a = o.isMesh && o.geometry.attributes.color; if (a && a.itemSize === 3) { const b = new Float32Array(a.count * 4); for (let i = 0; i < a.count; i++) { b[i * 4] = a.getX(i); b[i * 4 + 1] = a.getY(i); b[i * 4 + 2] = a.getZ(i); b[i * 4 + 3] = 1 } o.geometry.setAttribute('color', new THREE.BufferAttribute(b, 4)) } }
  world.traverse(o => { if (!o.isMesh) return; colorFix(o); setup(o); const far = (o.name + (o.parent?.name || '')).includes('F_'); o.receiveShadow = !far && o.material !== M.Lamp; o.castShadow = !far && o.material !== M.Road && o.material !== M.Curb && o.material !== M.Lamp && o.material !== M.TunnelWall; o.matrixAutoUpdate = false; o.updateMatrix() }); scene.add(world)
  const wg = new THREE.PlaneGeometry(14000, 14000, 1, 1).rotateX(-Math.PI / 2); W.water = new THREE.Mesh(wg, makeWater(A.tex, skyU)); W.water.position.y = 0; scene.add(W.water)
  // foliage cells
  if (A.foliage) {
    const F = makeFoliage(A.tex.foliage_c, A.tex.foliage_n, A.foliage), D = A.scatter, n = D.length / 7, cells = new Map(), kn = A.track.kinds; const base = new THREE.PlaneGeometry(1, 1); base.translate(0, .5, 0); A.tex.foliage_c.colorSpace = THREE.SRGBColorSpace; A.tex.foliage_c.wrapS = A.tex.foliage_c.wrapT = THREE.ClampToEdgeWrapping; A.tex.foliage_c.anisotropy = 4; F.material.alphaToCoverage = true
    for (let i = 0; i < n; i++) { const k = kn[D[i * 7]], m = A.foliage.kinds[k]; if (!m) continue; const g = k === 'grass', C = g ? 90 : 230; const key = (g ? 'g' : 't') + Math.floor(D[i * 7 + 1] / C) + ',' + Math.floor(D[i * 7 + 3] / C); if (!cells.has(key)) cells.set(key, []); cells.get(key).push([i, m, g]) }
    const [cw, ch] = A.foliage.cell; W.foliage = []; W.grass = []
    for (const [key, L] of cells) {
      const g = new THREE.InstancedBufferGeometry(); g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.normal = base.attributes.normal; g.attributes.uv = base.attributes.uv; const p = new Float32Array(L.length * 3), u = new Float32Array(L.length * 4), dm = new Float32Array(L.length * 4), s = new Float32Array(L.length), t = new Float32Array(L.length); const bb = new THREE.Box3(), v = new THREE.Vector3()
      L.forEach(([i, m, gr], j) => { const o = i * 7, r1 = D[o + 4], r2 = D[o + 5], sc = .72 + r1 * .6, view = Math.floor(r2 * 997) % m.views, cellW = m.cell ? m.cell[0] : cw, cellH = m.cell ? m.cell[1] : ch, u0 = m.u0 !== undefined ? m.u0 : 0, v0 = m.v0 !== undefined ? m.v0 : m.row * cellH; p.set([D[o + 1], D[o + 2], D[o + 3]], j * 3); u.set([u0 + view * cellW, v0, cellW, cellH], j * 4); dm.set([m.w * sc, m.h * sc, gr ? 1 : 0, r2 > .5 ? 1 : -1], j * 4); s[j] = D[o + 6]; t[j] = (r1 * 7.3 + r2 * 3.1) % 1; bb.expandByPoint(v.set(D[o + 1], D[o + 2], D[o + 3])) })
      const ia = (a, k) => new THREE.InstancedBufferAttribute(a, k); g.setAttribute('iPos', ia(p, 3)); g.setAttribute('iUv', ia(u, 4)); g.setAttribute('iDim', ia(dm, 4)); g.setAttribute('iSun', ia(s, 1)); g.setAttribute('iTint', ia(t, 1)); g.instanceCount = L.length; bb.expandByScalar(9); bb.max.y += 12; g.boundingSphere = bb.getBoundingSphere(new THREE.Sphere()); g.boundingBox = bb
      const m = new THREE.Mesh(g, F.material); m.customDepthMaterial = F.depth; m.castShadow = key[0] === 't'; m.receiveShadow = true; m.matrixAutoUpdate = false; scene.add(m); (key[0] === 'g' ? W.grass : W.foliage).push(m)
    }
  }
  // instanced props, split along the track for culling
  if (A.props && A.propsJson) {
    const T = new THREE.Object3D(), protos = {}; A.props.scene.updateMatrixWorld(true); A.props.scene.traverse(o => { if (A.propsJson[o.name] && !protos[o.name]) protos[o.name] = o })
    for (const [k, list] of Object.entries(A.propsJson)) { const P = protos[k]; if (!P) { console.warn('prop missing', k); continue } const cells = new Map(); for (const i of list) { const c = Math.floor(i[0] / 320) + ',' + Math.floor(i[2] / 320); (cells.get(c) || cells.set(c, []).get(c)).push(i) }
      const inv = P.matrixWorld.clone().setPosition(0, 0, 0); const pi = new THREE.Matrix4().copy(P.matrixWorld); const o0 = new THREE.Vector3().setFromMatrixPosition(P.matrixWorld)
      P.traverse(c => { if (!c.isMesh) return; colorFix(c); setup(c); const local = c.matrixWorld.clone(); if (!P.isMesh) local.premultiply(new THREE.Matrix4().copy(P.matrixWorld).invert())
        for (const L of cells.values()) { const im = new THREE.InstancedMesh(c.geometry, c.material, L.length); L.forEach((q, i) => { T.position.set(q[0], q[1], q[2]); T.rotation.set(0, q[3], 0); T.scale.setScalar(q[4] ?? 1); T.updateMatrix(); im.setMatrixAt(i, new THREE.Matrix4().multiplyMatrices(T.matrix, local)) }); im.computeBoundingSphere(); im.castShadow = im.receiveShadow = true; scene.add(im) } }) }
  }
  // weather presets: sky, image based light, sun, haze, wetness. Environment maps are filtered once and kept.
  const envs = { clear: W.env }, P = { clear: { sun: [1, .70, .43], i: 7.2, env: 1.35, fog: [.46, .54, .66], fd: .00026, haze: [2.1, 1.25, .62], hor: [1.2, .95, .78], k: 1, wet: .55, rain: 0, head: 0, sh: 1 },
    cloud: { sun: [.86, .92, 1], i: 1.1, env: 1.25, fog: [.43, .47, .52], fd: .00055, haze: [.62, .64, .68], hor: [.80, .85, .92], k: .04, wet: .25, rain: 0, head: .5, sh: .55 },
    rain: { sun: [.80, .88, 1], i: .55, env: 1.05, fog: [.33, .37, .42], fd: .00135, haze: [.42, .45, .50], hor: [.62, .68, .76], k: 0, wet: 1, rain: 1, head: 1, sh: .4 } }
  W.weather = 'clear'; W.setWeather = w => { const p = P[w] || P.clear; if (W.weather === w) return; W.weather = w; skyU.value = w === 'clear' || !A.tex.sky_storm ? st : A.tex.sky_storm; uHor.value.set(...p.hor); U.uSunK.value = p.k; const e = w === 'clear' ? 'clear' : 'storm'; if (!envs[e]) envs[e] = pm.fromScene(es, 0, .1, 10).texture
    scene.environment = envs[e]; scene.environmentIntensity = p.env; dl.color.setRGB(...p.sun); dl.intensity = p.i; dl.shadow.intensity = p.sh; scene.fog.color.setRGB(...p.fog); scene.fog.density = p.fd; U.uHaze.value.set(...p.haze); U.uWet.value = p.wet; U.uRain.value = p.rain; W.head = p.head }
  const tmp = new THREE.Vector3(); W.follow = (x, y, z, fx, fz) => {                           // texel-snapped shadow window ahead of the car
    const R = W.shadowR, c = dl.shadow.camera; if (c.right !== R) { c.left = -R; c.right = R; c.top = R * .62; c.bottom = -R * .62; c.updateProjectionMatrix() }
    tmp.set(x + fx * R * .62, y, z + fz * R * .62); const tx = 2 * R / dl.shadow.mapSize.x; const r = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), sun).normalize(), u = new THREE.Vector3().crossVectors(sun, r); const a = Math.round(tmp.dot(r) / tx) * tx, b = Math.round(tmp.dot(u) / tx) * tx, d = tmp.dot(sun); tmp.set(0, 0, 0).addScaledVector(r, a).addScaledVector(u, b).addScaledVector(sun, d); dl.target.position.copy(tmp); dl.position.copy(tmp).addScaledVector(sun, 260); dl.target.updateMatrixWorld(); dl.updateMatrixWorld()
  }
  return W
}
