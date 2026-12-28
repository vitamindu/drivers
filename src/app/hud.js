// In-race HUD. One rAF reads engine.hud; the DOM is written only when a shown value changes.
import { h, icon, num } from './dom.js'
import { fsButton } from './overlay.js'

const clock = ms => {
  const c = Math.max(0, Math.floor(ms / 10)), m = Math.floor(c / 6000)
  return `${m}:${String(Math.floor(c / 100) % 60).padStart(2, '0')}.${String(c % 100).padStart(2, '0')}`
}
const MAP = 148

export class Hud {
  #last = {}
  #frame = 0
  constructor({ onpause, oncamera, onreset }) {
    const t = {}
    const slot = (name, sel, ...kids) => (t[name] = h(sel, null, ...kids))
    this.t = t
    this.el = h('div.hud', { hidden: true },
      h('div.hud-l', null,
        slot('posBox', 'div.pos', slot('pos', 'b', '1'), slot('racers', 'span', '/6')),
        h('div.lap', null, '랩 ', slot('lap', 'b', '1'), slot('laps', 'span', '/3')),
        this.map = h('canvas.map', { 'aria-label': '미니맵' })),
      h('div.hud-c', null,
        slot('time', 'div.time', '0:00.00'),
        h('div.sub', null, h('span', null, '이번 랩 ', slot('lapTime', 'b', '0:00.00')), h('span', null, '최고 ', slot('best', 'b', '-:--.--')))),
      h('div.hud-r', null,
        h('div.hud-btns', null,
          h('button.hbtn', { 'aria-label': '코스 복귀', onclick: onreset }, icon('reset')),
          h('button.hbtn', { 'aria-label': '시점 변경', onclick: oncamera }, icon('camera')),
          fsButton('hbtn'),
          h('button.hbtn', { 'aria-label': '일시정지', onclick: onpause }, icon('pause'))),
        h('div.gauge', null,
          h('div.arc.base'), h('div.arcs', null, slot('arc', 'div.arc.live'), slot('red', 'div.arc.red')),
          slot('gear', 'div.gear', 'N'),
          h('div.speed', null, slot('speed', 'b', '0'), h('span', null, 'km/h'))),
        h('div.nitro', null, icon('nitro', 18), slot('bar', 'div.bar', slot('nitro', 'i'), h('u'), h('u'))), slot('tag', 'div.ntag', '')),
      slot('count', 'div.count'),
      slot('banner', 'div.banner'),
      slot('drift', 'div.driftpop', h('span', null, '드리프트'), slot('driftN', 'b', '0'), h('div.dstage', null, slot('d1', 'i'), slot('d2', 'i'), slot('d3', 'i'), slot('mult', 'em', '×1'))),
      slot('wrong', 'div.wrong', '역주행 중입니다'))
  }

  /** Reset for a new race. */
  begin(engine, cfg) {
    this.engine = engine
    this.cfg = cfg
    this.#last = {}
    this.el.classList.toggle('solo', !cfg.net && (cfg.mode === 'timeattack' || !cfg.opponents))
    this.el.classList.remove('live')
    for (const k of ['count', 'banner', 'drift', 'wrong']) this.t[k].classList.remove('show')
    clearTimeout(this.driftT); clearTimeout(this.bannerT)
    this.driftHold = false
    this.finalShown = false
    this.#trackMap(engine.track?.map || [])
  }

