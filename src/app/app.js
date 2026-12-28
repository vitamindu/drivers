import { h, icon } from './dom.js'
import { Auth } from './auth.js'
import { Hud } from './hud.js'
import { Input } from './input.js'
import { settings as prefs, loadSettings, audioLevels, isTouch, rollWeather, WEATHER_NAMES } from './settings.js'
import { applyResult, paintOf } from './profile.js'
import { dialog, dialogOpen } from './overlay.js'
import { title, nickname, account } from './screens/title.js'
import { hub } from './screens/hub.js'
import { garage } from './screens/garage.js'
import { setup } from './screens/setup.js'
import { records } from './screens/records.js'
import { settings } from './screens/settings.js'
import { versus, party } from './screens/versus.js'
import { pause, results } from './screens/race.js'
import { Versus } from './versus.js'

const SCREENS = { title, nickname, account, hub, garage, setup, records, settings, pause, results, versus, party }

export class App {
  racing = false      // a race exists (running, paused or just finished)
  paused = false
  raceOver = false    // the finish event arrived
  #last = 0

  constructor(engine, canvas, root) {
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

    this.versus = new Versus()
    this.versus.addEventListener('change', () => { if (this.name === 'versus' || this.name === 'party' || this.name === 'results') this.current?.update?.() })
    this.versus.addEventListener('race', e => this.#versusRace(e.detail))
    this.versus.connect()
    engine.on('left', e => { if (this.racing) this.hud.banner(`${e.name}님이 나갔습니다`) })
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


    this.applySettings()
    engine.showGarage({ paint: paintOf(this.auth.guestSave || {}) })
    this.#resize()
    requestAnimationFrame(t => this.#loop(t))
  }

  async start() {
    // A room in the address (an invitation) is joined right after signing in.
    this.invite = /^r[a-z0-9]{6}$/.exec(new URLSearchParams(location.search).get('room') || '')?.[0] || null
    this.show('title')
    await this.auth.connected
    if (this.name === 'title' && this.auth.session && this.auth.open(this.auth.session) === 'ok') this.enter()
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
      if (auth.kind !== 'account') return
      yes ? auth.importGuest() : auth.declineGuest()
    }
    this.engine.setPaint(paintOf(auth.profile))
    if (!auth.profile.nickname) return this.show('nickname')
    this.home()
  }

  /** The main menu, or the party an invitation points to. */
  home() {
    if (!this.invite) return this.show('hub')
    const room = this.invite
    this.invite = null
    history.replaceState(null, '', location.pathname)
    this.show('versus', { room })
  }

  applySettings() {
    this.engine.setQuality(prefs.quality)
    this.engine.setAudio(audioLevels())
  }

  // ---- race
  startRace() {
    const p = this.auth.profile, r = prefs.race
    this.cfg = { ...r, opponents: r.mode === 'race' ? r.opponents : 0 }
    this.cfg.weather = rollWeather(r.weather)
    this.engine.startRace({
      ...this.cfg, paint: paintOf(p), upgrades: { ...p.upgrades },
      assist: { autoAccel: prefs.autoAccel, steering: prefs.assist / 100 },
    })
    this.#go()
  }
  paint() { return paintOf(this.auth.profile) }
  versusStart() { this.versus.start(rollWeather(prefs.race.weather)) }
  /** Everyone gets this at the same moment; whatever menu is open gives way to the race. */
  #versusRace({ laps, weather, net }) {
    document.querySelectorAll('dialog[open]').forEach(d => d.close())
    this.cfg = { mode: 'race', laps, weather, net: true, opponents: net.players.length - 1, difficulty: prefs.race.difficulty }
    this.engine.startRace({ ...this.cfg, net, paint: this.paint(), assist: { autoAccel: prefs.autoAccel, steering: prefs.assist / 100 } })
    this.#go()
  }
  restart() { if (this.cfg.net) return; this.engine.restart(); if (this.paused) this.engine.resume(); this.#go() }
  #go() {
    clearTimeout(this.finishTimer)
    this.racing = true
    this.paused = this.raceOver = false
    this.#clear()
    this.hud.begin(this.engine, this.cfg)
    this.hud.el.hidden = false
    if (this.cfg.weather !== 'clear') this.hud.banner(`날씨 ${WEATHER_NAMES[this.cfg.weather]}`, 3200)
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
    let outcome = null
    const settle = () => { outcome = applyResult(this.auth.profile, this.auth.counter, result, this.cfg); this.auth.save() }
    if (!this.cfg.net) settle()
    this.hud.banner('결승선 통과', 2000)
    this.finishTimer = setTimeout(() => {
      this.hud.el.hidden = true
      if (this.cfg.net) { this.#standing(result); settle() } // the others' times have arrived by now
      this.show('results', { result, outcome, cfg: this.cfg })
    }, 2000)
  }
  #standing(result) {
    result.results = this.engine.standing()
    result.position = result.results.findIndex(x => x.player) + 1
  }
  standing(result) { if (this.racing && this.cfg.net) this.#standing(result) }
  quitRace(to = 'hub') {
    if (this.cfg?.net) { this.versus.endRace(); to = this.versus.room ? 'party' : 'versus' }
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
