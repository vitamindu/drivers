import { h, icon, btn, num } from '../dom.js'
import { credits } from '../profile.js'
import { mapOf } from '../maps.js'
import { dialog, toast, toggleFullscreen, fsAvailable } from '../overlay.js'

export const SYNC = {
  saving: '저장하는 중', saved: '계정에 저장됨', expired: '다시 로그인해 주세요', offline: '연결되면 저장합니다',
}
const syncText = auth => (auth.kind === 'guest' ? '게스트' : SYNC[auth.sync] || '')

export function hub(app) {
  const { auth } = app
  const nick = h('b'), sync = h('small'), cr = h('b.cr'), pals = h('small'), asks = h('em', { hidden: true })
  const update = () => {
    if (!auth.profile) return
    nick.textContent = auth.profile.nickname
    sync.textContent = syncText(auth)
    cr.textContent = num(credits(auth.profile))
    const f = app.friends, n = f.online.length
    pals.textContent = auth.kind === 'guest' ? '로그인 필요' : f.status === 'on' ? (n ? `${n}명 접속 중` : f.friends.length ? '모두 오프라인' : '추가해 보세요') : f.status === 'expired' ? '다시 로그인' : '연결 중'
    asks.hidden = !f.incoming.length
    asks.textContent = String(f.incoming.length)
  }
  update()
  const t = app.engine.track, map = mapOf(app.engine.map)
  return {
    el: h('section.screen.hub', null,
      h('header.top', null,
        h('div.mark.sm', null, 'DRIVERS'),
        h('div.top-r', null,
          h('div.credits', null, cr, h('span', null, '크레딧')),
          h('button.chip', { onclick: () => app.show('friends') }, icon('friends', 24), h('span', null, h('b', null, '친구', asks), pals)),
          h('button.chip', { onclick: () => profileMenu(app) }, icon('user', 22), h('span', null, nick, sync)),
          fsAvailable() && h('button.ibtn', { 'aria-label': '전체 화면', onclick: toggleFullscreen }, icon('full')))),
      h('footer.dock', null,
        h('div.car', null, h('h1', null, 'VANTIR R1'), h('p', null, `${map.name} 서킷${t?.lengthKm ? ` ${t.lengthKm.toFixed(1)} km` : ''}`)),
        h('nav', null,
          btn('차고', () => app.show('garage'), { ic: 'garage' }),
          btn('기록', () => app.show('records'), { ic: 'trophy' }),
          btn('설정', () => app.show('settings'), { ic: 'gear' }),
          btn('온라인 대전', () => app.show('versus'), { ic: 'versus' }),
          btn('레이스', () => app.show('setup'), { cls: 'primary big', ic: 'play' })))),
    update,
  }
}

async function profileMenu(app) {
  const { auth } = app
  const guest = auth.kind === 'guest'
  const info = guest ? '게스트로 달리고 있습니다. 기록은 이 브라우저에만 저장됩니다.'
    : { offline: '지금은 연결이 끊겨 있습니다. 이 기기에 저장해 두었다가 연결되면 계정에 올립니다.', expired: '로그인이 만료되었습니다. 다시 로그인하면 이 기기에 저장한 기록이 계정에 합쳐집니다.' }[auth.sync]
      || `${auth.name} 계정으로 로그인했습니다. 차고와 기록은 다른 기기에서도 이어집니다.`
  const pick = await dialog({ title: auth.profile.nickname, body: info, actions: [
    guest && auth.cloud === 'ready' && ['로그인 / 회원가입', 'out', 'primary'],
    ['닉네임 변경', 'rename'],
    !guest && ['로그아웃', 'out'],
    !guest && ['계정 삭제', 'remove', 'ghost'],
    ['닫기', null, 'ghost'],
  ].filter(Boolean) })
  if (pick === 'rename') app.show('nickname', { rename: true })
  if (pick === 'out') { await auth.logout(); app.show('title') }
  if (pick === 'remove') removeAccount(app)
}

async function removeAccount(app) {
  const pw = h('input', { type: 'password', autocomplete: 'current-password', 'aria-label': '비밀번호', placeholder: '비밀번호' })
  const ok = await dialog({ title: '계정을 삭제할까요?', body: [h('p', null, '기록, 차고, 순위표가 모두 지워지고 되돌릴 수 없습니다. 비밀번호를 입력해 주세요.'), pw], actions: [['취소', false, 'ghost'], ['삭제', true, 'primary']] })
  if (!ok) return
  const r = await app.auth.remove(pw.value)
  if (r === 'ok') { app.show('title'); toast('계정을 삭제했습니다') } else toast(r === 'wrong' ? '비밀번호가 맞지 않습니다' : '삭제하지 못했습니다. 잠시 뒤 다시 시도해 주세요')
}
