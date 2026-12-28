import { h, icon, btn, num, fmtTime, unit, segment, row, toggle } from '../dom.js'
import { total, recordsOf } from '../profile.js'
import { MAPS } from '../maps.js'
import { settings } from '../settings.js'

const FIELDS = [['lap', '최고 랩'], ['r1', '1랩'], ['r2', '2랩'], ['r3', '3랩'], ['r4', '4랩'], ['r5', '5랩']]
let field = 'lap'

export function records(app) {
  const { auth } = app
  let map = settings.race.map
  const mine = h('div.mine'), board = h('div.board', { 'aria-live': 'polite' })
  const drawMine = () => {
    const p = auth.profile
    if (!p) return
    const r = recordsOf(p, map)
    const li = (k, v) => h('li', null, h('span', null, k), h('b', null, v))
    mine.replaceChildren(
      h('div.hero', null, h('span', null, '최고 랩'), h('b', null, fmtTime(r.lap))),
      h('ul', null, FIELDS.slice(1).filter(([k]) => r[k] != null).map(([k, t]) => li(`${t} 레이스`, fmtTime(r[k])))),
      h('ul', null,
        li('최고 속도', r.speed ? unit(r.speed, 'km/h') : unit('', '없음')), li('최고 드리프트', r.drift ? unit(num(r.drift), '점') : unit('', '없음'))),
      h('h3', null, '모든 맵'), h('ul', null,
        li('출전', unit(num(total(p, 'races')), '회')), li('우승', unit(num(total(p, 'wins')), '회')), li('3위 이내', unit(num(total(p, 'podiums')), '회'))))
  }
  let ask = 0
  const say = (text, action) => board.replaceChildren(h('div.empty', null, h('p', null, text), action))
  async function load() {
    const me = ++ask
    if (auth.cloud === 'checking') return say('순위표에 연결하고 있습니다')
    if (!auth.canReadBoard) return say('지금은 서버에 연결할 수 없습니다')
    say('순위표를 불러오고 있습니다')
    try {
      const rows = await auth.leaderboard(field, map)
      if (me !== ask) return
      if (!rows.length) return say(auth.kind === 'account' ? '아직 기록이 없습니다. 첫 기록의 주인공이 되어 보세요' : '아직 기록이 없습니다')
      board.replaceChildren(h('ol', null, rows.map((r, i) =>
        h('li', { class: r.me ? 'me' : '' }, h('i', null, String(i + 1)), h('span', null, r.nickname, r.me && h('small', null, '나')), h('b', null, fmtTime(r.ms)))))
      )
      board.querySelector('.me')?.scrollIntoView({ block: 'nearest' })
    } catch {
      if (me === ask) say('순위표를 불러오지 못했습니다', btn('다시 시도', load))
    }
  }
  drawMine(); load()
  let cloud = auth.cloud, bsync = auth.sync
  const privacy = auth.kind === 'account'
    ? h('div.privacy', null, row('순위표에 공개', toggle('board-on', auth.profile.board, v => { auth.profile.board = v; auth.save() }, '순위표에 공개'),
        '켜면 닉네임과 기록 시간을 누구나 볼 수 있습니다. 끄면 내 기록이 순위표에서 지워집니다.'))
    : h('p.privacy.note', null, '게스트 기록은 순위표에 오르지 않습니다. 로그인하면 기록을 겨룰 수 있습니다.')
  return {
    el: h('section.screen.sheet.records', null,
      h('header', null, h('button.ibtn', { 'aria-label': '뒤로', onclick: () => app.show('hub') }, icon('back')), h('h2', null, '기록'),
        h('div.end.mapseg', null, segment('맵', MAPS.map(m => [m.id, m.name]), map, v => { map = v; drawMine(); load() }))),
      h('div.cols', null,
        h('div.col', null, h('h3', null, '내 기록'), mine),
        h('div.col.grow', null, h('div.col-h', null, h('h3', null, '순위표'), segment('순위표 종류', FIELDS, field, v => { field = v; load() })), board, privacy))),
    back: () => app.show('hub'),
    update() {
      drawMine()
      const posted = bsync === 'saving' && auth.sync === 'saved'
      bsync = auth.sync
      if (cloud !== auth.cloud || posted) { cloud = auth.cloud; load() }
    },
  }
}
