// Development stand-in for src/game: the engine contract drawn in flat 2D.
// ?mock=1 selects it, ?fast=1 shortens the lap so a whole race takes seconds, ?dl=ms sets how long a map takes.
// window.mockFail = true (or a map id) makes map downloads fail.
const Q = new URLSearchParams(location.search), FAST = Q.has('fast'), DL = +Q.get('dl') || (FAST ? 150 : 900)
const LAP = FAST ? 900 : 4200 // metres

const WORLDS = { la: [3, '#2c4250', '#c98256', '#ffd08a'], seoul: [2, '#16213f', '#5a6396', '#e6a58e'], tokyo: [4, '#0b0c22', '#2a1a4a', '#8a2f73'], london: [5, '#5c6f7f', '#a2afb5', '#e6d3ac'] }
let outline = []
const shape = k => Array.from({ length: 90 }, (_, i) => {
  const a = i / 90 * Math.PI * 2, r = 0.36 + 0.09 * Math.sin(a * k + 1) + 0.05 * Math.cos(a * (k + 2))
  return [0.5 + Math.cos(a) * r * 1.05, 0.5 + Math.sin(a) * r * 0.9]
})
const at = p => {
  const f = ((p % 1) + 1) % 1 * outline.length, i = Math.floor(f), a = outline[i], b = outline[(i + 1) % outline.length]
  return [a[0] + (b[0] - a[0]) * (f - i), a[1] + (b[1] - a[1]) * (f - i)]
}

