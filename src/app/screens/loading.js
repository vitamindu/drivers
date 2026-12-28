import { h, btn } from '../dom.js'
import { mapOf } from '../maps.js'
import { mapArt } from './mapart.js'

const TIPS = [
  '드리프트를 길게 이어 갈수록 끝날 때 더 크게 가속합니다',
  '드리프트 버튼을 누른 채 반대로 꺾으면 차가 바로 반대쪽으로 넘어갑니다',
  '드리프트 중에 안쪽으로 끝까지 꺾으면 더 좁게 돌면서 속도가 줄어듭니다',
  '부스터가 가득 찼을 때 쓰면 가장 멀리 밀어 줍니다',
  '앞차 뒤에 붙으면 바람을 덜 받아 더 빨라집니다',
  '비가 오면 노면이 미끄러우니 조금 일찍 브레이크를 밟으세요',
  '코너에 들어가기 전에 속도를 줄이면 빠져나올 때 더 빠릅니다',
]
let tip = Math.floor(Math.random() * TIPS.length)

/** Full-screen wait for a map. opts: map, back, retry, party (a race with others is about to start or has started). */
export function loading(app, { map, back, retry, party }) {
  const m = mapOf(map), pct = h('span', null, '0%'), bar = h('i.load-bar', { role: 'progressbar', 'aria-label': '불러오는 중', 'aria-valuemin': '0', 'aria-valuemax': '100' })
  const say = h('span', null, party ? '맵을 마저 불러오고 바로 합류합니다' : '맵을 불러오고 있습니다'), foot = h('div.btns', null, btn(party ? '이번 경주 빠지기' : '취소', back, { cls: 'ghost' }))
  tip = (tip + 1) % TIPS.length
  return {
    el: h('section.screen.loading', { style: { '--accent': m.accent } }, mapArt(map),
      h('div.load-b', null,
        h('p.map-sub', { style: { color: m.accent } }, m.subtitle), h('h1', null, m.name), h('p.tip', null, TIPS[tip]),
        h('div.load-l', { role: 'status' }, say, pct), bar, foot)),
    back,
    progress(p) {
      const v = Math.min(1, Math.max(0, p || 0)), n = Math.round(v * 100)
      bar.style.setProperty('--p', v)
      bar.setAttribute('aria-valuenow', n)
      pct.textContent = n + '%'
    },
    fail() {
      say.textContent = '맵을 불러오지 못했습니다. 인터넷 연결을 확인해 주세요'
      pct.textContent = ''
      foot.replaceChildren(btn(party ? '이번 경주 빠지기' : '뒤로', back, { cls: 'ghost' }), btn('다시 시도', retry, { cls: 'primary' }))
    },
  }
}
