// Merges touch, keyboard and gamepad into engine.input. Everything is polled once per frame by update().
import { h, icon } from './dom.js'
import { settings } from './settings.js'

const KEYS = {
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
  ArrowUp: 'gas', KeyW: 'gas', ArrowDown: 'brake', KeyS: 'brake',
  Space: 'nitro', ShiftLeft: 'drift', ShiftRight: 'drift', KeyR: 'reset',
}
const ACTIONS = { drift: '드리프트', nitro: '부스터', brake: '브레이크', gas: '가속' }

export class Input {
  #keys = new Set()
  #pointers = new Map()    // pointerId -> { zone, x, y, x0 }
  #touch = { left: false, right: false, drag: 0, dragging: false, held: new Set() }
  #steer = 0
  #padButtons = []
  #resetUntil = 0
  active = false

  /** on: { camera(), pause() } */
  constructor(on) {
    this.on = on
    this.el = h('div.touch', { 'aria-hidden': 'true' })
    this.el.addEventListener('contextmenu', e => e.preventDefault())
    addEventListener('keydown', e => this.#key(e, true))
    addEventListener('keyup', e => this.#key(e, false))
    addEventListener('blur', () => this.release())
    // iOS ignores touch-action for some gestures (double-tap zoom, edge selection).
    for (const t of ['touchstart', 'touchmove', 'touchend']) this.el.addEventListener(t, e => e.cancelable && e.preventDefault(), { passive: false })
  }

  // ---- layout
  build() {
    this.release()
    const { scheme, swap, autoAccel } = settings
    this.el.replaceChildren()
    this.el.hidden = scheme === 'keys'
    this.el.classList.toggle('swap', swap)
    this.#scale()
    if (scheme === 'keys') return

    this.steerZone = h('div.zone.steer')
    if (scheme === 'drag') {
      this.knob = h('i.knob')
      this.steerZone.append(h('div.drag', null, icon('left', 26), icon('right', 26), this.knob))
    } else {
      this.arrows = ['left', 'right'].map(d => h('div.pad.arrow', null, icon(d, 46)))
      this.steerZone.append(...this.arrows)
    }
    const list = autoAccel ? ['brake', 'drift', 'nitro'] : ['brake', 'nitro', 'drift', 'gas']
    this.buttons = list.map(a => ({ a, el: h('div.pad.' + a, null, icon(a, a === 'brake' ? 30 : 38), h('span', null, ACTIONS[a])) }))
    this.actZone = h('div.zone.act', { class: autoAccel ? 'auto' : 'manual' }, this.buttons.map(b => b.el))
    this.el.append(this.steerZone, this.actZone)
    for (const zone of [this.steerZone, this.actZone]) {
      zone.addEventListener('pointerdown', e => {
        if (e.pointerType === 'mouse' && e.button) return
        e.preventDefault()
        try { zone.setPointerCapture(e.pointerId) } catch { /* pointer already gone */ }
        this.#pointers.set(e.pointerId, { zone, x: e.clientX, y: e.clientY, x0: e.clientX })
        this.#resolve()
      })
      zone.addEventListener('pointermove', e => {
        const p = this.#pointers.get(e.pointerId)
        if (p) { p.x = e.clientX; p.y = e.clientY; this.#resolve() }
      })
      for (const t of ['pointerup', 'pointercancel', 'lostpointercapture'])
        zone.addEventListener(t, e => { if (this.#pointers.delete(e.pointerId)) this.#resolve() })
    }
    this.measure()
  }

  #scale() {
    this.k = settings.size / 100 * (innerHeight < 640 ? 0.78 : 1)
    this.el.style.setProperty('--k', this.k)
  }

  /** Cache button centres so a moving thumb never forces layout. */
  measure() {
    if (this.el.hidden || !this.steerZone?.isConnected) return
    this.#scale()
    const mid = el => { const r = el.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2, r: r.width / 2 } }
    for (const b of this.buttons) b.at = mid(b.el)
    if (this.arrows) { const [l, r] = this.arrows.map(mid); this.midX = (l.x + r.x) / 2 }
  }

  #resolve() {
    const t = this.#touch
    t.left = t.right = t.dragging = false
    t.drag = 0
    t.held.clear()
    for (const p of this.#pointers.values()) {
      if (p.zone === this.steerZone) {
        if (settings.scheme === 'drag') {
          const span = 95 * this.k, dx = p.x - p.x0
          // The anchor trails a thumb that overshoots, so reversing responds at once.
          if (Math.abs(dx) > span) p.x0 = p.x - Math.sign(dx) * span
          t.dragging = true
          t.drag = Math.max(-1, Math.min(1, (p.x - p.x0) / span))
        } else if (p.x < this.midX) t.left = true
        else t.right = true
      } else {
        // Nearest button wins: thumbs slide between buttons and rarely land dead centre.
        let hit = null, d = 2.5
        for (const b of this.buttons) {
          const q = Math.hypot(p.x - b.at.x, p.y - b.at.y) / b.at.r
          if (q < d) { d = q; hit = b }
        }
        if (hit) t.held.add(hit.a)
      }
    }
    this.arrows?.forEach((a, i) => a.classList.toggle('on', i ? t.right : t.left))
    for (const b of this.buttons || []) b.el.classList.toggle('on', t.held.has(b.a))
    if (this.knob) {
      this.knob.style.transform = `translateX(${(t.drag * 78).toFixed(1)}px)`
      this.knob.classList.toggle('on', t.dragging)
    }
  }

  /** Ring around the booster button mirrors the gauge. */
  showNitro(v, full) {
    const b = this.buttons?.find(b => b.a === 'nitro'); if (!b || (b.v === v && b.full === full)) return
    b.v = v; if (b.full !== full) { b.full = full; b.el.classList.toggle('full', full) }
    b.el.style.setProperty('--n', v)
  }

  release() {
    this.#keys.clear()
    this.#pointers.clear()
    if (this.steerZone) this.#resolve()
    this.#steer = 0
    this.#resetUntil = 0
  }

  #key(e, down) {
    if (!this.active || e.ctrlKey || e.metaKey || e.altKey) { if (!down) this.#keys.delete(KEYS[e.code]); return }
    const a = KEYS[e.code]
    if (a) {
      e.preventDefault()
      down ? this.#keys.add(a) : this.#keys.delete(a)
      if (a === 'reset' && down && !e.repeat) this.reset()
    } else if (down && !e.repeat) {
      if (e.code === 'KeyC') this.on.camera()
      else if (e.code === 'Escape' || e.code === 'KeyP') { e.preventDefault(); e.stopImmediatePropagation(); this.on.pause() }
    }
  }

  /** Hold the reset flag long enough for at least one engine frame to see it. */
  reset() { this.#resetUntil = performance.now() + 120 }

  #pad() {
    let pad = null
    try { for (const p of navigator.getGamepads?.() || []) if (p?.connected) { pad = p; break } } catch { /* blocked by policy */ }
    return pad
  }
  /** Buttons that went down since the last poll. */
  padPressed() {
    const pad = this.#pad(), out = []
    if (!pad) return out
    pad.buttons.forEach((b, i) => { if (b.pressed && !this.#padButtons[i]) out.push(i); this.#padButtons[i] = b.pressed })
    return out
  }

  /** Write the frame's controls into engine.input. */
  update(input, dt) {
    const k = this.#keys, t = this.#touch, pad = this.#pad()
    let target = (k.has('right') || t.right ? 1 : 0) - (k.has('left') || t.left ? 1 : 0)
    let analog = false
    if (t.dragging) { target = t.drag; analog = true }
    let gas = k.has('gas') || t.held.has('gas') ? 1 : 0
    let brake = k.has('brake') || t.held.has('brake') ? 1 : 0
    let nitro = k.has('nitro') || t.held.has('nitro'), drift = k.has('drift') || t.held.has('drift')
    if (pad) {
      const b = i => pad.buttons[i]?.value || 0
      const x = pad.axes[0] || 0, dead = 0.12
      if (Math.abs(x) > dead) { target = Math.sign(x) * ((Math.abs(x) - dead) / (1 - dead)) ** 1.4; analog = true }
      if (b(14)) target = -1
      if (b(15)) target = 1
      gas = Math.max(gas, b(7)); brake = Math.max(brake, b(6))
      nitro ||= b(0) > 0.5; drift ||= b(2) > 0.5 || b(5) > 0.5
    }
    // Digital steering ramps in and returns faster than it builds; analog is only lightly smoothed.
    const s = 0.55 + settings.sensitivity / 100 * 0.9
    const back = target === 0 || Math.sign(target) !== Math.sign(this.#steer)
    const rate = analog ? 14 * s : back ? 8.5 : 4.6 * s
    const step = rate * dt, d = target - this.#steer
    this.#steer = Math.abs(d) <= step ? target : this.#steer + Math.sign(d) * step
    input.steer = this.#steer
    input.brake = brake
    input.throttle = brake ? 0 : settings.autoAccel || nitro ? 1 : gas
    input.nitro = nitro
    input.drift = drift
    input.reset = performance.now() < this.#resetUntil
  }

  neutral(input) {
    if (input) { input.steer = input.throttle = input.brake = 0; input.nitro = input.drift = input.reset = false }
  }
}
