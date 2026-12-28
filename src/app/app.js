import { h, icon } from './dom.js'
import { Auth } from './auth.js'
import { Hud } from './hud.js'
import { Input } from './input.js'
import { settings as prefs, loadSettings, saveSettings, audioLevels, isTouch, rollWeather, WEATHER_NAMES } from './settings.js'
import { applyResult, paintOf } from './profile.js'
import { dialog, dialogOpen, toast, card } from './overlay.js'
import { Friends, PROBLEMS } from './friends.js'
import { rememberTrack } from './screens/mapart.js'
import { title, nickname, account } from './screens/title.js'
import { hub } from './screens/hub.js'
import { garage } from './screens/garage.js'
import { setup } from './screens/setup.js'
import { records } from './screens/records.js'
import { settings } from './screens/settings.js'
import { versus, party } from './screens/versus.js'
import { friends } from './screens/friends.js'
import { loading } from './screens/loading.js'
import { pause, results } from './screens/race.js'
import { Versus, MAX_PLAYERS } from './versus.js'

const SCREENS = { title, nickname, account, hub, garage, setup, records, settings, pause, results, versus, party, friends, loading }

export class App {
  racing = false      // a race exists (running, paused or just finished)
  paused = false
  raceOver = false    // the finish event arrived
  mapState = null     // the party's map on this page: {map, p: 0..1, ready, failed}
  #last = 0
  #load = 0
  #cards = new Map()

