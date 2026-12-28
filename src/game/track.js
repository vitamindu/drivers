// Centre-line queries. Lateral: + = left, heading 0 = +X, + yaw = right turn (towards +Z).
export class Track {
  constructor(d) {
    Object.assign(this, d); this.L = d.n * d.ds; const n = d.n; this.tx = new Float32Array(n); this.tz = new Float32Array(n); this.yaw = new Float32Array(n)
    for (let i = 0; i < n; i++) { const a = (i + n - 1) % n, b = (i + 1) % n, x = d.x[b] - d.x[a], z = d.z[b] - d.z[a], l = Math.hypot(x, z); this.tx[i] = x / l; this.tz[i] = z / l; this.yaw[i] = Math.atan2(z, x) }
    // target speed from curvature, then a backwards braking pass
    const v = this.v = new Float32Array(n); for (let i = 0; i < n; i++) v[i] = Math.min(105, Math.sqrt(30 / Math.max(Math.abs(d.k[i]), 1e-4)))
    for (let p = 0; p < 2; p++) for (let i = n - 1; i >= 0; i--) { const j = (i + 1) % n; v[i] = Math.min(v[i], Math.sqrt(v[j] * v[j] + 2 * 21 * d.ds)) }
    // racing line: smoothed inside bias
    const w = 26, l = this.line = new Float32Array(n); for (let i = 0; i < n; i++) { let s = 0, t = 0; for (let j = -w; j <= w; j++) { const g = Math.exp(-j * j / 220); s += d.k[(i + j + n) % n] * g; t += g } l[i] = Math.max(3.5 - d.half, Math.min(d.half - 3.5, s / t * 60 * d.half)) }
    const x0 = Math.min(...d.x), x1 = Math.max(...d.x), z0 = Math.min(...d.z), z1 = Math.max(...d.z), S = Math.max(x1 - x0, z1 - z0) * 1.08
    this.mx = x => (x - (x0 + x1) / 2) / S + .5; this.mz = z => (z - (z0 + z1) / 2) / S + .5
    this.map = []; for (let i = 0; i < n; i += 8) this.map.push([this.mx(d.x[i]), this.mz(d.z[i])])
  }
  lerp(a, s) { const f = ((s / this.ds) % this.n + this.n) % this.n, i = f | 0, t = f - i, j = (i + 1) % this.n; return a[i] * (1 - t) + a[j] * t }
  yawAt(s) { const f = ((s / this.ds) % this.n + this.n) % this.n, i = f | 0, t = f - i, a = this.yaw[i]; let d = this.yaw[(i + 1) % this.n] - a; d -= Math.round(d / 6.283185307) * 6.283185307; return a + d * t }
  /** world -> {s, d}; `hint` = last index */
  project(x, z, hint, out) {
    const n = this.n; let best = 1e9, bi = hint; const R = hint < 0 ? n : 14
    for (let k = -R; k <= R; k++) { const i = ((hint < 0 ? 0 : hint) + k + n * 2) % n, a = x - this.x[i], b = z - this.z[i], q = a * a + b * b; if (q < best) { best = q; bi = i } }
    const t = (x - this.x[bi]) * this.tx[bi] + (z - this.z[bi]) * this.tz[bi]; out.i = bi; out.s = ((bi * this.ds + t) % this.L + this.L) % this.L
    const px = this.lerp(this.x, out.s), pz = this.lerp(this.z, out.s), yw = this.yawAt(out.s); out.yaw = yw; out.d = (x - px) * Math.sin(yw) - (z - pz) * Math.cos(yw); return out
  }
  height(s, d) { return this.lerp(this.y, s) + this.lerp(this.bank, s) * Math.max(-this.half - 1.5, Math.min(this.half + 1.5, d)) }
  pos(s, d, out) { const y = this.yawAt(s); out.x = this.lerp(this.x, s) + Math.sin(y) * d; out.z = this.lerp(this.z, s) - Math.cos(y) * d; out.y = this.height(s, d); out.yaw = y; return out }
}
