import { h, btn, num, fmtTime, unit } from '../dom.js'
import { dialog } from '../overlay.js'

export function pause(app) {
  const sure = async (title, label) => app.raceOver || await dialog({ title, body: '지금까지의 기록은 저장되지 않습니다.', actions: [['취소', false, 'ghost'], [label, true, 'primary']] })
  return {
    el: h('section.screen.pause', null, h('div.pause-b', null,
      h('h2', null, '일시정지'),
      btn('계속하기', () => app.resume(), { cls: 'primary big', ic: 'play' }),
      btn('처음부터 다시', async () => { if (await sure('처음부터 다시 달릴까요?', '다시 시작')) app.restart() }, { ic: 'reset' }),
      btn('설정', () => app.show('settings', { from: 'pause' }), { ic: 'gear' }),
      btn('레이스 나가기', async () => { if (await sure('레이스를 끝낼까요?', '나가기')) app.quitRace() }, { ic: 'garage' }))),
    back: () => app.resume(),
  }
}

export function results(app, { result: r, outcome: o, cfg }) {
  const contest = cfg.mode === 'race' && r.racers > 1
  const head = contest ? [h('b', null, String(r.position)), h('span', null, `위 / ${r.racers}대`)] : [h('b.t', null, fmtTime(r.timeMs))]
  const li = (k, v, fresh) => h('li', null, h('span', null, k, fresh && h('em', null, '신기록')), h('b', null, v))
  const gap = x => (x.timeMs == null ? '완주 전' : fmtTime(x.timeMs))
  return {
    el: h('section.screen.results', null,
      h('div.res-l', null,
        h('p.lead', null, contest ? (r.position === 1 ? '우승했습니다' : r.position <= 3 ? '포디움에 올랐습니다' : '레이스 완료') : cfg.mode === 'race' ? '레이스 완료' : '타임어택 완료'),
        h('div.place', { class: contest && r.position === 1 ? 'win' : '' }, head),
        h('ul.facts', null,
          contest && li('기록', fmtTime(r.timeMs), o.newRace),
          !contest && o.newRace && li(`${r.laps}랩 기록`, fmtTime(r.timeMs), true),
          li('최고 랩', fmtTime(r.bestLapMs), o.newLap),
          li('최고 속도', unit(Math.round(r.topSpeed || 0), 'km/h')),
          li('드리프트', unit(num(r.driftScore), '점')))),
      h('div.res-r', null,
        contest && h('ol.standing', null, (r.results || []).map((x, i) => h('li', { class: x.player ? 'me' : '' }, h('i', null, String(i + 1)), h('span', null, x.player ? app.auth.profile?.nickname || '나' : x.name), h('b', null, gap(x))))),
        h('div.pay', null, h('ul', null, o.lines.map(([k, v]) => li(k, '+' + num(v)))), h('div.sum', null, h('span', null, '획득 크레딧'), h('b', null, '+' + num(o.sum)))),
        h('div.btns', null,
          btn('메인으로', () => app.quitRace(), { ic: 'garage' }),
          btn('설정 변경', () => app.quitRace('setup'), { ic: 'gear' }),
          btn('다시 달리기', () => app.restart(), { cls: 'primary', ic: 'reset' })))),
  }
}
