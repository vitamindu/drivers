import { h, icon, btn, num } from '../dom.js'
import { credits } from '../profile.js'
import { dialog, toggleFullscreen, fsAvailable } from '../overlay.js'

export const SYNC = {
  saving: '저장하는 중', saved: '계정에 저장됨', readonly: '이 기기에만 저장됨', full: '저장 공간이 가득 참', offline: '연결되면 저장합니다',
}
const syncText = auth => (auth.kind === 'guest' ? '게스트' : SYNC[auth.sync] || '')

export function hub(app) {
  const { auth } = app
  const nick = h('b'), sync = h('small'), cr = h('b.cr')
  const update = () => {
    if (!auth.profile) return
    nick.textContent = auth.profile.nickname
    sync.textContent = syncText(auth)
    cr.textContent = num(credits(auth.profile))
  }
  update()
  const t = app.engine.track
  return {
    el: h('section.screen.hub', null,
      h('header.top', null,
        h('div.mark.sm', null, 'DRIVERS'),
        h('div.top-r', null,
          h('div.credits', null, cr, h('span', null, '크레딧')),
          h('button.chip', { onclick: () => profileMenu(app) }, icon('user', 22), h('span', null, nick, sync)),
          document.createElement('claude-share'),
          fsAvailable() && h('button.ibtn', { 'aria-label': '전체 화면', onclick: toggleFullscreen }, icon('full')))),
      h('footer.dock', null,
        h('div.car', null, h('h1', null, 'VANTIR R1'), h('p', null, `${t?.name || '코스타 세레나'} 해안 서킷${t?.lengthKm ? ` ${t.lengthKm.toFixed(1)} km` : ''}`)),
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
    : { readonly: '이 게임에 저장할 권한이 없어 기록이 이 기기에만 남습니다. 게임을 공유한 사람에게 참여 권한을 요청해 주세요.',
        full: '게임의 저장 공간이 가득 차서 기록이 이 기기에만 남습니다.',
        offline: '지금은 연결이 끊겨 있습니다. 이 기기에 저장해 두었다가 연결되면 계정에 올립니다.' }[auth.sync]
      || 'Claude 계정으로 로그인했습니다. 차고와 기록은 다른 기기에서도 이어집니다.'
  const pick = await dialog({ title: auth.profile.nickname, body: info, actions: [
    guest && auth.cloud === 'ready' && ['Claude 계정으로 로그인', 'claude', 'primary'],
    ['닉네임 변경', 'rename'],
    [guest ? '프로필 전환' : '로그아웃', 'out'],
    ['닫기', null, 'ghost'],
  ].filter(Boolean) })
  if (pick === 'rename') app.show('nickname', { rename: true })
  if (pick === 'out' || pick === 'claude') { auth.logout(); app.show('title') }
  if (pick === 'claude') document.querySelector('.choice:not(:disabled)')?.click()
}

