import { h, icon, btn } from '../dom.js'
import { dialog, toast } from '../overlay.js'
import { PROBLEMS } from '../friends.js'
import { panel } from './panel.js'

const STATE = { off: '오프라인', menu: '접속 중', party: '대전 방에 있음', race: '경주 중' }
const mini = (label, onclick, props) => h('button.mini', { onclick, ...props }, label)
/** Runs an action with its button switched off, and explains a refusal. */
async function run(b, f, done) {
  b.disabled = true
  const r = await f
  b.disabled = false
  if (!r.ok) toast(PROBLEMS[r.error] || PROBLEMS.error)
  else if (r.friend) toast(`${r.friend}님과 친구가 되었습니다`)
  else if (done) toast(done)
  return r
}

/** One friend: name, what they are doing, and what can be done about it from here. */
export function friendRow(app, f, { menu } = {}) {
  const v = app.versus, here = v.room && (f.r === v.id || v.players.some(p => p.code === f.c)), sent = app.friends.invited(f.c)
  const invite = f.s !== 'off' && !here && mini(sent ? '초대함' : '초대', async e => { const b = e.currentTarget; b.disabled = true; await app.inviteFriend(f); if (!app.friends.invited(f.c)) b.disabled = false }, { disabled: sent, class: 'hot' })
  return h('li', { class: f.s === 'off' ? 'off' : '' }, h('u', { class: 's-' + f.s }), h('span', null, h('b', null, f.n), h('small', null, here ? '같은 방에 있음' : STATE[f.s])),
    f.r && !here && mini('참가', () => app.joinRoom(f.r)), invite,
    menu && h('button.mini.ic', { 'aria-label': `${f.n} 메뉴`, onclick: () => menu(f) }, icon('more', 20)))
}
/** Adds someone met in a race, whose account id is not known. */
export function addButton(app, c, n) {
  if (!app.friends.code || app.friends.knows(c)) return null
  return mini('친구 추가', e => run(e.currentTarget, app.friends.act('add', { code: c }), `${n}님에게 요청을 보냈습니다`))
}

export function friends(app, { from = 'hub' } = {}) {
  const f = app.friends, { auth } = app, party = from === 'party'
  const back = () => app.show(from === 'party' && !app.versus.room ? 'versus' : from)
  if (auth.kind !== 'account' || f.status === 'expired') {
    const out = f.status === 'expired'
    return panel(app, '친구', h('div.stack', null, h('p.hint', null, out ? '로그인이 만료되었습니다. 다시 로그인하면 친구 목록이 보입니다.' : '친구를 추가하고 초대하려면 로그인이 필요합니다. 게스트 기록은 로그인한 뒤 계정으로 옮길 수 있습니다.')), {
      back, foot: btn('로그인하기', async () => { await app.versus.leave(); await auth.logout(); app.show('title') }, { cls: 'primary big', ic: 'user' }), scene: h('div.car', null, h('h1', null, 'VANTIR R1')) })
  }
  const input = h('input', { id: 'friend-id', type: 'text', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'send', maxlength: '20', placeholder: '친구의 아이디', 'aria-label': '친구의 아이디', oninput: () => { say.textContent = help } })
  const help = `내 아이디는 ${auth.name} 입니다`, say = h('p.hint', { role: 'status' }, help)
  const send = h('button.btn.primary', null, h('span', null, '요청'))
  send.type = 'submit'
  const form = h('form.addf', { onsubmit: async e => {
    e.preventDefault()
    const name = input.value.trim().toLowerCase()
    if (send.disabled) return
    if (!/^[a-z0-9_]{4,20}$/.test(name)) { say.textContent = PROBLEMS.invalid; return input.focus() }
    send.disabled = true
    const r = await f.act('add', { name })
    send.disabled = false
    say.textContent = !r.ok ? PROBLEMS[r.error] || PROBLEMS.error : r.friend ? `${r.friend}님과 친구가 되었습니다` : '요청을 보냈습니다'
    if (r.ok) { input.value = ''; input.blur() }
  } }, input, send)
  const lists = h('div')
  const group = (title, items) => items.length > 0 && [h('h3', null, title), h('ul.people', null, items)]
  const person = (n, note, ...buttons) => h('li', null, h('span', null, h('b', null, n), note && h('small', null, note)), buttons)
  const menu = async x => {
    const pick = await dialog({ title: x.n, body: '삭제하면 서로의 목록에서 사라집니다. 차단하면 이 사람이 다시 요청할 수 없습니다.', actions: [['닫기', null, 'ghost'], ['차단', 'block'], ['친구 삭제', 'remove']] })
    if (!pick) return
    const r = await f.act(pick, { code: x.c })
    toast(r.ok ? (pick === 'block' ? `${x.n}님을 차단했습니다` : `${x.n}님을 친구에서 삭제했습니다`) : PROBLEMS[r.error] || PROBLEMS.error)
  }
  let shown = ''
  const update = () => {
    if (auth.kind !== 'account' || f.status === 'expired') return app.show('friends', { from })
    const met = f.recent.filter(p => !f.knows(p.c) && !f.incoming.some(i => i.c === p.c))
    const key = JSON.stringify([f.status, f.friends, f.incoming, f.outgoing, f.blocked, met, f.friends.map(x => f.invited(x.c)), app.versus.room && app.versus.id])
    if (key === shown) return
    shown = key
    if (f.status !== 'on' && !f.code) return lists.replaceChildren(h('p.hint', null, f.status === 'lost' ? '친구 목록에 연결할 수 없습니다. 다시 연결하는 중입니다' : '친구 목록을 불러오고 있습니다'))
    lists.replaceChildren(...[
      f.status === 'lost' && h('p.hint', null, '연결이 끊겨 다시 연결하는 중입니다'),
      group('받은 요청', f.incoming.map(p => person(p.n, p.id ? '내 아이디로 요청했습니다' : '함께 달린 사람입니다',
        mini('거절', e => run(e.currentTarget, f.act('decline', { code: p.c }))), mini('수락', e => run(e.currentTarget, f.act('accept', { code: p.c })), { class: 'hot' })))),
      h('h3', null, '친구', f.friends.length > 0 && h('em.count-n', null, String(f.friends.length))),
      f.friends.length ? h('ul.people', null, f.friends.map(x => friendRow(app, x, { menu }))) : h('p.hint', null, '아직 친구가 없습니다. 아이디로 요청하거나, 온라인 대전에서 함께 달린 사람을 추가해 보세요.'),
      group('최근 함께 달린 사람', met.map(p => person(p.n, '', addButton(app, p.c, p.n)))),
      group('보낸 요청', f.outgoing.map(o => person(o.n, '답을 기다리는 중', mini('취소', e => run(e.currentTarget, f.act('cancel', { k: o.k })))))),
      group('차단한 사람', f.blocked.map(b => person(b.n, '', mini('해제', e => run(e.currentTarget, f.act('unblock', { code: b.c })))))),
    ].flat().filter(Boolean))
  }
  update()
  return panel(app, '친구', [form, say, lists], { back, update, scene: h('div.car', null, h('h1', null, 'VANTIR R1'), party && h('p', null, '대전 방에 있습니다')) })
}
