import * as THREE from 'three'
import { Loader } from './loader.js'
import { Track } from './track.js'
import { Vehicle, makeVisual, carShadows, DRIFT } from './vehicle.js'
import { buildWorld } from './world.js'
import { makeCarMaterials, U } from './shading.js'
import { Post } from './post.js'
import { Effects } from './effects.js'
import { Sound } from './audio.js'

const TEX = ['asphalt_c', 'asphalt_n', 'rock_c', 'rock_n', 'ground_c', 'ground_n', 'gravel_c', 'concrete_c', 'concrete_n', 'water_n', 'sky_storm']
const Q = {                      // target render height, MSAA, blur taps, shadow size, shadow radius
  low: { h: 620, s: 2, taps: 0, sm: 1024, sr: 48, grass: 0 }, medium: { h: 820, s: 4, taps: 6, sm: 1536, sr: 56, grass: 1 },
  high: { h: 1080, s: 4, taps: 10, sm: 2048, sr: 66, grass: 1 }, ultra: { h: 1480, s: 4, taps: 14, sm: 3072, sr: 84, grass: 1 },
}
const RIVALS = [['카이토', '#d8dadd', .6, .3], ['엘레나', '#0c2a63', .6, .3], ['마르코', '#e07b00', .35, .35], ['시온', '#101113', .7, .28], ['비앙카', '#0e5a3c', .55, .3]]
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t, wrap = a => a - Math.round(a / 6.283185307) * 6.283185307

