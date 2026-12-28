// Per-device preferences (a tablet and a desktop want different ones), so they stay out of the cloud save.
import * as store from './store.js'
import { mapId } from './maps.js'

export const isTouch = matchMedia('(any-pointer: coarse)').matches || navigator.maxTouchPoints > 0

export const WEATHERS = ['clear', 'cloud', 'rain']
export const WEATHER_OPTIONS = [['random', '랜덤'], ['clear', '맑음'], ['cloud', '흐림'], ['rain', '비']]
export const WEATHER_NAMES = { clear: '맑음', cloud: '흐림', rain: '비' }
/** Random: 55% clear, 20% overcast, 25% rain. */
export const rollWeather = w => { if (WEATHERS.includes(w)) return w; const r = Math.random(); return r < 0.55 ? 'clear' : r < 0.75 ? 'cloud' : 'rain' }

const DEFAULTS = {
  quality: 'auto', master: 80, engine: 80, sfx: 80,
  scheme: isTouch ? 'buttons' : 'keys', autoAccel: isTouch, sensitivity: 50, assist: 50, size: 100, swap: false, map: mapId(), // map = the one loaded last
  race: { map: mapId(), mode: 'race', laps: 3, opponents: 5, difficulty: 0.45, weather: 'random' },
}
const oneOf = (v, list, d) => (list.includes(v) ? v : d)
const range = (v, a, b, d) => (Number.isFinite(v) ? Math.min(b, Math.max(a, v)) : d)

function clean(s) {
  s = s && typeof s === 'object' ? s : {}
  const d = DEFAULTS, r = s.race || {}
  return {
    quality: oneOf(s.quality, ['auto', 'low', 'medium', 'high', 'ultra'], d.quality),
    master: range(s.master, 0, 100, d.master), engine: range(s.engine, 0, 100, d.engine), sfx: range(s.sfx, 0, 100, d.sfx),
    scheme: oneOf(s.scheme, ['buttons', 'drag', 'keys'], d.scheme),
    autoAccel: typeof s.autoAccel === 'boolean' ? s.autoAccel : d.autoAccel,
    sensitivity: range(s.sensitivity, 0, 100, d.sensitivity), assist: range(s.assist, 0, 100, d.assist),
    size: range(s.size, 80, 130, d.size), swap: s.swap === true, map: mapId(s.map),
    race: {
      map: mapId(r.map ?? s.map), mode: oneOf(r.mode, ['race', 'timeattack'], 'race'), laps: Math.round(range(r.laps, 1, 5, 3)),
      opponents: Math.round(range(r.opponents, 0, 5, 5)), difficulty: oneOf(r.difficulty, [0.2, 0.45, 0.7, 0.95], 0.45), weather: oneOf(r.weather, ['random', ...WEATHERS], 'random'),
    },
  }
}
export const settings = clean(null)
/** Read after a hot-reload restore, before anything uses them. */
export const loadSettings = () => Object.assign(settings, clean(store.read('settings')))
export const saveSettings = () => store.write('settings', settings)
export const resetSettings = () => { const { race, map } = settings; Object.assign(settings, clean({ race, map })); saveSettings() }

export const audioLevels = () => ({ master: settings.master / 100, engine: settings.engine / 100, sfx: settings.sfx / 100 })