export async function createEngine(canvas) {
  const c = canvas.getContext('2d'), subs = {}
  const emit = (e, v) => (subs[e] || []).forEach(f => f(v))
  let paint = { color: '#b3140f' }, cfg = null, paused = false, last = 0, clock = 0, x = 0, dist = 0, ais = [], drift = 0, total = 0, top = 0, spin = 0, cam = 0
  const input = { steer: 0, throttle: 0, brake: 0, nitro: false, drift: false, reset: false }
  const hud = { state: 'idle', countdown: 0, speed: 0, rpm: 0, gear: 1, nitro: 0, nitroActive: false, drifting: false, driftScore: 0, lap: 1, laps: 1, position: 1, racers: 1, time: 0, lapTime: 0, bestLap: null, progress: 0, wrongWay: false, fps: 60, map: [] }

  let map = null, track = null, call = 0
  const got = new Map() // id -> fraction downloaded
  const failing = id => window.mockFail === true || window.mockFail === id
  async function fetchMap(id, cb = () => {}) {
    const run = got.get(id) || {}
    got.set(id, run)
    run.p ||= 0
    while (run.p < 1) { await new Promise(r => setTimeout(r, DL / 20)); if (failing(id)) { got.delete(id); throw new Error('mock: ' + id) } run.p = Math.min(1, run.p + 0.05); cb(run.p) }
  }
  async function loadMap(id, cb) {
    const me = ++call
    if (id === map) return
    if (!WORLDS[id]) throw new Error('no map ' + id)
    await fetchMap(id, cb)
    if (me !== call) return
    map = id; outline = shape(WORLDS[id][0]); track = { name: id, lengthKm: 3.6 + WORLDS[id][0] / 5, map: outline }
  }

  function begin() {
    Object.assign(hud, { state: 'intro', countdown: 0, speed: 0, rpm: 0.12, gear: 1, nitro: 0.4, lap: 1, laps: cfg.laps, position: 1 + cfg.opponents, racers: 1 + cfg.opponents, time: 0, lapTime: 0, bestLap: null, driftScore: 0, wrongWay: false })
    clock = x = dist = drift = total = top = 0; paused = false
    ais = Array.from({ length: cfg.opponents }, (_, i) => ({ name: ['마르코', '소피아', '레온', '엘레나', '다비드'][i], d: 12 + i * 8, v: 56 + cfg.difficulty * 12 + i * 1.6, time: null }))
  }
  function sim(dt) {
    clock += dt
    if (hud.state === 'intro' && clock > 1) { hud.state = 'countdown'; hud.countdown = 3; clock = 0; emit('countdown', 3) }
    else if (hud.state === 'countdown') {
      const n = Math.max(0, 3 - Math.floor(clock))
      if (n !== hud.countdown) { hud.countdown = n; emit('countdown', n) }
      if (!n) hud.state = 'racing'
    }
    if (hud.state !== 'racing' && hud.state !== 'finished') return
    const auto = hud.state === 'racing' && cfg.assist?.autoAccel && !input.brake
    hud.nitroActive = input.nitro && hud.nitro > 0 && hud.state === 'racing'
    hud.nitro = Math.min(1, Math.max(0, hud.nitro + dt * (hud.nitroActive ? -0.3 : hud.drifting ? 0.12 : 0.03)))
    const max = 300 + (cfg.upgrades?.engine || 0) * 8 + (hud.nitroActive ? 60 : 0), gas = auto ? 1 : input.throttle
    hud.speed += (gas ? (max - hud.speed) * 0.45 : -hud.speed * 0.3) * dt - input.brake * 160 * dt
    hud.speed = Math.max(0, hud.speed); top = Math.max(top, hud.speed)
    hud.gear = 1 + Math.min(6, Math.floor(hud.speed / 52)); hud.rpm = 0.3 + (hud.speed % 52) / 52 * 0.68
    x = Math.max(-1.1, Math.min(1.1, x + input.steer * dt * 1.6))
    if (input.reset) x = 0
    hud.drifting = hud.state === 'racing' && input.drift && Math.abs(input.steer) > 0.2 && hud.speed > 80
    if (hud.drifting) { drift += hud.speed * dt * 4; hud.driftScore = Math.round(drift) }
    else if (drift) { total += drift; emit('drift', { score: Math.round(drift) }); drift = 0; hud.driftScore = 0 }
    const before = Math.floor(dist / LAP)
    dist += hud.speed / 3.6 * dt
    for (const a of ais) { a.d += Math.min(a.v, clock * 14 + 5) * dt; if (a.time == null && a.d >= LAP * cfg.laps) a.time = hud.time }
    if (hud.state === 'finished') return
    hud.time += dt * 1000; hud.lapTime += dt * 1000
    hud.position = 1 + ais.filter(a => a.d > dist).length
    hud.progress = Math.min(1, dist / (LAP * cfg.laps))
    if (Math.floor(dist / LAP) > before) {
      const ms = Math.round(hud.lapTime), best = hud.bestLap == null || ms < hud.bestLap
      if (best) hud.bestLap = ms
      emit('lap', { lap: hud.lap, ms, best })
      hud.lapTime = 0
      if (hud.lap === cfg.laps) {
        hud.state = 'finished'; hud.drifting = false; total += drift; drift = 0
        const results = [{ name: 'player', timeMs: Math.round(hud.time), player: true }, ...ais.map(a => ({ name: a.name, timeMs: Math.round(a.time ?? hud.time + (LAP * cfg.laps - a.d) / a.v * 1000), player: false }))].sort((a, b) => a.timeMs - b.timeMs)
        cfg.net?.finish(Math.round(hud.time))
        emit('finish', { position: results.findIndex(r => r.player) + 1, racers: results.length, timeMs: Math.round(hud.time), bestLapMs: hud.bestLap, laps: cfg.laps, topSpeed: Math.round(top), driftScore: Math.round(total), results })
      } else hud.lap++
    }
  }
  function car(cx, cy, s, tilt) {
    c.save(); c.translate(cx, cy); c.rotate(tilt); c.scale(s, s)
    c.fillStyle = 'rgba(0,0,0,.5)'; c.beginPath(); c.ellipse(0, 34, 175, 20, 0, 0, 7); c.fill()
    const g = c.createLinearGradient(0, -60, 0, 40); g.addColorStop(0, '#fff'); g.addColorStop(0.18, paint.color); g.addColorStop(1, '#050505')
    c.fillStyle = g; c.beginPath(); c.moveTo(-165, 28); c.quadraticCurveTo(-172, -8, -120, -16); c.quadraticCurveTo(-60, -66, 10, -62); c.quadraticCurveTo(70, -56, 110, -14); c.quadraticCurveTo(165, -4, 168, 28); c.closePath(); c.fill()
    c.fillStyle = '#0a0d10'; c.beginPath(); c.moveTo(-70, -20); c.quadraticCurveTo(-30, -56, 10, -54); c.quadraticCurveTo(50, -50, 78, -18); c.closePath(); c.fill()
    for (const w of [-105, 105]) { c.fillStyle = '#0b0b0b'; c.beginPath(); c.arc(w, 24, 28, 0, 7); c.fill(); c.fillStyle = '#7d8286'; c.beginPath(); c.arc(w, 24, 17, 0, 7); c.fill() }
    c.restore()
  }
  function draw(W, H) {
    const hz = H * (cam % 2 ? 0.4 : 0.48), sky = c.createLinearGradient(0, 0, 0, hz)
    const [, s0, s1, s2] = WORLDS[map]; sky.addColorStop(0, s0); sky.addColorStop(0.6, s1); sky.addColorStop(1, s2)
    c.fillStyle = sky; c.fillRect(0, 0, W, hz)
    c.fillStyle = '#fff1cf'; c.beginPath(); c.arc(W * 0.68, hz - H * 0.05, H * 0.035, 0, 7); c.fill()
    const sea = c.createLinearGradient(0, hz, 0, H); sea.addColorStop(0, '#d98f58'); sea.addColorStop(0.25, '#4d6570'); sea.addColorStop(1, '#1c2a30')
    c.fillStyle = sea; c.fillRect(0, hz, W, H - hz)
    c.fillStyle = '#5b4637'; c.beginPath(); c.moveTo(0, hz + 4); for (let i = 0; i <= 20; i++) c.lineTo(W * 0.022 * i, hz - H * 0.1 * Math.abs(Math.sin(i * 1.3)) * (1 - i / 21)); c.lineTo(W * 0.44, hz + 4); c.fill()
    if (!cfg) { c.fillStyle = '#6a6460'; c.beginPath(); c.moveTo(0, H * 0.66); c.lineTo(W, H * 0.6); c.lineTo(W, H); c.lineTo(0, H); c.fill(); car(W / 2, H * 0.62, H / 640, Math.sin(spin) * 0.02); return }
    const bend = Math.sin(dist / 260) * W * 0.3, N = 60
    for (let i = N; i > 0; i--) {
      const z0 = i / N, z1 = (i - 1) / N, y = z => hz + (H - hz) * (1 - z) ** 2.6, w = z => W * (0.02 + 0.75 * (1 - z) ** 2.6), px = z => W / 2 + bend * z * z - x * w(z) * 0.5
      const band = Math.floor(dist / 9 + z0 * z0 * 40) % 2
      const quad = (l, r, col) => { c.fillStyle = col; c.beginPath(); c.moveTo(px(z0) + l * w(z0), y(z0)); c.lineTo(px(z0) + r * w(z0), y(z0)); c.lineTo(px(z1) + r * w(z1), y(z1) + 1); c.lineTo(px(z1) + l * w(z1), y(z1) + 1); c.fill() }
      quad(-1.5, 1.5, '#8a7355'); quad(-1.06, 1.06, band ? '#e8e2d8' : '#b8321f'); quad(-1, 1, '#4a4a4c'); if (band) quad(-0.02, 0.02, '#eee')
    }
    car(W / 2 + input.steer * 26, H * 0.8, H / 1100, input.steer * 0.07)
  }
  function loop(t) {
    requestAnimationFrame(loop)
    const dt = Math.min(0.05, (t - last) / 1000 || 0); last = t
    spin += dt
    if (cfg && !paused) sim(dt)
    if (cfg) hud.map = [{ p: dist, player: true }, ...ais.map(a => ({ p: a.d, player: false }))].map(({ p, player }) => { const [mx, my] = at(p / LAP); return { x: mx, y: my, player } })
    const W = canvas.width = canvas.clientWidth, H = canvas.height = canvas.clientHeight
    if (map) draw(W, H)
  }
  requestAnimationFrame(loop)

  return {
    input, hud, get map() { return map }, get track() { return track },
    load: (cb, id = 'la') => loadMap(id, cb), loadMap, preload: id => fetchMap(id).catch(() => {}),
    setQuality() {}, setAudio() {}, unlockAudio() {},
    showGarage(o) { cfg = null; hud.state = 'idle'; paint = o.paint }, setPaint(p) { paint = p },
    startRace(o) { cfg = o; paint = o.paint; begin() },
    pause() { paused = true }, resume() { paused = false }, restart() { begin() }, stop() { cfg = null; hud.state = 'idle' },
    cycleCamera() { cam++ },
    standing: () => (cfg.net ? cfg.net.players.map(p => ({ id: p.id, name: p.name, player: p.me, timeMs: p.me ? Math.round(hud.time) : cfg.net.state(p.id)?.f || null, gone: !p.me && !!cfg.net.state(p.id)?.gone })) : [{ name: 'player', player: true, timeMs: Math.round(hud.time) }]), on(e, f) { (subs[e] ||= []).push(f) },
  }
}
