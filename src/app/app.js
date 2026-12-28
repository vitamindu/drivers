import { h, icon } from './dom.js'
import * as store from './store.js'
import { Auth } from './auth.js'
import { Hud } from './hud.js'
import { Input } from './input.js'
import { settings as prefs, loadSettings, audioLevels, isTouch } from './settings.js'
import { applyResult, paintOf } from './profile.js'
import { dialog, dialogOpen } from './overlay.js'
import { title, nickname } from './screens/title.js'
import { hub } from './screens/hub.js'
import { garage } from './screens/garage.js'
import { setup } from './screens/setup.js'
import { records } from './screens/records.js'
import { settings } from './screens/settings.js'
import { pause, results } from './screens/race.js'

const SCREENS = { title, nickname, hub, garage, setup, records, settings, pause, results }

export class App {
  racing = false      // a race exists (running, paused or just finished)
  paused = false
  raceOver = false    // the finish event arrived
  #last = 0

  constructor(engine, canvas, root, saved = {}) {
    store.restore(saved.store)
    loadSettings()
    this.engine = engine
    this.canvas = canvas
    this.root = root
    this.auth = new Auth()
    this.input = new Input({ camera: () => engine.cycleCamera(), pause: () => this.pause() })
    this.hud = new Hud({ onpause: () => this.pause(), oncamera: () => engine.cycleCamera(), onreset: () => this.input.reset() })
    this.view = h('div.view')
    this.rotate = h('div.rotate', { hidden: true }, icon('rotate', 72), h('p', null, '기기를 가로로 돌려 주세요'))
    this.hud.onNitro = (v, full) => this.input.showNitro(v, full)
    root.append(this.hud.el, this.input.el, this.view, this.rotate)
    this.input.el.hidden = true

    this.auth.addEventListener('change', () => this.current?.update?.())
    engine.on('lap', e => this.hud.lap(e))
    engine.on('drift', e => this.hud.driftEnd(e.score))
    engine.on('finish', r => this.#finish(r))
    document.addEventListener('visibilitychange', () => { if (document.hidden) { this.input.release(); this.pause() } })
    addEventListener('keydown', e => {
      if (e.code === 'Escape' && !this.input.active && !dialogOpen() && this.current?.back) { e.preventDefault(); this.current.back() }
    })
    addEventListener('pointerdown', () => engine.unlockAudio(), { capture: true })
    addEventListener('keydown', () => engine.unlockAudio(), { capture: true })
    addEventListener('resize', () => this.#resize())
    // Block pinch and double-tap zoom on iPad.
    for (const t of ['gesturestart', 'dblclick']) document.addEventListener(t, e => e.preventDefault(), { passive: false })

    // A republish reloads open pages: keep the session, and the saves when storage is denied.
    globalThis.claude?.hot?.snapshot?.(() => ({ session: this.auth.kind, store: store.persistent ? {} : store.dump() }))
    this.resumeSession = saved.session

    this.applySettings()
    engine.showGarage({ paint: paintOf(this.auth.guestSave || {}) })
    this.#resize()
    requestAnimationFrame(t => this.#loop(t))
  }

  start() {
    this.show('title')
    if (this.resumeSession === 'guest') { this.auth.loginGuest(); this.enter() }
  }

  // ---- screens
  show(name, opts) {
    const next = SCREENS[name](this, opts)
    this.current = next
    this.name = name
    this.view.replaceChildren(next.el)
    document.body.dataset.screen = name
    this.canvas.classList.toggle('shift', !!next.shift)
    if (next.focus && !isTouch) next.focus.focus()
  }
  #clear() {
    this.current = null
    this.name = 'race'
    this.view.replaceChildren()
    document.body.dataset.screen = 'race'
    this.canvas.classList.remove('shift')
  }

  /** After either sign-in: import offer, first nickname, then the hub. */
  async enter() {
    const { auth } = this
    const g = auth.guestToImport()
    if (g) {
      const yes = await dialog({
        title: '게스트 기록을 가져올까요?', dismiss: false,
        body: `${g.nickname || '게스트'}님의 기록과 업그레이드, 크레딧을 이 계정에 합칩니다. 합친 뒤 게스트 기록은 이 브라우저에서 지워집니다.`,
        actions: [['가져오지 않기', false, 'ghost'], ['가져오기', true, 'primary']],
      })
      if (auth.kind !== 'claude') return
      yes ? auth.importGuest() : auth.declineGuest()
    }
    this.engine.setPaint(paintOf(auth.profile))
    this.show(auth.profile.nickname ? 'hub' : 'nickname')
  }

  applySettings() {
    this.engine.setQuality(prefs.quality)
    this.engine.setAudio(audioLevels())
  }

  // ---- race
  startRace() {
    const p = this.auth.profile, r = prefs.race
    this.cfg = { ...r, opponents: r.mode === 'race' ? r.opponents : 0 }
    this.engine.startRace({
      ...this.cfg, paint: paintOf(p), upgrades: { ...p.upgrades },
      assist: { autoAccel: prefs.autoAccel, steering: prefs.assist / 100 },
    })
    this.#go()
  }
  restart() { this.engine.restart(); if (this.paused) this.engine.resume(); this.#go() }
  #go() {
    clearTimeout(this.finishTimer)
    this.racing = true
    this.paused = this.raceOver = false
    this.#clear()
    this.hud.begin(this.engine, this.cfg)
    this.hud.el.hidden = false
    this.#controls(true)
    if (this.#portrait) this.pause()
  }
  #controls(on) {
    this.input.active = on
    if (on) {
      this.input.build()
      this.input.measure()
      document.activeElement?.blur?.()
      try { focus() } catch { /* cross-origin parent */ }
    } else {
      this.input.release()
      this.input.neutral(this.engine.input)
      this.input.el.hidden = true
    }
  }
  pause() {
    if (!this.racing || this.paused || this.raceOver) return
    this.paused = true
    this.engine.pause()
    this.#controls(false)
    this.show('pause')
  }
  resume() {
    if (!this.paused || this.#portrait) return
    this.paused = false
    this.#clear()
    this.#controls(true)
    this.engine.resume()
  }
  #finish(result) {
    if (!this.racing || this.raceOver) return
    this.raceOver = true
    this.#controls(false)
    const outcome = applyResult(this.auth.profile, this.auth.counter, result, this.cfg)
    this.auth.save()
    this.hud.banner('결승선 통과', 2000)
    this.finishTimer = setTimeout(() => {
      this.hud.el.hidden = true
      this.show('results', { result, outcome, cfg: this.cfg })
    }, 2000)
  }
  quitRace(to = 'hub') {
    clearTimeout(this.finishTimer)
    this.racing = this.paused = false
    this.hud.el.hidden = true
    this.#controls(false)
    this.engine.stop()
    this.engine.setPaint(paintOf(this.auth.profile))
    this.show(to)
  }

  // ---- frame
  #loop(t) {
    requestAnimationFrame(t => this.#loop(t))
    const dt = Math.min(0.05, (t - this.#last) / 1000 || 0)
    this.#last = t
    const pressed = this.input.padPressed()
    if (this.racing && !this.paused) {
      if (this.input.active) {
        this.input.update(this.engine.input, dt)
        if (pressed.includes(9)) return this.pause()
        if (pressed.includes(3)) this.engine.cycleCamera()
        if (pressed.includes(8)) this.input.reset()
      }
      if (!this.hud.el.hidden) this.hud.frame()
    }
    if (pressed.length && !this.input.active) this.#padMenu(pressed)
  }
  /** Gamepad in menus: d-pad moves focus, A presses, B goes back. */
  #padMenu(pressed) {
    const scope = document.querySelector('dialog[open]') || this.view
    if (pressed.includes(1)) return scope.close ? scope.close() : this.current?.back?.()
    if (pressed.includes(9) && this.paused) return this.resume()
    const items = [...scope.querySelectorAll('button:not(:disabled),input')].filter(e => e.offsetParent && !e.closest('[inert]'))
    const at = items.indexOf(document.activeElement)
    const dir = pressed.some(b => b === 13 || b === 15) ? 1 : pressed.some(b => b === 12 || b === 14) ? -1 : 0
    if (dir) items[at < 0 ? 0 : (at + dir + items.length) % items.length]?.focus({ focusVisible: true })
    else if (pressed.includes(0)) (at < 0 ? scope.querySelector('.primary') : items[at])?.click()
  }

  #portrait = false
  #resize() {
    // Only a hand-held screen can be turned; a tall desktop window just reflows.
    this.#portrait = isTouch && innerHeight > innerWidth && !matchMedia('(any-hover: hover) and (any-pointer: fine)').matches && !this.root.contains(document.activeElement?.closest?.('input') || null)
    this.rotate.hidden = !this.#portrait
    if (this.#portrait) this.pause()
    this.input.measure()
  }
}
