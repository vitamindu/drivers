import { h, icon, btn, row, segment, slider, toggle } from '../dom.js'
import { fsButton, fsAvailable } from '../overlay.js'
import { settings as s, saveSettings, resetSettings, audioLevels } from '../settings.js'

export function settings(app, { from = 'hub' } = {}) {
  const back = () => app.show(from)
  const pct = { fmt: v => v + '%' }
  const set = (k, v) => { s[k] = v; saveSettings() }
  const sound = (k, label) => row(label, slider('vol-' + k, s[k], v => { set(k, v); app.engine.setAudio(audioLevels()) }, { ...pct, label }))
  const touch = h('div.group'), keys = h('dl.keys', null,
    [['방향키, W A S D', '조향과 가속, 브레이크'], ['Space', '부스터'], ['Shift', '드리프트'], ['C', '시점 변경'], ['R', '코스 복귀'], ['F', '전체 화면'], ['Esc', '일시정지']].map(([k, v]) => [h('dt', null, k), h('dd', null, v)]))
  const hint = h('p.hint')
  const scheme = () => {
    touch.classList.toggle('off', s.scheme === 'keys'); touch.inert = s.scheme === 'keys'
    hint.textContent = { buttons: '왼쪽 화살표로 조향하고 오른쪽 버튼으로 드리프트와 부스터를 씁니다.', drag: '화면을 누른 채 좌우로 밀어 섬세하게 조향합니다.', keys: '터치 버튼을 숨깁니다. 키보드와 게임패드는 언제나 쓸 수 있습니다.' }[s.scheme]
  }
  touch.append(
    row('버튼 크기', slider('size', s.size, v => set('size', v), { ...pct, min: 80, max: 130, label: '버튼 크기' })),
    row('좌우 바꾸기', toggle('swap', s.swap, v => set('swap', v), '좌우 바꾸기'), '조향을 오른손으로 옮깁니다'))
  scheme()
  return {
    el: h('section.screen.sheet', null,
      h('header', null, h('button.ibtn', { 'aria-label': '뒤로', onclick: back }, icon('back')), h('h2', null, '설정'),
        btn('기본값으로', () => { resetSettings(); app.applySettings(); app.show('settings', { from }) }, { cls: 'ghost end' })),
      h('div.cols', null,
        h('div.col', null,
          h('h3', null, '화면'),
          fsAvailable() && row('전체 화면', fsButton('btn', { text: true })),
          row('그래픽 품질', segment('그래픽 품질', [['auto', '자동'], ['low', '낮음'], ['medium', '중간'], ['high', '높음'], ['ultra', '최고']], s.quality, v => { set('quality', v); app.engine.setQuality(v) }), '자동은 기기 성능에 맞춰 조절합니다'),
          h('h3', null, '소리'),
          sound('master', '전체'), sound('engine', '엔진음'), sound('sfx', '효과음'),
          h('h3', null, '키보드'), keys),
        h('div.col', null,
          h('h3', null, '조작'),
          row('조작 방식', segment('조작 방식', [['buttons', '버튼'], ['drag', '밀어서 조향'], ['keys', '키보드·패드']], s.scheme, v => { set('scheme', v); scheme() })),
          hint,
          row('자동 가속', toggle('auto', s.autoAccel, v => set('autoAccel', v), '자동 가속'), '브레이크를 밟지 않는 동안 계속 가속합니다'),
          row('조향 감도', slider('sens', s.sensitivity, v => set('sensitivity', v), { ...pct, label: '조향 감도' })),
          row('조향 보조', slider('assist', s.assist, v => set('assist', v), { ...pct, label: '조향 보조' }), '코너에서 차가 라인을 잡도록 돕습니다. 다음 레이스부터 적용됩니다'),
          touch))),
    back,
  }
}
