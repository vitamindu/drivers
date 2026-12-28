import { h, num, segment } from '../dom.js'
import { PAINTS, UPGRADES, UPGRADE_COST, MAX_LEVEL, credits, paintOf } from '../profile.js'
import { panel } from './panel.js'

let tab = 'paint'

export function garage(app) {
  const { auth, engine } = app
  const body = h('div.stack')
  const cr = h('b.cr')
  const draw = () => {
    const p = auth.profile
    if (!p) return
    cr.textContent = num(credits(p))
    body.replaceChildren(tab === 'paint' ? paints(p) : upgrades(p))
  }
  function paints(p) {
    const name = h('b', null, PAINTS.find(x => x.id === p.paint).name)
    const list = PAINTS.map(x => h('button.swatch', {
      role: 'radio', 'aria-checked': String(x.id === p.paint), 'aria-label': x.name,
      style: { '--c': x.color, '--shine': x.rough > 0.5 ? 0.12 : 0.6 },
      onclick: () => {
        if (auth.profile.paint === x.id) return
        auth.profile.paint = x.id
        engine.setPaint(paintOf(auth.profile))
        name.textContent = x.name
        list.forEach((s, i) => s.setAttribute('aria-checked', String(PAINTS[i] === x)))
        auth.save()
      },
    }))
    return h('div', null, h('p.pick', null, name), h('div.swatches', { role: 'radiogroup', 'aria-label': '차체 색상' }, list),
      h('p.hint', null, '모든 색상은 무료입니다. 차를 좌우로 끌면 돌려 볼 수 있어요.'))
  }
  function upgrades(p) {
    return h('ul.ups', null, UPGRADES.map(u => {
      const lv = p.upgrades[u.id], cost = UPGRADE_COST[lv], full = lv >= MAX_LEVEL, short = !full && credits(p) < cost
      return h('li', null,
        h('div.up-h', null, h('b', null, u.name), h('span', null, full ? '최고 단계' : `${lv}단계`)),
        h('p', null, u.desc),
        h('div.pips', { 'aria-hidden': 'true' }, Array.from({ length: MAX_LEVEL }, (_, i) => h('i', { class: i < lv ? 'on' : '' }))),
        !full && h('button.btn.buy', { disabled: short, 'aria-label': `${u.name} ${lv + 1}단계 구매, ${num(cost)} 크레딧`, onclick: () => {
          const q = auth.profile
          if (q.upgrades[u.id] !== lv || credits(q) < cost) return draw()
          q.upgrades[u.id] = lv + 1
          auth.save()
          draw()
        } }, h('span', null, `${num(cost)} 크레딧`), short && h('small', null, `${num(cost - credits(p))} 부족`)))
    }))
  }
  draw()
  let seen = JSON.stringify([auth.profile.upgrades, credits(auth.profile)])
  return panel(app, '차고', [
    segment('차고 메뉴', [['paint', '도색'], ['up', '업그레이드']], tab, v => { tab = v; draw() }), body,
  ], {
    extra: h('div.credits', null, cr, h('span', null, '크레딧')),
    scene: h('div.car', null, h('h1', null, 'VANTIR R1')),
    // Redraw only when another device changed something shown here.
    update: () => {
      const now = auth.profile && JSON.stringify([auth.profile.upgrades, credits(auth.profile)])
      if (now && now !== seen) { seen = now; draw() }
    },
  })
}
