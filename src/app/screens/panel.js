import { h, icon } from '../dom.js'

/** A docked side panel; the car stays visible in the rest of the screen. */
export function panel(app, title, body, { extra, scene, foot, update, back = () => app.show('hub'), wide } = {}) {
  return {
    el: h('section.screen.with-panel', { class: wide ? 'wide' : '' },
      scene && h('div.scene-label', null, scene),
      h('div.panel', null,
        h('header', null, h('button.ibtn', { 'aria-label': '뒤로', onclick: back }, icon('back')), h('h2', null, title), extra),
        h('div.panel-b', null, body),
        foot && h('footer', null, foot))),
    back, update, shift: true,
  }
}

/** Closed track outline as an inline picture. */
export function trackArt(map) {
  const NS = 'http://www.w3.org/2000/svg'
  const svg = document.createElementNS(NS, 'svg')
  svg.setAttribute('viewBox', '-6 -6 112 112'); svg.setAttribute('class', 'track'); svg.setAttribute('aria-hidden', 'true')
  const pts = (map || []).map(([x, y]) => `${(x * 100).toFixed(1)},${(y * 100).toFixed(1)}`).join(' ')
  if (pts) for (const [w, c] of [[5, 'road'], [1.2, 'line']]) {
    const p = document.createElementNS(NS, 'polygon')
    p.setAttribute('points', pts); p.setAttribute('class', c); p.setAttribute('stroke-width', w)
    svg.append(p)
  }
  return svg
}
