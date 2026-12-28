import * as THREE from 'three'
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), wrap = a => a - Math.round(a / 6.283185307) * 6.283185307
export const GEARS = [0, 17, 29, 42, 56, 72, 90, 200]
// Drift stages: seconds held (weighted by angle) to reach stage 1..3, and the free boost each pays on exit.
export const DRIFT = { need: [.3, .85, 1.6], boost: [0, .6, 1.1, 1.8], mult: [1, 1.5, 2.2, 3] }
export class Vehicle {
  constructor(track, visual) { this.t = track; this.vis = visual; this.wet = 0; this.p = { i: 0, s: 0, d: 0, yaw: 0 }; this.reset(0, 0) }
  reset(s, d) {
    const q = this.t.pos(s, d, {}); this.x = q.x; this.z = q.z; this.y = q.y; this.yaw = q.yaw; this.vx = this.vz = 0; this.p.i = Math.floor(((s % this.t.L) + this.t.L) % this.t.L / this.t.ds); this.t.project(this.x, this.z, this.p.i, this.p)   // searched near s: the lap may cross over itself
    this.steer = 0; this.slip = 0; this.yr = 0; this.nitro = .35; this.nitroOn = false; this.drift = 0; this.driftScore = 0; this.gear = 1; this.rpm = .1; this.roll = this.pitch = this.dive = this.lean = 0; this.wheel = 0; this.acc = 0; this.speed = 0; this.shiftT = 0; this.hit = 0; this.brake = 0; this.prog = this.p.s > this.t.L / 2 ? this.p.s - this.t.L : this.p.s; this.lastS = this.p.s; this.scrape = 0; this.spd = 0; this.level = 0; this.charge = 0; this.boost = 0; this.boostMax = 1; this.over = false; this.draft = 0; this.om = 0; this.flickT = 0; this.out = 0; this.events = []
  }
  spec(up = {}) { const e = up.engine || 0, h = up.handling || 0, n = up.nitro || 0; this.vmax = 88 + e * 2.2; this.power = 15 + e * .9; this.grip = 27 + h * 1.3; this.nk = 1 + n * .12 }
  /** Player dynamics: arcade bicycle with explicit slip, drift and wall response. */
  step(dt, inp, assist) {
    const t = this.t; let c = Math.cos(this.yaw), s = Math.sin(this.yaw), f = this.vx * c + this.vz * s, l = -this.vx * s + this.vz * c; const v = Math.hypot(f, l)
    this.steer += (inp.steer - this.steer) * Math.min(1, dt * (this.drift || inp.drift ? 13 : Math.abs(inp.steer) > Math.abs(this.steer) ? 7 : 11))
    // drift: the button plus a direction (or a bend ahead) throws the car sideways at once; full opposite lock flicks it over to the other side
    const road = -t.lerp(t.k, this.p.s + f * .25), dir = Math.abs(inp.steer) > .12 ? Math.sign(inp.steer) : Math.abs(road) > 1 / 260 ? Math.sign(road) * assist : 0, hold = inp.drift || inp.brake > .3 && Math.abs(this.steer) > .8
    if (hold && !this.drift && f > 13 && Math.abs(dir) > .1) { this.drift = Math.sign(dir); this.driftT = 0; this.charge = 0; this.level = 0; this.om = this.yr; this.flickT = 0; this.out = 0; this.events.push(['slide', { flick: false }]) }
    if (this.drift) {
      this.driftT += dt; this.flickT = Math.max(0, this.flickT - dt); this.out = hold ? 0 : this.out + dt
      if (hold && this.steer * this.drift < -.62 && !this.flickT) { this.drift = -this.drift; this.flickT = .45; this.events.push(['slide', { flick: true }]) }
      if (v < 9 || this.out && (Math.abs(this.slip) < .16 || this.out > .5) && this.driftT > .15) this.endDrift(v >= 9)
    }
    // nitro
    if (inp.nitro && this.nitro > (this.nitroOn ? 0 : .06) && f > 5) { if (!this.nitroOn) { this.over = this.nitro > .985; this.events.push(['boost', { kind: this.over ? 'over' : 'nitro', level: 0 }]) } this.nitroOn = true; this.nitro = Math.max(0, this.nitro - dt * .20 / this.nk) } else this.nitroOn = false
    if (this.nitro <= 0) this.nitroOn = false; if (!this.nitroOn) this.over = false; this.boost = Math.max(0, this.boost - dt)
    if (this.drift) {
      const q = Math.min(1, Math.abs(this.slip) * 2.4 + this.flickT); this.charge += dt * q * (.7 + .3 * Math.min(1, v / 55)); while (this.level < 3 && this.charge >= DRIFT.need[this.level]) { this.level++; this.events.push(['driftlevel', { level: this.level }]) }
      const m = DRIFT.mult[this.level]; if (!this.nitroOn) this.nitro = Math.min(1, this.nitro + dt * .12 * q * m * this.nk); this.driftScore += dt * v * Math.abs(this.slip) * 12 * m
    } else if (!this.nitroOn) this.nitro = Math.min(1, this.nitro + dt * (.010 + .075 * this.draft) * this.nk)
    // longitudinal
    const nb = this.nitroOn ? (this.over ? 1.28 : 1.2) : 1, bb = this.boost > 0 ? 1.12 : 1; const vm = this.vmax * Math.max(nb, bb) * (1 + this.draft * .03), thr = this.boost > 0 ? Math.max(.9, inp.throttle) : inp.throttle; let a = thr * (this.power * (this.nitroOn ? (this.over ? 2.3 : 1.8) : 1) + (this.boost > 0 ? 13 : 0)) * (1 - Math.pow(clamp(f / vm, 0, 1.4), 2.2)) * (this.shiftT > 0 ? .35 : 1)
    if (f > vm) a -= (f - vm) * .5
    const br = this.drift ? inp.brake * .55 : inp.brake; if (br > .02) a -= f > .5 ? br * 34 * (1 - .14 * this.wet) : br * (f > -9 ? 9 : 0)
    a -= f * .045 * (1 - inp.throttle) + Math.sign(f) * Math.min(Math.abs(f), .6) + (this.drift ? .035 * Math.abs(this.slip) + .10 * Math.max(0, this.steer * this.drift - .55) : .5 * Math.abs(this.slip)) * f; a -= 9.8 * (t.lerp(t.y, this.p.s + 4) - t.lerp(t.y, this.p.s - 4)) / 8 * Math.cos(wrap(this.yaw - this.p.yaw)) * .6
    // yaw: lateral-acceleration limited; more rotation while drifting
    const g = this.grip * (1 - .10 * this.wet) * (this.nitroOn ? .94 : 1), ymax = Math.min(1.7, g / Math.max(Math.abs(f), 6)) * Math.min(1, Math.abs(f) / 7)
    const free = 1 - Math.min(1, Math.abs(inp.steer) * 1.6); let yt = this.steer * ymax * Math.sign(f || 1), e = wrap(this.p.yaw - this.yaw); if (!this.drift) this.yr += (yt - this.yr) * Math.min(1, dt * 9)
    // steering assist: follow the road when the player lets go, damp towards walls
    if (!this.drift && f > 6 && Math.abs(e) < 1.2) { const kap = -t.lerp(t.k, this.p.s + f * .12); this.yr += (kap * f * .92 + e * 3 - this.yr) * assist * free * Math.min(1, dt * 7) }
    this.acc += (a - this.acc) * Math.min(1, dt * 6)
    if (this.drift) {
      // Sliding: where the car goes (om, rad/s) and how far the body hangs out (slip) are separate, so the angle is big and the line stays easy to place.
      const D = this.drift, u = clamp(this.steer * D, -1, 1), vh = Math.atan2(this.vz, this.vx), lock = Math.min(1.9, g / Math.max(v, 9)), hot = Math.max(0, Math.abs(road) * v / (1.4 * lock) - 1), sp = Math.max(0, v + (a - Math.min(18, hot * 34)) * dt)     // too fast for the bend: the slide itself scrubs speed
     
      let om = D * lock * (.80 + (u > 0 ? .85 : .95) * u); om += (clamp(road * v + wrap(this.p.yaw - vh) * 1.6, -1.5 * lock, 1.5 * lock) - om) * free * Math.min(1, .35 + assist * .75); this.om += (om - this.om) * Math.min(1, dt * 10)
      const want = this.out ? 0 : D * (.56 + .30 * u) * Math.min(1, v / 24) * (1 - .12 * Math.max(0, v / 80 - 1)); this.yr += (this.om + (want - this.slip) * 7.5 - this.yr) * Math.min(1, dt * 17)
      const h = vh + this.om * dt; this.yaw += this.yr * dt; this.vx = Math.cos(h) * sp; this.vz = Math.sin(h) * sp; this.slip = clamp(wrap(this.yaw - h), -1.05, 1.05); this.yaw = h + this.slip
    } else {
      this.yaw += this.yr * dt; f += a * dt;
      c = Math.cos(this.yaw); s = Math.sin(this.yaw); let f2 = this.vx * c + this.vz * s, l2 = -this.vx * s + this.vz * c; const sp0 = Math.hypot(f2, l2); f2 += a * dt
      l2 *= Math.exp(-9 * dt); const keep = Math.hypot(f2, l2), tgt = Math.max(0, sp0 + a * dt); if (f2 > 3 && keep > .1) { const k = 1 + (tgt / keep - 1) * .9; f2 *= k; l2 *= k }
      this.vx = f2 * c - l2 * s; this.vz = f2 * s + l2 * c; this.slip = Math.atan2(-l2, Math.max(Math.abs(f2), 4))
    }
    this.x += this.vx * dt; this.z += this.vz * dt; t.project(this.x, this.z, this.p.i, this.p); e = wrap(this.yaw - this.p.yaw)
    // walls
    const half = 1.02 * Math.abs(Math.cos(e)) + 2.32 * Math.abs(Math.sin(e)), lim = t.wall - half; this.scrape = 0; this.hit = 0
    if (Math.abs(this.p.d) > lim) {
      const sg = Math.sign(this.p.d), nx = Math.sin(this.p.yaw) * sg, nz = -Math.cos(this.p.yaw) * sg, over = Math.abs(this.p.d) - lim; this.x -= nx * over; this.z -= nz * over; this.p.d = sg * lim
      const vn = this.vx * nx + this.vz * nz; if (vn > 0) { this.vx -= nx * vn * 1.25; this.vz -= nz * vn * 1.25; this.hit = vn; const k = 1 - Math.min(.35, vn * .022); this.vx *= k; this.vz *= k; if (vn > 7 && this.drift) this.endDrift(false) }
      const kf = 1 - dt * .55; this.vx *= kf; this.vz *= kf; const back = wrap(this.p.yaw - this.yaw); if (Math.abs(back) < 1.5 && !this.drift) this.yaw += back * Math.min(1, dt * 6); this.scrape = Math.min(1, v / 30)
      // nose in the barrier: turn it along the road and let the car slide on, so holding the wheel over never pins it there
      const nose = wrap(this.yaw - this.p.yaw), out = -Math.sin(nose) * sg, fwd = Math.cos(nose) >= -.2 ? 1 : -1; if (out > .3 && inp.throttle > 0) { const away = Math.sign(nose || 1) * fwd; this.yaw -= away * Math.min(5 * dt, Math.abs(Math.asin(Math.min(1, out))) - .2); this.yr *= 1 - Math.min(1, dt * 20); if (this.spd < 14) { this.vx += Math.cos(this.p.yaw) * fwd * 16 * dt; this.vz += Math.sin(this.p.yaw) * fwd * 16 * dt } }
    }
    this.speed = this.vx * Math.cos(this.yaw) + this.vz * Math.sin(this.yaw); this.brake = inp.brake; this.finish(dt, inp.throttle)
  }
  /** Finish a drift; a clean exit converts the stage into a short free boost. */
  endDrift(clean) { const l = this.level; this.drift = 0; this.level = 0; this.charge = 0; if (clean && l) { this.boost = this.boostMax = DRIFT.boost[l]; this.events.push(['boost', { kind: 'drift', level: l }]) } }
  /** Shared bookkeeping: progress, height, gearbox, body motion. */
  finish(dt, thr) {
    const t = this.t; let ds = this.p.s - this.lastS; if (ds > t.L / 2) ds -= t.L; if (ds < -t.L / 2) ds += t.L; this.prog += ds; this.lastS = this.p.s; this.spd = Math.hypot(this.vx, this.vz)
    this.y = t.height(this.p.s, this.p.d); const v = Math.abs(this.speed); let g = this.gear; if (v > GEARS[g] * 1.0 && g < 7) { this.gear++; this.shiftT = .16 } else if (g > 1 && v < GEARS[g - 1] * .80) this.gear--
    this.shiftT -= dt; const top = this.gear === 7 ? 112 : GEARS[this.gear]; const r = clamp(v / top, .12, 1); this.rpm += ((this.shiftT > 0 ? r * .8 : Math.max(r, thr * .28)) - this.rpm) * Math.min(1, dt * 14)
    const e = this.p.yaw - this.yaw, h1 = t.height(this.p.s + 1.4, this.p.d), h0 = t.height(this.p.s - 1.4, this.p.d); this.pitch = Math.atan2(h1 - h0, 2.8) * Math.cos(e); this.roll = t.lerp(t.bank, this.p.s) * Math.cos(e)
    this.dive += (clamp(this.acc * .0021, -.05, .028) - this.dive) * Math.min(1, dt * 7); this.lean += (clamp(this.yr * v * .0016, -.055, .055) - this.lean) * Math.min(1, dt * 7); this.wheel += this.speed * dt / .352
  }
  /** Rival: runs in track space with an offset line, traffic avoidance and mild rubber-banding. */
  ai(dt, cars, player, diff, go) {
    const t = this.t, p = this.p; if (!go) { this.finish(dt, .2); return }
    const look = t.lerp(t.v, p.s + this.spd * .25), gap = player.prog - this.prog; let vt = look * (1 - .05 * this.wet) * (.79 + .36 * diff + this.skill) + clamp(gap * .045, -7, 9) * (1.1 - diff * .5); vt = Math.min(vt, 90 + diff * 9)
    const H = t.half; let ln = clamp(t.lerp(t.line, p.s + this.spd * .5) * .75 + this.off, 2.3 - H, H - 2.3)
    for (const o of cars) { if (o === this) continue; const ds = o.prog - this.prog; if (ds > 0 && ds < 16 + this.spd * .25 && Math.abs(o.p.d - p.d) < 2.5) { ln = clamp(o.p.d + (p.d > o.p.d || o.p.d < 4.1 - H ? 2.9 : -2.9), 1.1 - H, H - 1.1); if (ds < 6.5 && Math.abs(o.p.d - p.d) < 2) vt = Math.min(vt, o.spd * .97) } }
    this.speed += clamp(vt - this.speed, -26 * dt, Math.max(1.5, (16 + 6 * diff) * (1 - this.speed / 112)) * dt); this.acc += ((vt - this.speed) * 2 - this.acc) * Math.min(1, dt * 3); this.brake = vt < this.speed - 2 ? 1 : 0; this.nitroOn = vt > this.speed + 9 && this.speed > 45
    const lv = clamp((ln - p.d) * 1.1, -1, 1) * Math.min(6, 1 + this.speed * .09); this.lv = (this.lv || 0) + (lv - (this.lv || 0)) * Math.min(1, dt * 3)
    p.s = (p.s + this.speed * dt / Math.max(.6, 1 - p.d * t.lerp(t.k, p.s)) + t.L) % t.L; p.d = clamp(p.d + this.lv * dt, .4 - H, H - .4); const q = t.pos(p.s, p.d, this._q ||= {}); p.yaw = q.yaw; p.i = (p.s / t.ds) | 0
    const kk = -t.lerp(t.k, p.s + 6), sl = this.speed > 18 && Math.abs(kk) > 1 / 190 ? Math.sign(kk) * Math.min(.5, .16 + (Math.abs(kk) - 1 / 190) * 28) : 0; this.slip += (sl - this.slip) * Math.min(1, dt * 4); this.drift = Math.abs(this.slip) > .12 ? Math.sign(this.slip) : 0
    const ny = q.yaw - Math.atan2(this.lv, Math.max(this.speed, 8)) * 1.3 + this.slip; this.yr = clamp(wrap(ny - this.yaw) / dt, -2, 2); this.yaw = ny; this.steer = clamp(this.yr * 1.2, -1, 1); this.x = q.x; this.z = q.z; this.vx = Math.cos(q.yaw) * this.speed; this.vz = Math.sin(q.yaw) * this.speed; this.finish(dt, .8)
  }
  /** Another player's car: dead reckoning from its last report [raceMs, prog, d, v, relYaw, dv, flags, steer, slip]. */
  remote(dt, S, now) {
    const t = this.t, p = this.p; if (!S) { this.finish(dt, 0); return } const age = clamp((now - S[0]) / 1000, 0, 1.2), v = S[3]; const want = S[1] + v * age, wd = clamp(S[2] + S[5] * Math.min(age, .3), .1 - t.half, t.half - .1); let np = this.prog + v * dt; const er = want - np
    np = Math.abs(er) > 30 ? want : np + er * (1 - Math.exp(-dt * 7)); p.d += (wd - p.d) * (1 - Math.exp(-dt * 8)); const old = this.prog; p.s = ((np % t.L) + t.L) % t.L; const q = t.pos(p.s, p.d, this._q ||= {}); p.yaw = q.yaw; p.i = (p.s / t.ds) | 0; this.lastS = p.s
    this.rel = (this.rel || 0) + wrap(S[4] - (this.rel || 0)) * (1 - Math.exp(-dt * 10)); this.yaw = q.yaw + this.rel; this.x = q.x; this.z = q.z; this.acc += ((v - this.speed) * 8 - this.acc) * Math.min(1, dt * 3); this.speed += (v - this.speed) * (1 - Math.exp(-dt * 10)); this.vx = Math.cos(q.yaw) * this.speed; this.vz = Math.sin(q.yaw) * this.speed
    this.steer = S[7]; this.yr = S[7] * .8; this.slip = S[8]; this.nitroOn = !!(S[6] & 1); this.over = !!(S[6] & 2); this.boost = S[6] & 4 ? .1 : 0; this.drift = S[6] & 8 ? Math.sign(S[8]) || 1 : 0; this.brake = S[6] & 16 ? 1 : 0; this.finish(dt, .8); this.prog = old + (np - old)
  }
  report(ms) { const r = (x, k) => Math.round(x * k) / k; return [Math.round(ms), r(this.prog, 100), r(this.p.d, 100), r(this.speed, 100), r(wrap(this.yaw - this.p.yaw), 1000), r(this.vx * Math.sin(this.p.yaw) - this.vz * Math.cos(this.p.yaw), 100), (this.nitroOn ? 1 : 0) | (this.over ? 2 : 0) | (this.boost > 0 ? 4 : 0) | (this.drift ? 8 : 0) | (this.brake > .1 ? 16 : 0), r(this.steer, 100), r(this.slip, 1000)] }
  collide(o) {          // two cars as capsules in track space
    let ds = this.prog - o.prog; ds -= Math.round(ds / this.t.L) * this.t.L; const dd = this.p.d - o.p.d, ox = 4.5 - Math.abs(ds), oy = 1.98 - Math.abs(dd); if (ox <= 0 || oy <= 0) return 0
    const yw = this.p.yaw, c = Math.cos(yw), s = Math.sin(yw); if (oy < ox * .8) { const sg = Math.sign(dd) || 1, push = oy * .55; this.x += s * sg * push; this.z -= c * sg * push; o.p.d = clamp(o.p.d - sg * oy * .5, .4 - this.t.half, this.t.half - .4); o.lv = -sg * 2.5; const r = (this.vx * s - this.vz * c) * sg; if (r < 0) { this.vx -= s * sg * r * 1.2; this.vz += c * sg * r * 1.2 } return Math.min(1, Math.abs(r) / 8 + .05) }
    const rel = this.spd - o.spd; if (ds < 0) { this.x -= c * ox * .6; this.z -= s * ox * .6; if (rel > 0) { this.vx -= c * rel * .6; this.vz -= s * rel * .6; o.speed += rel * .45 } } else { this.x += c * ox * .4; this.z += s * ox * .4; if (rel < 0) { this.vx -= c * rel * .4; this.vz -= s * rel * .4; o.speed += rel * .5 } } return Math.min(1, Math.abs(rel) / 14)
  }
  sync(dt, boost) {
    const v = this.vis, g = v.group; g.position.set(this.x, this.y + .0, this.z); g.rotation.set(0, -this.yaw, 0, 'YXZ'); v.body.rotation.set(-this.lean, 0, this.dive); v.tilt.rotation.set(this.roll, 0, this.pitch); v.body.position.y = Math.sin(this.wheel * .9) * .0025 * Math.min(1, this.spd / 20)
    const st = -clamp(this.steer * .42 - (this.drift ? this.slip * .9 : 0), -.6, .6); for (let i = 0; i < 4; i++) { v.wheels[i].rotation.y = i < 2 ? st : 0; v.spin[i].rotation.z = this.wheel * (i % 2 ? -1 : 1) }
    v.shared.uCarSun.value = this.t.lerp(this.t.sun, this.p.s); v.shared.uCarSky.value = this.t.lerp(this.t.sky, this.p.s); v.shared.uCarLamp.value = this.t.lamp ? this.t.lerp(this.t.lamp, this.p.s) : .5; const b = v.shared.uBrake; b.value += ((this.brake > .1 ? 1 : 0) - b.value) * Math.min(1, dt * 18); v.flame(this.nitroOn ? (this.over ? 1.35 : 1) : this.boost > 0 ? .7 : 0, dt, this.over)
  }
}
/** A car on screen: detailed body and wheels, or one simple mesh when far away (`detail`). */
export function makeVisual(gltf, far, makeCarMaterials, paint) {
  const { M, shared } = makeCarMaterials(); const group = new THREE.Group(), tilt = new THREE.Group(), body = new THREE.Group(); group.add(tilt); tilt.add(body); let B, WF, WR
  const src = gltf.scene.clone(true); src.traverse(o => { const n = o.name.split('.')[0]; if (n === 'Body' && !B) B = o; if (n === 'WheelF' && !WF) WF = o; if (n === 'WheelR' && !WR) WR = o })
  const dress = o => o.traverse(m => { if (m.isMesh) { m.material = M[m.material.name] || M.Parts; m.receiveShadow = m.material !== M.Lens; m.frustumCulled = false } })
  dress(B); body.add(B); const wheels = [], spin = []
  for (const [W, x, z, r] of [[WF, 1.38, .855, .345], [WF, 1.38, -.855, .345], [WR, -1.32, .84, .36], [WR, -1.32, -.84, .36]]) { const h = new THREE.Group(), s = new THREE.Group(), w = W.clone(true); dress(w); if (z > 0) h.rotation.order = 'YXZ'; s.add(w); const f = new THREE.Group(); f.rotation.y = z > 0 ? Math.PI : 0; f.add(s); h.add(f); h.position.set(x, r, z); tilt.add(h); wheels.push(h); spin.push(s) }
  const simple = far.scene.clone(true); dress(simple); simple.traverse(m => { m.frustumCulled = true }); simple.visible = false; tilt.add(simple)
  // nitro flames at the exhausts
  const fm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { k: { value: 0 }, t: { value: 0 }, o: { value: 0 } },
    vertexShader: 'varying vec3 p; varying float e; uniform float k, t; void main() { p = position; vec3 q = position; float w = 1. + .16 * sin( t * 60. + position.x * 9. ) ; q.x *= k * w; q.yz *= .6 + .4 * k; vec4 m = modelViewMatrix * vec4( q, 1. ); vec3 n = normalize( normalMatrix * normal ); e = abs( dot( n, normalize( - m.xyz ) ) ); gl_Position = projectionMatrix * m; }',
    fragmentShader: 'varying vec3 p; varying float e; uniform float k, t, o; void main() { float a = 1. + p.x / 1.5; vec3 c = mix( vec3( .12, .35, 2.6 ), vec3( 2.8, 3.4, 5. ), smoothstep( .55, 1., a ) ); c = mix( c, vec3( 2.6, .8, .2 ), smoothstep( .5, .0, a ) * .6 ); c = mix( c, c.zxy * vec3( 1.1, .5, 1. ), o ); float s = .7 + .3 * sin( p.x * 26. + t * 90. ); gl_FragColor = vec4( c * a * a * e * e * s * k * 2.2, 1. ); }' })
  const fg = new THREE.CylinderGeometry(.004, .052, 1.5, 16, 8, true); fg.rotateZ(Math.PI / 2); fg.translate(-.75, 0, 0); const fl = [-.11, .11].map(z => { const m = new THREE.Mesh(fg, fm); m.position.set(-2.38, .475, z); m.frustumCulled = false; body.add(m); return m })
  let fk = 0; const vis = { near: true, detail(on) { if (on === this.near) return; this.near = on; body.visible = on; for (const w of wheels) w.visible = on; simple.visible = !on }, group, tilt, body, wheels, spin, shared, M, setPaint(p) { M.Paint.color.set(p.color); shared.uPaint.value.copy(M.Paint.color); shared.uPaintR.value.set((p.rough ?? .32) * .7, p.metal ?? .5); M.Paint.metalness = p.metal ?? .5; M.Paint.roughness = p.rough ?? .32 }, flame(on, dt, over) { fm.uniforms.o.value = over ? 1 : 0; fk += (on - fk) * Math.min(1, dt * 12); fm.uniforms.k.value = fk; fm.uniforms.t.value += dt; fl.forEach(m => m.visible = fk > .02) } }
  // soft contact shadow
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 2.9).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, vertexShader: 'varying vec2 u; void main() { u = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }', fragmentShader: 'varying vec2 u; void main() { vec2 q = max( abs( u ) - vec2( .60, .42 ), 0. ) / vec2( .4, .58 ); float a = 1. - smoothstep( 0., 1., length( q ) ); gl_FragColor = vec4( 0., 0., 0., a * a * .82 ); }' })); const gl = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 2.2).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -5, polygonOffsetUnits: -5, uniforms: { b: shared.uBrake }, vertexShader: 'varying vec2 u; void main() { u = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }', fragmentShader: 'varying vec2 u; uniform float b; void main() { float x = .5 + .5 * u.x; float a = pow( max( 0., 1. - abs( u.y ) ), 1.4 ) * x * x * smoothstep( 1., .94, x ); gl_FragColor = vec4( vec3( 1., .04, .02 ) * a * mix( .10, .42, b ), 1. ); }' })); gl.position.set(-4.6, .03, 0); gl.renderOrder = 3; gl.visible = false; tilt.add(gl); vis.glow = gl   // tail lights mirrored in the wet road
  sh.position.y = .022; sh.renderOrder = 1; tilt.add(sh)
  if (paint) vis.setPaint(paint); return vis
}
/** Shadows of all cars in one draw, from the simple mesh pulled in a little so the real body does not shadow itself. Not drawn in the main pass. */
export function carShadows(far, cars) {
  let src; far.scene.updateMatrixWorld(true); far.scene.traverse(o => { if (o.isMesh) src = o })
  const a = src.geometry.attributes.position, n = src.geometry.attributes.normal, P = new Float32Array(a.count * 3), p = new THREE.Vector3(), q = new THREE.Vector3(), g = new THREE.BufferGeometry()
  for (let i = 0; i < a.count; i++) { p.fromBufferAttribute(a, i).applyMatrix4(src.matrixWorld); q.fromBufferAttribute(n, i).normalize(); p.addScaledVector(q, -.03).toArray(P, i * 3) }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(src.geometry.index)
  const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), cars.length); m.frustumCulled = false; m.castShadow = true; m.matrixAutoUpdate = false; m.count = 0
  m.onBeforeShadow = () => { let k = 0; for (const c of cars) if (c.vis.group.visible) m.setMatrixAt(k++, c.vis.tilt.matrixWorld); m.count = k }
  m.onAfterShadow = () => { m.count = 0 }
  return m
}