  #trackMap(outline) {
    const dpr = Math.min(2, devicePixelRatio || 1), s = MAP * dpr
    this.map.width = this.map.height = s
    this.ctx = this.map.getContext('2d')
    const bg = this.mapBg = document.createElement('canvas')
    bg.width = bg.height = s
    const c = bg.getContext('2d'), at = v => (0.08 + v * 0.84) * s
    if (outline.length < 2) return
    c.lineJoin = c.lineCap = 'round'
    c.beginPath()
    outline.forEach(([x, y], i) => c[i ? 'lineTo' : 'moveTo'](at(x), at(y)))
    c.closePath()
    c.strokeStyle = 'rgba(8,10,12,.55)'; c.lineWidth = 8 * dpr; c.stroke()
    c.strokeStyle = 'rgba(255,255,255,.92)'; c.lineWidth = 3 * dpr; c.stroke()
    // start line, square to the track
    const [a, b] = outline, ang = Math.atan2(b[1] - a[1], b[0] - a[0]) + Math.PI / 2
    c.beginPath()
    c.moveTo(at(a[0]) - Math.cos(ang) * 7 * dpr, at(a[1]) - Math.sin(ang) * 7 * dpr)
    c.lineTo(at(a[0]) + Math.cos(ang) * 7 * dpr, at(a[1]) + Math.sin(ang) * 7 * dpr)
    c.strokeStyle = '#ff4f1f'; c.stroke()
    this.dpr = dpr
  }
  #drawMap(dots) {
    const c = this.ctx, s = this.map.width, at = v => (0.08 + v * 0.84) * s
    c.clearRect(0, 0, s, s)
    c.drawImage(this.mapBg, 0, 0)
    for (let pass = 0; pass < 2; pass++) for (const d of dots) {
      if (!!d.player !== !!pass) continue
      c.beginPath()
      c.arc(at(d.x), at(d.y), (pass ? 6 : 4) * this.dpr, 0, 7)
      c.fillStyle = pass ? '#ff4f1f' : '#cfd6da'
      c.fill()
      c.lineWidth = 1.5 * this.dpr; c.strokeStyle = '#0b0e10'; c.stroke()
    }
  }

  #text(k, v) { if (this.#last[k] !== v) { this.#last[k] = v; this.t[k].textContent = v } }
  #flag(k, on, cls = 'show') { const id = k + cls; if (this.#last[id] !== on) { this.#last[id] = on; this.t[k].classList.toggle(cls, on) } }
  #pop(el) { el.classList.remove('show'); void el.offsetWidth; el.classList.add('show') }

  banner(text, ms = 2200) {
    this.t.banner.textContent = text
    this.#pop(this.t.banner)
    clearTimeout(this.bannerT)
    this.bannerT = setTimeout(() => this.t.banner.classList.remove('show'), ms)
  }
  lap({ lap, ms, best }) {
    if (lap >= this.cfg.laps) return
    this.banner(best ? `최고 랩 ${clock(ms)}` : `${lap}랩 ${clock(ms)}`)
  }
  driftEnd(score) {
    if (!(score >= 50)) return this.t.drift.classList.remove('show')
    this.driftHold = true
    this.#text('driftN', '+' + num(score))
    this.#flag('drift', true)
    this.t.drift.classList.add('done')
    clearTimeout(this.driftT)
    this.driftT = setTimeout(() => { this.driftHold = false; this.#flag('drift', false); this.t.drift.classList.remove('done') }, 1100)
  }

  frame() {
    const s = this.engine.hud, f = this.#frame++, live = s.state === 'racing' || s.state === 'countdown' || s.state === 'finished'
    if (this.#last.live !== live) { this.#last.live = live; this.el.classList.toggle('live', live) }
    if (!live) return

    const n = s.state === 'countdown' ? s.countdown : this.#last.count > 0 && s.state === 'racing' ? 0 : this.#last.count
    if (n !== this.#last.count && n != null) {
      this.#last.count = n
      this.t.count.textContent = n > 0 ? n : '출발'
      this.t.count.classList.toggle('go', !n)
      this.#pop(this.t.count)
    }

    this.#text('speed', String(Math.round(s.speed)))
    this.#text('gear', s.gear < 0 ? 'R' : s.gear ? String(s.gear) : 'N')
    const rpm = Math.round(Math.min(1, Math.max(0, s.rpm)) * 120) / 120
    if (rpm !== this.#last.rpm) {
      this.#last.rpm = rpm
      this.t.arc.style.transform = this.t.red.style.transform = `rotate(${(rpm - 1) * 180}deg)`
    }
    this.#flag('red', rpm > 0.9, 'on')
    const nitro = Math.round(Math.min(1, Math.max(0, s.nitro)) * 200) / 200
    if (nitro !== this.#last.nitro) { this.#last.nitro = nitro; this.t.nitro.style.transform = `scaleX(${nitro})` }
    this.#flag('nitro', !!s.nitroActive, 'on')
    this.#flag('bar', !!s.nitroFull && !s.nitroActive, 'full')
    this.#flag('bar', !!s.overdrive, 'over')
    this.#text('tag', s.overdrive ? '오버부스트' : s.nitroActive ? '부스터' : s.boost > 0 ? '드리프트 부스트' : s.nitroFull ? '최대 충전' : s.drifting ? '드리프트 충전 중' : s.draft > .3 ? '슬립스트림 충전 중' : '')
    this.onNitro?.(nitro, !!s.nitroFull)
    if (s.drifting) {
      const lv = s.driftLevel || 0, part = Math.round((lv >= 3 ? 1 : s.driftCharge || 0) * 40) / 40
      for (let i = 0; i < 3; i++) {
        const v = i < lv ? 1 : i === lv ? part : 0
        if (this.#last['ds' + i] !== v) { this.#last['ds' + i] = v; this.t['d' + (i + 1)].style.transform = `scaleX(${v})` }
      }
      this.#text('mult', '×' + (s.driftMult || 1))
      if (this.#last.dl !== lv) { this.#last.dl = lv; this.t.drift.dataset.lv = lv }
    }

    this.#text('pos', String(s.position))
    this.#text('racers', '/' + s.racers)
    this.#text('lap', String(Math.min(s.laps, Math.max(1, s.lap))))
    this.#text('laps', '/' + s.laps)
    if (f % 3 === 0) { // 20 Hz is plenty for clocks and dots
      this.#text('time', clock(s.time))
      this.#text('lapTime', clock(s.lapTime))
      this.#text('best', s.bestLap == null ? '-:--.--' : clock(s.bestLap))
      this.#drawMap(s.map || [])
    }
    if (s.laps > 1 && s.lap === s.laps && s.state === 'racing' && !this.finalShown) { this.finalShown = true; this.banner('마지막 랩', 2600) }
    if (!this.driftHold) {
      // Works whether driftScore counts this drift or the whole race.
      if (s.drifting && !this.drifting) this.driftBase = s.driftScore
      this.drifting = !!s.drifting
      if (s.driftScore < this.driftBase) this.driftBase = 0
      const score = s.driftScore - (this.driftBase || 0), on = this.drifting && score >= 50
      if (on) this.#text('driftN', num(Math.floor(score / 10) * 10))
      this.#flag('drift', on)
    }
    this.#flag('wrong', !!s.wrongWay && s.state === 'racing')
  }
}
