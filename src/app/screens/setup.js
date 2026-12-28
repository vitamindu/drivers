import { h, btn, row, segment, fmtTime } from '../dom.js'
import { DIFFICULTY, LAPS, recordsOf } from '../profile.js'
import { settings, saveSettings, WEATHER_OPTIONS } from '../settings.js'
import { panel } from './panel.js'
import { mapStage } from './mapart.js'

export function setup(app) {
  const cfg = settings.race
  const rivals = h('div.group')
  const about = h('p.hint')
  const set = (k, v) => { cfg[k] = v; saveSettings(); draw() }
  const draw = () => {
    rivals.classList.toggle('off', cfg.mode === 'timeattack')
    rivals.inert = cfg.mode === 'timeattack'
    about.textContent = cfg.mode === 'race' ? '상대보다 먼저 결승선을 통과하세요. 순위가 높고 난이도가 높을수록 크레딧이 늘어납니다.'
      : '혼자 달리며 최고 랩에 도전합니다.'
  }
  rivals.append(
    row('상대 차량', segment('상대 차량 수', [0, 1, 2, 3, 4, 5].map(n => [n, n ? n + '대' : '없음']), cfg.opponents, v => set('opponents', v))),
    row('난이도', segment('난이도', DIFFICULTY, cfg.difficulty, v => set('difficulty', v))))
  draw()
  const stage = mapStage(app, cfg.map, {
    onpick: id => { set('map', id); stage.set(id); app.preload(id) },
    info: id => { const { lap } = recordsOf(app.auth.profile, id); return [lap != null && `내 최고 랩 ${fmtTime(lap)}`] },
  })
  app.preload(cfg.map)
  return panel(app, '레이스 설정', [
    h('div.stack', null,
      row('모드', segment('모드', [['race', '레이스'], ['timeattack', '타임어택']], cfg.mode, v => set('mode', v))),
      about,
      row('랩', segment('랩 수', LAPS.map(n => [n, n + '랩']), cfg.laps, v => set('laps', v))),
      row('날씨', segment('날씨', WEATHER_OPTIONS, cfg.weather, v => set('weather', v))),
      rivals),
  ], { foot: btn('출발', () => app.startRace(), { cls: 'primary big', ic: 'play' }), stage: stage.el })
}