/** Floating name above another player's car. The text is only ever drawn to a canvas. */
function nameTag(c, name) {
  const v = c.vis; if (!v.tag) { const cv = document.createElement('canvas'); cv.width = 384; cv.height = 64; const t = new THREE.CanvasTexture(cv); v.tag = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, fog: false })); v.tag.scale.set(3, .5, 1); v.tag.position.y = 1.95; v.tag.renderOrder = 12; v.group.add(v.tag) }
  const cv = v.tag.material.map.image, g = cv.getContext('2d'); g.clearRect(0, 0, 384, 64); g.font = '700 38px "Drivers Text", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineWidth = 8; g.strokeStyle = 'rgba(8,10,12,.75)'; g.strokeText(name, 192, 33, 370); g.fillStyle = '#fff'; g.fillText(name, 192, 33, 370); v.tag.material.map.needsUpdate = true; v.tag.visible = true
}
export async function createEngine(canvas) {
  let r; try { r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false }) } catch { throw new Error('webgl') }
  if (!r.capabilities.isWebGL2) throw new Error('webgl'); return new Engine(canvas, r)
}
class Engine {
  constructor(canvas, r) {
    this.canvas = canvas; this.r = r; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.info.autoReset = false
    this.post = new Post(r); this.cam = new THREE.PerspectiveCamera(58, 1, .12, 9000); this.input = { steer: 0, throttle: 0, brake: 0, nitro: false, drift: false, reset: false }
    this.hud = { state: 'idle', countdown: 0, speed: 0, rpm: 0, gear: 1, nitro: 0, nitroActive: false, drifting: false, driftScore: 0, lap: 1, laps: 1, position: 1, racers: 1, time: 0, lapTime: 0, bestLap: null, progress: 0, wrongWay: false, fps: 60, map: [] }
    this.cb = {}; this.sound = new Sound(); this.mode = 'idle'; this.camMode = 0; this.quality = 'auto'; this.q = Q.high; this.dyn = 1; this.acc = 0; this.t = 0; this.cp = new THREE.Vector3(); this.cl = new THREE.Vector3(); this.orbit = { a: .7, p: .16, v: .12, drag: false }; this.loop = this.loop.bind(this)
    this.io = new Loader(); canvas.addEventListener('pointerdown', e => { this.orbit.drag = true; this.orbit.x = e.clientX; this.orbit.y = e.clientY }); addEventListener('pointermove', e => { const o = this.orbit; if (!o.drag || this.mode !== 'garage') return; o.a -= (e.clientX - o.x) * .006; o.p = clamp(o.p + (e.clientY - o.y) * .003, .03, .7); o.x = e.clientX; o.y = e.clientY; o.v = 0 }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => { this.orbit.drag = false })
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.emit('contextlost') })
  }
  on(e, f) { (this.cb[e] ||= []).push(f) }
  emit(e, d) { (this.cb[e] || []).forEach(f => f(d)) }
  /** First start: car, shared textures and one map. */
  async load(prog = () => {}, map = 'la') {
    const first = !this.W, pMap = this.preload(map), part = {}, show = (k, v) => { part[k] = v; prog(Math.min(1, (part.s || 0) * .4 + (part.m || 0) * .6)) }
    if (first) {
      const S = await this.io.pack('', f => show('s', f * .9))
      const [car, lod, far, tex] = await Promise.all([this.io.glb(S, 'car.glb'), this.io.glb(S, 'car_lod.glb'), this.io.glb(S, 'car_far.glb'), this.io.textures(S, TEX)]); S.clear()
      this.W = buildWorld(tex, this.r); this.scene = this.W.scene; this.fx = new Effects(this.scene, this.W.sunDir); this.gltf = [car, lod, far]; show('s', 1)
    }
    await pMap; await this.loadMap(map, f => show('m', f))
    if (!this.running) { this.running = true; this.last = performance.now(); if (!this.manual) requestAnimationFrame(this.loop); addEventListener('resize', () => this.resize()) }
  }
  /** Download a map in the background. Never throws; loadMap reports the error. */
  async preload(id) { try { await this.io.pack('maps/' + id + '/') } catch { } }
  /** Swap the world for another map. The latest call wins; earlier ones resolve without effect. */
  async loadMap(id, prog = () => {}) {
    const run = this.mapRun = (this.mapRun || 0) + 1; if (this.map === id) return prog(1)
    const dir = 'maps/' + id + '/', files = await this.io.pack(dir, f => run === this.mapRun && prog(f * .8)); if (run !== this.mapRun) return
    const [world, props, track, foliage, propsJson, tex] = await Promise.all([this.io.glb(files, 'world.glb'), this.io.glb(files, 'props.glb'), this.io.json(files, 'track.json'), this.io.json(files, 'foliage.json'), this.io.json(files, 'props.json'), this.io.textures(files, ['sky', 'foliage_c', 'foliage_n'])]); if (run !== this.mapRun) return
    prog(.88); await new Promise(f => setTimeout(f, 0)); if (run !== this.mapRun) return
    this.io.drop(dir); this.map = null; this.mode = 'busy'
    const T = this.track = new Track(track); T.lengthKm = +(T.L / 1000).toFixed(2); const sc = files.get('scatter.bin')
    this.W.setMap({ world, props, propsJson, track, tex, foliage: foliage && sc && tex.foliage_c && tex.foliage_n ? foliage : null, scatter: new Float32Array(sc || 0) })
    if (!this.cars) { const [car, lod, far] = this.gltf; this.cars = []; for (let i = 0; i < 6; i++) { const v = new Vehicle(T, makeVisual(i ? lod : car, far, makeCarMaterials)); v.spec(); this.scene.add(v.vis.group); if (i) { const R = RIVALS[i - 1]; v.name = R[0]; v.vis.setPaint({ color: R[1], metal: R[2], rough: R[3] }) } this.cars.push(v) } this.me = this.cars[0]; this.scene.add(carShadows(far, this.cars)); this.gltf = null }
    for (const c of this.cars) c.t = T
    this._ci = null; this.garageS = undefined; this.applyQ(); prog(.93); this.showGarage(); this.ex = undefined
    try { await this.r.compileAsync(this.scene, this.cam) } catch { }
    if (!await this.warm(f => prog(.93 + f * .07), () => run === this.mapRun)) return
    this.map = id; this.frame(0); this.last = performance.now(); prog(1)
  }
  /** Draw everything once, in every weather, behind the loading screen: shaders, geometry and textures are then on the GPU and nothing stalls mid-race. */
  async warm(prog, current) {
    const all = [], S = this.scene, step = 200; S.traverse(o => all.push([o, o.visible, o.frustumCulled, o.layers.mask])); this.W.cull(this.cam)
    const n = Math.ceil(all.length / step), jobs = [...Array(n).keys()].map(i => ['rain', i]).concat([['cloud', 0], ['clear', 0]]) // the other two only change the sky light
    for (const [k, [w, i]] of jobs.entries()) {
      await new Promise(f => setTimeout(f, 0)); if (!current()) { this.weather('clear'); return false }
      this.weather(w); all.forEach((a, j) => { const o = a[0]; a[1] = o.visible; o.visible = true; o.frustumCulled = false; if (!o.isLight && (j < i * step || j >= (i + 1) * step)) o.layers.mask = 0 })
      this.post.render(S, this.cam)
      for (const [o, v, f, l] of all) { o.visible = v; o.frustumCulled = f; o.layers.mask = l } prog((k + 1) / jobs.length)
    }
    this.weather('clear'); return true
  }
  setQuality(q) { this.quality = q; this.q = Q[q] || Q.high; this.dyn = 1; if (this.cars) this.applyQ() }
  applyQ() { const q = this.q, s = this.W.sun.shadow; if (s.mapSize.x !== q.sm) { s.mapSize.set(q.sm, q.sm); s.map?.dispose(); s.map = null } this.W.shadowR = q.sr; this.post.setTaps(q.taps); this.W.grass.forEach(m => { m.userData.off = !q.grass }); this.resize() }
  resize() { const w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight, dpr = Math.min(window.devicePixelRatio || 1, 2.5), full = h * dpr, out = Math.min(full, 1600) / h; this.r.setPixelRatio(out); this.r.setSize(w, h, false); const k = Math.min(1, this.q.h / full) * this.dyn; this.post.size(w * dpr * k, full * k, this.q.s); this.cam.aspect = w / h; this.cam.updateProjectionMatrix() }
  setAudio(v) { this.sound.set(v) } unlockAudio() { this.sound.unlock() }
  setPaint(p) { this.me?.vis.setPaint(p) }
  place() { const g = this.garageS ?? (this.garageS = this.track.garage ?? this.pickGarage()); this.me.reset(g, 0); this.me.yaw += .0; this.cars.forEach((c, i) => c.vis.group.visible = i === 0) }
  pickGarage() { return this.track.L - 60 }
  showGarage({ paint } = {}) { this.mode = 'garage'; this.net = null; if (this.cars) this.weather('clear'); this.cars?.forEach(c => { c.id = null; c.gone = false; c.vis.tag && (c.vis.tag.visible = false) }); this.hud.state = 'idle'; if (!this.cars) return; if (paint) this.setPaint(paint); this.place(); this.fx.clear(); this.orbit.v = .12; this.camera(0, true) }
  stop() { this.showGarage() }
  /** 'clear' | 'cloud' | 'rain' */
  weather(w) { this.W.setWeather(w); this.wet = w === 'rain' ? 1 : 0; for (const c of this.cars) { c.wet = this.wet; c.vis.glow.visible = w === 'rain' } }
  /** Finishing order; unfinished cars follow by distance with timeMs null (online) or an estimate (AI). */
  standing() {
    const L = this.track.L * this.o.laps, R = this.grid.map((c, slot) => { const s = c.net?.(); if (c !== this.me && s) { if (s.f) c.done = s.f / 1000; if (s.gone) c.gone = true } return { id: c.id, slot, name: c === this.me ? 'player' : c.name, player: c === this.me, gone: !!c.gone && !c.done, prog: c.prog, timeMs: c.done ? Math.round(c.done * 1000) : this.net ? null : Math.round((this.time + (L - c.prog) / 52) * 1000) } })
    return R.sort((a, b) => a.timeMs != null && b.timeMs != null ? a.timeMs - b.timeMs || a.slot - b.slot : a.timeMs != null ? -1 : b.timeMs != null ? 1 : a.gone - b.gone || b.prog - a.prog)
  }
  startRace(o) {
    this.o = { mode: 'race', laps: 2, opponents: 5, difficulty: .5, assist: {}, ...o }; const n = this.o.mode === 'timeattack' ? 0 : clamp(this.o.opponents | 0, 0, 5), T = this.track; if (o.paint) this.setPaint(o.paint); this.me.spec(this.o.upgrades); this.fx.clear()
    const N = this.net = this.o.net || null; this.weather(this.o.weather || 'clear'); this.cars.forEach((c, i) => { c.id = c.net = null; c.gone = false; if (i && !N) { const R = RIVALS[i - 1]; c.name = R[0]; c.vis.setPaint({ color: R[1], metal: R[2], rough: R[3] }) } if (c.vis.tag) c.vis.tag.visible = false })
    if (N) { this.o.opponents = N.players.length - 1; let k = 1; this.grid = N.players.map(p => { if (p.me) { this.me.id = p.id; return this.me } const c = this.cars[k++]; c.id = p.id; c.name = p.name; c.rel = 0; c.net = () => N.state(p.id); c.vis.setPaint(p.paint); nameTag(c, p.name); return c }); this.me.spec() } else
    this.grid = [...this.cars.slice(1, n + 1), this.me]; this.grid.forEach((c, i) => { c.reset(T.L - 9 - i * 9.5, (i % 2 ? -.35 : .35) * T.half); c.skill = (.5 - i / 6) * .05; c.off = ((i * 1.7) % 3 - 1.5) * .165 * T.half; c.done = 0; c.lv = 0 }); this.cars.forEach(c => c.vis.group.visible = this.grid.includes(c))
    const h = this.hud; Object.assign(h, { state: 'intro', countdown: 0, lap: 1, laps: this.o.laps, position: this.grid.length, racers: this.grid.length, time: 0, lapTime: 0, bestLap: null, progress: 0, driftScore: 0, wrongWay: false }); h.map = this.grid.map(c => ({ x: 0, y: 0, player: c === this.me })); this.mode = 'race'; this.phase = 0; this.time = 0; this.lapStart = 0; this.lapN = 1; this.top = 0; this.dscore = 0; this.paused = false; this.wasN = false; this.camera(0, true)
  }
  restart() { if (!this.net) this.startRace(this.o) } pause() { if (this.net) return; this.paused = true; this.sound.update({ on: false, rpm: 0, throttle: 0, speed: 0, skid: 0, scrape: 0, rain: 0 }) } resume() { this.paused = false; this.last = performance.now() } cycleCamera() { this.camMode = (this.camMode + 1) % 3 }
  sim(dt) {
    const h = this.hud, me = this.me, N = this.net; this.phase += dt; if (N) { const e = N.elapsed(); if (h.state === 'intro') this.phase = Math.max(0, e); else if (h.state === 'countdown') this.phase = Math.max(0, e - 4.2) }
    if (h.state === 'intro' && this.phase > 4.2) { h.state = 'countdown'; this.phase = 0; h.countdown = 0 }
    if (h.state === 'countdown') { const c = 3 - Math.floor(this.phase / .95); if (c !== h.countdown) { h.countdown = Math.max(0, c); if (c > 0) { this.emit('countdown', c); this.sound.beep(false) } } if (this.phase >= 2.85) { h.state = 'racing'; h.countdown = 0; this.emit('countdown', 0); this.sound.beep(true); this.phase = 0 } }
    const go = h.state === 'racing' || h.state === 'finished', I = this.input, ass = this.o.assist || {}
    if (go) { if (h.state === 'racing') this.time = N ? Math.max(this.time, N.elapsed() - 7.05) : this.time + dt; let inp = I; if (h.state === 'finished') { me.speed = me.spd; me.skill = 0; me.off = 0; me.ai(dt, this.grid, me, .3, true); inp = null } else { if (I.reset && !this.rs) { const pr = me.prog; me.reset(me.p.s, 0); me.prog = pr; me.vx = Math.cos(me.yaw) * 12; me.vz = Math.sin(me.yaw) * 12 } this.rs = I.reset; me.step(dt, { steer: clamp(I.steer, -1, 1), throttle: I.throttle, brake: I.brake, nitro: I.nitro, drift: I.drift }, ass.steering ?? .6) } }
    else { me.finish(dt, 0); me.rpm = .15 + (h.state === 'countdown' ? .45 * Math.abs(Math.sin(this.phase * 5)) * I.throttle : 0) }
    for (const c of this.grid) if (c !== me && c.net) { const s = c.net(); if (s?.gone && !c.gone && !c.done) { c.gone = true; c.vis.group.visible = false; this.emit('left', { name: c.name }) } if (s?.f && !c.done) c.done = s.f / 1000; if (!c.gone) c.remote(dt, s?.s, (N.elapsed() - 7.05) * 1000) } else if (c !== me) { c.ai(dt, this.grid, me, this.o.difficulty, go) }
    if (h.state === 'racing') for (const c of this.grid) if (c !== me && !c.gone) { const k = me.collide(c); if (k > .12 && (this.lastHit || 0) < this.t - .25) { this.lastHit = this.t; this.impact(k * .8) } }
    if (h.state === 'racing') { let dr = 0; for (const c of this.grid) if (c !== me && !c.gone) { const ds = c.prog - me.prog; if (ds > 4.5 && ds < 34 && Math.abs(c.p.d - me.p.d) < 1.9 && me.spd > 35) dr = Math.max(dr, 1 - (ds - 4.5) / 30) } me.draft += (dr - me.draft) * Math.min(1, dt * 3) }     // slipstream
    while (me.events.length) { const [n, d] = me.events.shift(); this.emit(n, d); if (n === 'boost') { this.sound.whoosh(d.kind === 'over' ? 1 : .5 + d.level * .12); this.kick = d.kind === 'over' ? 1 : .35 + d.level * .15 } else if (n === 'driftlevel') this.sound.level(d.level); else if (n === 'slide') { this.kick = Math.max(this.kick || 0, d.flick ? .55 : .4); for (let i = 0; i < 16; i++) { const z = i % 2 ? .84 : -.84, cs = Math.cos(me.yaw), sn = Math.sin(me.yaw); this.fx.emit(0, me.x - cs * 1.4 - sn * z, me.y + .25, me.z - sn * 1.4 + cs * z, me.vx * .3 + Math.random() * 3 - 1.5, .6 + Math.random(), me.vz * .3 + Math.random() * 3 - 1.5, .8, .7 + Math.random() * .5, .24) } } }
    if (me.hit > 1.5) this.impact(Math.min(1, me.hit / 14))
    // laps
    const L = this.track.L; if (h.state === 'racing') { const lap = Math.floor(me.prog / L) + 1; if (lap > this.lapN) { const ms = (this.time - this.lapStart) * 1000; this.lapStart = this.time; const best = h.bestLap == null || ms < h.bestLap; if (best) h.bestLap = ms; this.emit('lap', { lap: this.lapN, ms, best }); this.lapN = lap; if (lap > this.o.laps) this.finishRace() } this.top = Math.max(this.top, me.spd * 3.6) }
    for (const c of this.grid) if (c !== me && !c.net && !c.done && c.prog >= L * this.o.laps) c.done = this.time
    if (me.nitroOn !== this.wasN) { this.wasN = me.nitroOn; this.emit('nitro', me.nitroOn) } if (!me.drift && me.driftScore > 60) { this.dscore += me.driftScore; this.emit('drift', { score: Math.round(me.driftScore) }); me.driftScore = 0 } else if (!me.drift) me.driftScore = 0
    if (N && go && (this.sendT = (this.sendT || 0) - dt) <= 0) { this.sendT = .06; N.send(me.report((N.elapsed() - 7.05) * 1000)) }
    this.particles(dt)
  }
  impact(k) { this.shake = Math.max(this.shake || 0, k); this.emit('hit', k); this.sound.hit(k); const m = this.me, sd = Math.sign(m.p.d) || 1, nx = Math.sin(m.p.yaw) * sd, nz = -Math.cos(m.p.yaw) * sd; for (let i = 0; i < 14 * k; i++) this.fx.emit(1, m.x + nx * .95 + Math.cos(m.yaw) * (Math.random() * 3 - 1), m.y + .3 + Math.random() * .4, m.z + nz * .95 + Math.sin(m.yaw) * (Math.random() * 3 - 1), m.vx * .6 - nx * 3 * Math.random() + Math.random() * 3, 1 + Math.random() * 4, m.vz * .6 - nz * 3 * Math.random() + Math.random() * 3, .07 + Math.random() * .07, .25 + Math.random() * .4, 1) }
  particles(dt) {
    for (const c of this.grid) { if (c.gone) continue; const me = c === this.me; const cs = Math.cos(c.yaw), sn = Math.sin(c.yaw), sl = Math.abs(c.slip) * Math.min(1, c.spd / 20), wheelspin = me && this.hud.state === 'racing' && this.phase < 1.6 ? 1 - this.phase / 1.6 : 0, k = Math.min(1, Math.max(0, sl - .07) * 3.2 + wheelspin * .8); c.skidK = k
      if (me || k > .05) for (const z of [-.84, .84]) { const x = c.x - cs * 1.32 - sn * z, w = c.z - sn * 1.32 + cs * z; this.fx.skid(c.p.i * 0 + this.grid.indexOf(c) * 2 + (z > 0 ? 1 : 0), x, this.track.height(c.p.s, c.p.d) + .012, w, -sn, cs, k * .55); if (k > .08 && Math.random() < dt * (me ? 60 : 20) * k) this.fx.emit(0, x, c.y + .22, w, c.vx * .35 + Math.random() - .5, .5 + Math.random() * .7, c.vz * .35 + Math.random() - .5, .7, .8 + Math.random() * .6, (me ? .27 : .2) * k) }
      if (this.wet && c.spd > 14 && this.track.lerp(this.track.sky, c.p.s) > .6 && Math.random() < dt * 34 * Math.min(1, c.spd / 60)) { const z = Math.random() < .5 ? -.84 : .84; this.fx.emit(0, c.x - cs * 2 - sn * z, c.y + .25, c.z - sn * 2 + cs * z, c.vx * .55 + Math.random() - .5, 1.1 + Math.random(), c.vz * .55 + Math.random() - .5, .7, .45 + Math.random() * .4, .20) }     // spray
      if (me && c.scrape && Math.random() < dt * 60 * c.scrape) { const sd = Math.sign(c.p.d), nx = Math.sin(c.p.yaw) * sd, nz = -Math.cos(c.p.yaw) * sd; this.fx.emit(1, c.x + nx + cs * (Math.random() * 3 - 1), c.y + .5, c.z + nz + sn * (Math.random() * 3 - 1), c.vx * .7 - nx * 2, 1 + Math.random() * 3, c.vz * .7 - nz * 2, .08, .4, 1) } }
  }
  finishRace() {
    const h = this.hud, L = this.track.L * this.o.laps; h.state = 'finished'; this.phase = 0; const mine = Math.round(this.time * 1000); this.me.done = mine / 1000; const res = this.standing(); const pos = res.findIndex(x => x.player) + 1; this.net?.finish(mine); h.position = pos; if (this.me.driftScore > 60) this.dscore += this.me.driftScore; this.me.driftScore = 0; this.me.drift = 0; this.me.nitroOn = false; this.me.boost = 0
    this.emit('finish', { position: pos, racers: this.grid.length, timeMs: Math.round(mine), bestLapMs: Math.round(h.bestLap), laps: this.o.laps, topSpeed: Math.round(this.top), driftScore: Math.round(this.dscore), results: res })
  }
  updateHud() {
    const h = this.hud, m = this.me, L = this.track.L; h.speed = m.spd * 3.6; h.rpm = m.rpm; h.gear = m.speed < -1 ? 0 : m.gear; h.nitro = m.nitro; h.nitroActive = m.nitroOn; h.drifting = !!m.drift; h.driftScore = Math.round(m.driftScore); h.driftLevel = m.level; h.driftMult = DRIFT.mult[m.level]; h.driftCharge = m.level >= 3 ? 1 : (m.charge - (m.level ? DRIFT.need[m.level - 1] : 0)) / (DRIFT.need[m.level] - (m.level ? DRIFT.need[m.level - 1] : 0)); h.boost = m.boost > 0 ? m.boost / m.boostMax : 0; h.overdrive = m.over; h.nitroFull = m.nitro > .985; h.draft = m.draft; h.time = this.time * 1000; h.lapTime = (this.time - this.lapStart) * 1000; h.lap = clamp(this.lapN, 1, h.laps); h.progress = clamp(m.prog / (L * h.laps), 0, 1); h.wrongWay = m.spd > 6 && Math.cos(m.yaw - m.p.yaw) < -.4
    if (h.state !== 'finished') { let p = 1; for (const c of this.grid) if (c !== m && !c.gone && c.prog > m.prog) p++; h.position = p } for (let i = 0; i < this.grid.length; i++) { h.map[i].x = this.grid[i].gone ? -9 : this.track.mx(this.grid[i].x); h.map[i].y = this.track.mz(this.grid[i].z) }
  }
  camera(dt, snap) {
    const m = this.me, c = this.cam, T = this.track, P = this.cp, K = this.cl; let fov = 58, roll = 0; const tmp = this._v ||= new THREE.Vector3()
    if (this.mode === 'garage') { const o = this.orbit; o.v = lerp(o.v, o.drag ? 0 : .10, Math.min(1, dt)); if (!o.drag) o.a += o.v * dt; const R = 6.3, asp = c.aspect; P.set(m.x + Math.cos(m.yaw + o.a) * Math.cos(o.p) * R, m.y + .45 + Math.sin(o.p) * R, m.z + Math.sin(m.yaw + o.a) * Math.cos(o.p) * R); K.set(m.x, m.y + .52, m.z); fov = asp < 1 ? 62 : 40 }
    else if (this.hud.state === 'intro') { const k = this.phase / 4.2, S = k < .5 ? 0 : 1, u = S ? (k - .5) * 2 : k * 2, cs = Math.cos(m.yaw), sn = Math.sin(m.yaw), rel = (f, y, s) => tmp.set(m.x + cs * f - sn * s, m.y + y, m.z + sn * f + cs * s); if (!S) { P.copy(rel(lerp(9, 4.5, u), lerp(.5, .8, u), lerp(3.8, 2.6, u))); K.copy(rel(0, .6, 0)); fov = 42 } else { const e = u * u * (3 - 2 * u); P.copy(rel(lerp(-1.5, -6.2, e), lerp(.9, 2.0, e), lerp(-3.6, 0, e))); K.copy(rel(lerp(1, 6, e), lerp(.7, 1.0, e), 0)); fov = lerp(48, 60, e) } }
    else if (this.hud.state === 'finished') { const a = this.phase * .35 + 2.6, R = 6.5; P.set(m.x + Math.cos(m.yaw + a) * R, m.y + 1.3, m.z + Math.sin(m.yaw + a) * R); K.set(m.x, m.y + .6, m.z); fov = 50 }
    else {
      const v = m.spd / 95, md = this.camMode; this.cy = snap || this.cy === undefined ? m.yaw : this.cy; const vyaw = m.spd > 4 && m.speed > 0 ? Math.atan2(m.vz, m.vx) : m.yaw, want = m.yaw + wrap(vyaw - m.yaw) * (m.drift ? .80 : .55) + (m.drift ? m.om * .12 : m.yr * .06); this.dk = lerp(this.dk || 0, m.drift ? Math.min(1, Math.abs(m.slip) * 1.8) : 0, 1 - Math.exp(-dt * 6)); this.cy += wrap(want - this.cy) * (1 - Math.exp(-dt * 9)); const cs = Math.cos(this.cy), sn = Math.sin(this.cy); this.nk = lerp(this.nk || 0, m.nitroOn ? (m.over ? 1.5 : 1) : m.boost > 0 ? .6 : 0, 1 - Math.exp(-dt * 5)); this.kick = Math.max(0, (this.kick || 0) - dt * 2); this.sh = (this.shake || 0); this.shake = Math.max(0, (this.shake || 0) - dt * 2.4)
      const n = (f, q) => (Math.sin(this.t * f + q) + Math.sin(this.t * f * 1.73 + q * 2.1)) * .5, jit = v * v * .010 + this.nk * .014 + this.sh * .12; const pt = m.pitch * Math.cos(wrap(m.yaw - m.p.yaw))
      if (md === 0) { this.ld = lerp(this.ld ?? 5.7, 5.55 + clamp(m.acc * .03, -.6, .5) + this.nk * .75 + this.dk * .9, 1 - Math.exp(-dt * 4)); const D = this.ld; P.set(m.x - cs * D, 0, m.z - sn * D); const bs = m.p.s - D, gy = T.height(((bs % T.L) + T.L) % T.L, m.p.d); this.chy = snap || this.chy === undefined ? gy : lerp(this.chy, gy, 1 - Math.exp(-dt * 12)); P.y = this.chy + 1.72 - v * .22 - this.dk * .16; K.set(m.x + cs * 7, m.y + 1.02 + Math.sin(pt) * 5, m.z + sn * 7); fov = 60 + v * 15 + this.nk * 9 + this.kick * 8 + this.dk * 6 }
      else { const f = md === 1 ? .55 : 2.1, y = md === 1 ? 1.24 : .62; const hy = m.yaw - m.slip * .5, c2 = Math.cos(hy), s2 = Math.sin(hy); P.set(m.x + Math.cos(m.yaw) * f, m.y + y + Math.sin(pt) * f, m.z + Math.sin(m.yaw) * f); K.set(P.x + c2 * 10, P.y + Math.sin(pt) * 10 - (md === 1 ? .55 : 0), P.z + s2 * 10); fov = 66 + v * 13 + this.nk * 8; roll = -m.roll * .8 }
      P.x += n(37, 1) * jit; P.y += n(43, 4) * jit; P.z += n(31, 7) * jit; roll += -(m.drift ? m.om * 1.7 : m.yr) * v * .035 + n(29, 2) * jit * .25
    }
    if (this.mode === 'race') { tmp.copy(P); this.keepInside(P); K.add(P).sub(tmp) }
    c.position.copy(P); c.up.set(0, 1, 0); c.lookAt(K); if (roll) c.rotateZ(roll); if (c.aspect < 1.4) fov *= 1.06; if (Math.abs(c.fov - fov) > .01) { c.fov = snap ? fov : lerp(c.fov, fov, 1 - Math.exp(-(dt || .016) * 8)); c.updateProjectionMatrix() } c.updateMatrixWorld()
  }
  /** No camera may pass the barrier: hold it inside the road edge, above the surface. */
  keepInside(P) {
    const T = this.track, q = T.project(P.x, P.z, this.me.p.i, this._ci ||= {}), lim = T.wall - .45, over = Math.abs(q.d) - lim
    if (over > 0) { const sg = Math.sign(q.d); P.x -= Math.sin(q.yaw) * sg * over; P.z += Math.cos(q.yaw) * sg * over; q.d = sg * lim }
    P.y = Math.max(P.y, T.height(q.s, q.d) + .3)
  }
  frame(dt) {
    if (this.mode === 'busy') return; const m = this.me, T = this.track; this.t += dt; if (this.mode === 'race') { if (!this.paused) { this.acc = Math.min(this.acc + dt, .1); const h = 1 / 120; while (this.acc >= h) { this.sim(h); this.acc -= h } this.updateHud(); this.grid.forEach(c => c.sync(dt)) } } else { m.finish(dt, 0); m.rpm = .13; m.steer = .55; m.sync(dt) }
    if (!this.paused) { this.camera(dt); this.fx.update(dt) }
    U.uTime.value = this.t; U.uCarPos.value.set(m.x, m.y, m.z); U.uHead.value.set(Math.cos(m.yaw), Math.sin(m.yaw), this.mode === 'race' ? this.W.head || 0 : 0); const yw = T.yawAt(m.p.s), sky = T.lerp(T.sky, m.p.s); U.uTunDir.value.set(Math.cos(yw), Math.sin(yw)); const ts = U.uTunS.value, k = clamp((.95 - sky) / .6, 0, 1) * clamp((m.p.s - ts.x + 6) / 8, 0, 1) * clamp((ts.y + 6 - m.p.s) / 8, 0, 1), sm = ((m.p.s % 12) + 12) % 12; U.uTunC.value.set(T.lerp(T.x, m.p.s) - Math.cos(yw) * sm, T.lerp(T.z, m.p.s) - Math.sin(yw) * sm, T.lerp(T.y, m.p.s), k); this.fx.rainStep(this.paused ? 0 : dt, this.cam, this.mode === 'race' ? m.vx : 0, this.mode === 'race' ? m.vz : 0, U.uRain.value * clamp((sky - .35) * 3, 0, 1)); this.fx.mat.uniforms.lit.value = T.lerp(T.sun, m.p.s)
    const f = this.post.final.uniforms, v = this.mode === 'race' && this.hud.state === 'racing' ? m.spd / 95 : 0; f.time.value = this.t % 100; f.blur.value = lerp(f.blur.value, this.paused ? 0 : Math.max(0, v - .25) * .10 + (v ? this.nk * .06 : 0), .2); f.nitro.value = lerp(f.nitro.value, v ? Math.min(1, this.nk || 0) : 0, .12); this.ex = lerp(this.ex ?? 1, lerp(this.W.ex, Math.max(2, this.W.ex), k), 1 - Math.exp(-dt * 1.8)); f.exposure.value = this.ex
    const s = this._s ||= new THREE.Vector3(); s.copy(this.W.sunDir).multiplyScalar(1000).add(this.cam.position).project(this.cam); const vis = s.z < 1 && Math.abs(s.x) < 1.15 && Math.abs(s.y) < 1.15 ? T.lerp(T.sun, m.p.s) * U.uSunK.value : 0; f.sun.value.set(s.x * .5 + .5, s.y * .5 + .5, lerp(f.sun.value.z, vis, .12))
    const fd = this._f ||= new THREE.Vector3(); this.cam.getWorldDirection(fd); fd.y = 0; fd.normalize(); this.W.follow(this.mode === 'garage' ? m.x - fd.x * 10 : m.x, m.y, this.mode === 'garage' ? m.z - fd.z * 10 : m.z, fd.x, fd.z)
    for (const c of this.cars) if (c !== m && c.vis.group.visible) c.vis.detail(this.cam.position.distanceTo(c.vis.group.position) < (c.vis.near ? 24 : 21))
    this.W.cull(this.cam); this.r.info.reset(); this.post.render(this.scene, this.cam); this.sound.update({ on: this.mode === 'race' && !this.paused, rpm: m.rpm, throttle: this.input.throttle, speed: m.spd, skid: m.skidK || 0, nitro: m.nitroOn || m.boost > 0, scrape: m.scrape || 0, tunnel: k > .5, rain: this.wet })
  }
  loop(now) {
    requestAnimationFrame(this.loop); if (document.hidden) { this.last = this.cb0 = now; return }
    // 120 Hz screens: draw every second refresh, an even 60 fps that the tablet can hold without heating up
    const iv = this.iv ||= []; iv.push(now - (this.cb0 || now)); this.cb0 = now; if (iv.length >= 40) { iv.sort((a, b) => a - b); this.div = Math.max(1, Math.floor(1000 / Math.max(2, iv[10]) / 57)); iv.length = 0 }
    this.skip = (this.skip || 0) + 1; if (this.skip < (this.div || 1) && now - this.last < 15) return; this.skip = 0
    const raw = (now - this.last) / 1000; this.last = now; this.frame(Math.min(raw, .1))
    this.fa = lerp(this.fa || 1 / 60, Math.min(raw, .1), .06); this.hud.fps = 1 / this.fa; this.fc = (this.fc || 0) + 1
    if (this.quality === 'auto' && this.fc > 75 && !this.paused && this.mode !== 'busy') this.adapt(now)
  }
  /** Dynamic resolution. A level that was too slow is not tried again for a while, twice as long each time. */
  adapt(now) {
    let d = this.dyn; if (this.fa > 1 / 53) { this.lid = d * .97; this.hold = Math.min(240e3, (this.hold || 10e3) * 2); this.lidT = now + this.hold; d *= this.fa > 1 / 40 ? .84 : .92 } else if (this.fa < 1 / 58 && this.fc > 300) { d *= 1.06; if (d > this.lid && now < this.lidT) return } else return
    d = clamp(d, .5, 1.12); if (Math.abs(d - this.dyn) < .01) return; this.dyn = d; this.fc = 0; this.fa = 1 / 57
    if (d <= .56 && this.q === Q.high) { this.q = Q.medium; this.dyn = .85; this.applyQ() } else this.resize()
  }
}
