import { h, btn, row, segment } from '../dom.js'
import { LAPS } from '../profile.js'
import { MAX_PLAYERS } from '../versus.js'
import { settings, saveSettings, WEATHER_OPTIONS } from '../settings.js'
import { panel, trackArt } from './panel.js'

const ERR = { full: '방이 가득 찼습니다. 다른 방을 골라 주세요.', not_permitted: '이 계정으로는 방에 들어갈 수 없습니다.', limit_reached: '지금은 방을 더 열 수 없습니다. 잠시 뒤 다시 시도해 주세요.' }

/** Lobby: open parties, quick match, new party. */
export function versus(app, { note } = {}) {
  const v = app.versus
  const list = h('div.rooms'), msg = h('p.hint', { role: 'status' }, note || '')
  let busy = false, shown = ''
  const enter = async fn => {
    if (busy) return
    busy = true; msg.textContent = '방에 들어가는 중입니다'; update()
    try {
      await fn({ name: app.auth.profile.nickname, paint: app.paint() })
      if (app.name === 'versus') { if (v.room) app.show('party'); else msg.textContent = '방에 들어가지 못했습니다. 다시 시도해 주세요.' } else v.leave()
    } catch (e) { msg.textContent = ERR[e?.code] || '방에 들어가지 못했습니다. 다시 시도해 주세요.' }
    busy = false; if (app.name === 'versus') update()
  }
  const quick = btn('빠른 대전', () => enter(me => v.quick(me)), { cls: 'primary big', ic: 'play' })
  const make = btn('방 만들기', () => enter(me => v.create(me)))
  const count = h('p.hint')
  const update = () => {
    const ready = v.status === 'ready', rooms = ready ? v.rooms : []
    quick.disabled = make.disabled = !ready || busy
    count.textContent = { checking: '대전 서버에 연결하는 중입니다', lost: '연결이 끊겨 다시 연결하는 중입니다', none: '온라인 대전에 연결할 수 없습니다. Claude에 로그인한 상태로 게임 링크를 열어야 하고, 상대도 이 게임을 공유받은 사람이어야 합니다.' }[v.status]
      || (v.online > 1 ? `지금 ${v.online}명이 게임을 열어 두었습니다` : '지금은 혼자 접속해 있습니다. 공유받은 친구가 게임을 열면 여기에서 만날 수 있습니다.')
    const key = JSON.stringify([rooms, busy, ready])
    if (key === shown) return
    shown = key
    list.replaceChildren(...rooms.map(r => h('button.room', { disabled: busy || r.racing || r.n >= MAX_PLAYERS, onclick: () => enter(me => v.join(r.id, me)) },
      h('b', null, `${r.host}님의 방`), h('span', null, r.racing ? '경주 중' : r.n >= MAX_PLAYERS ? '가득 참' : '참가하기'), h('i', null, `${r.n}/${MAX_PLAYERS}`))))
    if (ready && !rooms.length) list.append(h('p.empty', null, '열린 방이 없습니다. 빠른 대전을 누르면 새 방이 만들어집니다.'))
  }
  update()
  return panel(app, '온라인 대전', [count, list, msg], { extra: null, foot: [make, quick], update, scene: h('div.course', null, trackArt(app.engine.track?.map), h('div.car', null, h('h1', null, '대전'), h('p', null, `최대 ${MAX_PLAYERS}명, 모두 같은 성능의 차로 달립니다`))) })
}

/** Party: who is here, readiness, and the host's settings. */
export function party(app, { note } = {}) {
  const v = app.versus, list = h('ol.party'), opts = h('div.stack'), foot = h('div.party-f'), status = h('p.hint', { role: 'status' })
  let shown = '', mode = null
  const update = () => {
    if (!v.room) return app.name === 'party' && app.show('versus', { note: '방 연결이 끊겼습니다.' })
    const ps = v.players, me = ps.find(p => p.me), host = v.isHost
    const key = JSON.stringify([ps.map(p => [p.id, p.name, p.paint.color, p.ready]), v.cfg])
    if (key === shown) return
    shown = key
    list.replaceChildren(...ps.map((p, i) => h('li', { class: p.me ? 'me' : '' }, h('i', { style: { background: p.paint.color } }), h('span', null, p.name), h('b', null, i === 0 ? '방장' : p.ready ? '준비 완료' : '대기 중'))))
    if (mode !== host) {
      mode = host
      opts.replaceChildren(...(host ? [
        row('랩', segment('랩 수', LAPS.map(n => [n, n + '랩']), v.cfg.laps, n => v.setCfg({ laps: n }))),
        row('날씨', segment('날씨', WEATHER_OPTIONS, settings.race.weather, w => { settings.race.weather = w; saveSettings() })),
      ] : []))
    }
    foot.replaceChildren(host ? btn('출발', () => app.versusStart(), { cls: 'primary big', ic: 'play', disabled: !v.canStart })
      : btn(me?.ready ? '준비 취소' : '준비', () => v.setReady(!me?.ready), { cls: me?.ready ? 'big' : 'primary big', ic: 'check' }))
    status.textContent = note || (ps.length < 2 ? '상대를 기다리는 중입니다' : host ? (v.canStart ? '준비한 사람과 함께 출발합니다' : '상대가 준비하면 출발할 수 있습니다') : `${v.cfg.laps}랩 경주입니다. 방장이 출발을 누르면 시작합니다`)
    note = ''
  }
  update()
  return panel(app, '대전 방', [status, list, opts], { foot, update, back: async () => { await v.leave(); app.show('versus') } })
}