  constructor(engine, canvas, root) {
    loadSettings()
    this.engine = engine
    this.canvas = canvas
    this.root = root
    this.auth = new Auth()
    this.friends = new Friends(this.auth)
    this.input = new Input({ camera: () => engine.cycleCamera(), pause: () => this.pause() })
    this.hud = new Hud({ onpause: () => this.pause(), oncamera: () => engine.cycleCamera(), onreset: () => this.input.reset() })
    this.view = h('div.view')
    this.rotate = h('div.rotate', { hidden: true }, icon('rotate', 72), h('p', null, '기기를 가로로 돌려 주세요'))
    this.hud.onNitro = (v, full) => this.input.showNitro(v, full)
    root.append(this.hud.el, this.input.el, this.view, this.rotate)
    this.input.el.hidden = true

    this.versus = new Versus()
    this.versus.addEventListener('change', () => { this.#partyMap(); this.#publish(); if (['versus', 'party', 'results', 'friends'].includes(this.name)) this.current?.update?.() })
    this.versus.addEventListener('race', e => this.#versusRace(e.detail))
    this.versus.connect()
    this.friends.addEventListener('change', () => { if (['hub', 'party', 'friends'].includes(this.name)) this.current?.update?.() })
    this.friends.addEventListener('invite', () => this.#invites())
    this.friends.addEventListener('say', e => { if (!this.racing && !this.versus.race) toast(e.detail) })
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
    this.#loaded()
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
    this.#invites()
    this.canvas.classList.toggle('shift', !!next.shift)
    if (next.focus && !isTouch) next.focus.focus()
  }
  #clear() {
    this.current = null
    this.name = 'race'
    this.#invites()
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

  // ---- maps
  #loaded() { prefs.map = this.engine.map; saveSettings(); rememberTrack(this.engine.map, this.engine.track) }
  /** Start fetching a map that will probably be raced soon. */
  preload(map) {
    clearTimeout(this.preloadTimer)
    this.preloadTimer = setTimeout(() => { if (this.engine.map !== map) this.engine.preload(map) }, 350)
  }
  /** Puts `map` into the engine behind a loading screen. Resolves false when the player gives up. */
  #needMap(map, opts) {
    clearTimeout(this.preloadTimer)
    // Asking for the current map again cancels any other one still on its way: it must not replace the world mid-race.
    if (this.engine.map === map) { this.engine.loadMap(map); return true }
    const run = ++this.#load
    return new Promise(done => {
      const back = () => { if (run === this.#load) { this.#load++; if (this.engine.map) this.engine.loadMap(this.engine.map); done(false) } }
      const go = async () => {
        this.show('loading', { map, back, retry: go, ...opts })
        const screen = this.current
        try { await this.engine.loadMap(map, p => screen.progress(p)) } catch (e) { console.warn(e) }
        if (run !== this.#load) { // given up too late to stop it: the menu now stands in the new map
          if (this.engine.map === map && !this.racing) { this.#loaded(); if (this.name === 'hub' || this.name === 'setup') this.show(this.name) }
          return
        }
        if (this.engine.map !== map) return screen.fail()
        this.#loaded()
        done(true)
      }
      go()
    })
  }
  /** In a party, the map the host picked is loaded in the background and shown behind the menu. */
  #partyMap() {
    const v = this.versus
    if (!v.room) { clearTimeout(this.mapTimer); if (this.mapState) { this.mapState = null; v.setMap(null, null) } return }
    if (!v.known || this.racing || v.race || this.mapState?.map === v.cfg.map) return
    const map = v.cfg.map, m = this.mapState = { map, p: 0, ready: this.engine.map === map, failed: false }
    clearTimeout(this.mapTimer)
    v.setMap(m.ready ? map : null, null)
    if (m.ready) this.engine.loadMap(map)
    else this.mapTimer = setTimeout(async () => {
      try { await this.engine.loadMap(map, p => { m.p = p; if (this.mapState === m) this.current?.progress?.(p) }) } catch (e) { console.warn(e) }
      if (this.mapState !== m) return
      m.ready = this.engine.map === map
      m.failed = !m.ready
      if (m.ready) this.#loaded()
      v.setMap(m.ready ? map : null, m.failed ? map : null)
    }, 400) // the host may be flicking through the maps
  }
  retryMap() { this.mapState = null; this.#partyMap() }

  // ---- friends
  #publish() {
    const v = this.versus, room = v.room ? v.id : null
    this.friends.publish(this.racing || v.race ? { s: 'race', r: room } : room ? { s: 'party', r: room, o: v.players.length < MAX_PLAYERS } : { s: 'menu' })
  }
  /** Invitations show in any menu; during a race they wait until it is over. */
  #invites() {
    const f = this.friends, busy = (this.racing && this.name !== 'results') || ['title', 'nickname', 'account', 'loading', 'race'].includes(this.name)
    for (const [id, c] of this.#cards) if (busy || (id !== 'late' && !f.invites.some(i => i.id === id && i.until > Date.now()))) { c.close(); this.#cards.delete(id); if (!busy) f.drop(id) }
    for (const i of f.invites) {
      if (busy) { i.late = true; continue }
      if (this.#cards.has(i.id)) continue
      const left = i.until - Date.now()
      if (left > 1500) {
        this.#cards.set(i.id, card({ title: `${i.n}님의 초대`, text: '같이 달리자고 합니다. 대전 방으로 갈까요?', left, onclose: () => f.drop(i.id), actions: [
          ['거절', () => f.answer(i.id, false), 'ghost'],
          ['참가하기', async () => { const r = await f.answer(i.id, true); r.ok ? this.joinRoom(r.room) : toast(PROBLEMS[r.error] || PROBLEMS.error) }, 'primary']] }))
        continue
      }
      f.drop(i.id)
      if (!i.late) continue
      const now = f.friends.find(x => x.c === i.c)
      this.#cards.get('late')?.close()
      if (now?.r) this.#cards.set('late', card({ title: `${i.n}님이 초대했었습니다`, text: '경주하는 동안 온 초대입니다. 방은 아직 열려 있습니다.', left: 20000, actions: [['닫기', null, 'ghost'], ['참가하기', () => this.joinRoom(now.r), 'primary']] }))
      else toast(`경주하는 동안 ${i.n}님이 초대했었습니다`)
    }
  }
  me() { return { name: this.auth.profile.nickname, paint: this.paint(), code: this.friends.code, map: prefs.race.map } }
  joinRoom(room) {
    if (this.racing) this.quitRace()
    if (this.versus.room && this.versus.id === room) return this.show('party')
    this.show('versus', { room })
  }
  /** From anywhere in the menus: opens a party first when there is none. */
  async inviteFriend(f) {
    if (!this.versus.room) {
      const from = this.name
      try { await this.versus.create(this.me()) } catch { return toast('방을 만들지 못했습니다. 다시 시도해 주세요') }
      if (this.name === from && this.versus.room) this.show('party')
    }
    const r = await this.friends.invite(f.c, this.versus.id)
    toast(r.ok ? `${f.n}님을 초대했습니다` : r.error === 'slow_down' ? '방금 여러 번 초대했습니다. 잠시 뒤 다시 해 주세요' : PROBLEMS[r.error] || PROBLEMS.error)
  }

  // ---- race
  async startRace() {
    const p = this.auth.profile, r = prefs.race
    if (!await this.#needMap(r.map)) return this.show('setup')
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
  async #versusRace({ map, laps, weather, net, race }) {
    document.querySelectorAll('dialog[open]').forEach(d => d.close())
    // Normally loaded long ago. If not, the others go ahead and this car joins late, or drops out.
    const ok = await this.#needMap(map, { party: true }), v = this.versus
    if (v.race !== race) return ok || this.name === 'loading' ? this.show(v.room ? 'party' : 'versus') : undefined
    if (!ok) { this.mapState = null; v.endRace(); return this.show(v.room ? 'party' : 'versus') }
    this.friends.met(net.players.filter(p => !p.me && p.code).map(p => ({ c: p.code, n: p.name })))
    this.cfg = { mode: 'race', map, laps, weather, net: true, opponents: net.players.length - 1, difficulty: prefs.race.difficulty }
    this.engine.startRace({ ...this.cfg, net, paint: this.paint(), assist: { autoAccel: prefs.autoAccel, steering: prefs.assist / 100 } })
    this.#go()
  }
  restart() { if (this.cfg.net) return; this.engine.restart(); if (this.paused) this.engine.resume(); this.#go() }
  #go() {
    clearTimeout(this.finishTimer)
    this.racing = true
    this.paused = this.raceOver = false
    this.#clear()
    this.#publish()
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
    this.mapState = null
    this.#partyMap()
    this.#publish()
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
    const items = [...document.querySelectorAll('.cards button'), ...scope.querySelectorAll('button:not(:disabled),input')].filter(e => e.offsetParent && !e.closest('[inert]'))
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
