import { h, icon } from '../dom.js'
import { MAPS, MAP_IDS, mapOf } from '../maps.js'
import * as store from '../store.js'

// ---- outline and length of maps this device has loaded before: {km, line}
const known = id => (MAP_IDS.includes(id) && store.read('track.' + id)) || null
export function rememberTrack(id, t) {
  if (!t?.map?.length || !MAP_IDS.includes(id)) return
  const step = Math.ceil(t.map.length / 160)
  store.write('track.' + id, { km: +t.lengthKm || 0, line: t.map.filter((_, i) => i % step === 0).map(([x, y]) => [+x.toFixed(3), +y.toFixed(3)]) })
}
export const trackLine = id => known(id)?.line || []
export const trackKm = id => (known(id)?.km ? known(id).km.toFixed(1) + ' km' : '')

// ---- a drawn skyline per map, shown until (or instead of) its picture
const SKY = {
  la: ['#2b2f4a', '#b4532f 60%', '#ffb768'], seoul: ['#16213f', '#4d5a94 62%', '#e6a58e'],
  tokyo: ['#0b0c22', '#2a1a4a 60%', '#8a2f73'], london: ['#46586a', '#93a0a6 60%', '#e6d3ac'],
}
const NEAR = { la: '#1c1418', seoul: '#0d1428', tokyo: '#080818', london: '#1d262d' }
const FAR = { la: '#5a3335', seoul: '#2a3764', tokyo: '#1e1740', london: '#586873' }
const LIT = { la: '#ffcf8a', seoul: '#ffd9a0', tokyo: '#ff8fd0', london: '#f2dfb0' }
function blocks(seed, n, lo, hi, base, lit) {
  let r = seed, x = -10, out = '', win = ''
  const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647
  for (let i = 0; i < n; i++) {
    const w = 820 / n * (0.7 + rnd() * 0.6), t = lo + rnd() * (hi - lo)
    out += `M${x.toFixed(0)} 450V${(base - t).toFixed(0)}h${(w - 3).toFixed(0)}V450z`
    if (lit) for (let y = base - t + 10; y < 440; y += 13) for (let a = x + 7; a < x + w - 9; a += 11) if (rnd() < 0.34) win += `M${a.toFixed(0)} ${y.toFixed(0)}h5v6h-5z`
    x += w
  }
  return [out, win]
}
const palm = (x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-2 0Q3-60-1-112" stroke-width="6" fill="none" stroke="currentColor"/>${[-160, -125, -90, -55, -20, 15, 165].map(a => `<path d="M0 0Q24-15 52 5Q24-5 0 0z" transform="translate(-1 -112) rotate(${a})" fill="currentColor"/>`).join('')}</g>`
const MARK = {
  la: c => `<path fill="${FAR.la}" d="M0 330Q90 230 210 262T430 205T640 250T800 215V450H0z"/><text x="330" y="246" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="30" letter-spacing="5" fill="#fff4e2">HOLLYWOOD</text><g color="${c}">${palm(90, 420, 1.5)}${palm(170, 430, 1.1)}${palm(690, 425, 1.7)}${palm(760, 430, 1.2)}</g>`,
  seoul: c => `<path fill="${FAR.seoul}" d="M0 360Q120 270 260 300T420 215T590 300T800 285V450H0z"/><path fill="${c}" d="M414 225l4-62h-7v-12h7l2-70 2 70h7v12h-7l4 62z"/><path fill="${c}" d="M640 450L654 130q8-22 16 0L684 450z"/><path d="M0 418Q200 380 400 418T800 418" stroke="${LIT.seoul}" stroke-width="3" fill="none"/>`,
  tokyo: () => '<path d="M560 450Q590 300 597 160L600 90l3 70Q610 300 640 450M572 390h56M582 330h36M589 250h22M578 390l40-60M622 390l-40-60" fill="none" stroke="#ff6a3d" stroke-width="5"/><path d="M200 450l8-250 4-90 4 90 8 250z" fill="#4a5fb0"/>',
  london: c => `<path fill="${c}" d="M180 450V200h-4v-14h6l16-46 16 46h6v14h-4V450z"/><circle cx="198" cy="222" r="11" fill="${LIT.london}"/><circle cx="560" cy="300" r="92" fill="none" stroke="#e9eef0" stroke-width="5"/><path d="M560 300l-40 150M560 300l40 150M468 300h184M560 208v184M495 235l130 130M625 235L495 365" stroke="#e9eef0" stroke-width="2" fill="none"/><path fill="${c}" d="M400 450l18-290 18 290z"/>`,
}
const drawn = {}
function skyline(id) {
  if (!drawn[id]) {
    const seed = 7 + MAP_IDS.indexOf(id) * 131, [far] = blocks(seed, 26, 40, id === 'tokyo' ? 200 : 120, 400), [near, win] = blocks(seed + 5, 15, 30, id === 'tokyo' ? 130 : 80, 420, true)
    drawn[id] = `<svg viewBox="0 0 800 450" preserveAspectRatio="xMidYMax slice" aria-hidden="true">${id === 'la' ? '' : `<path d="${far}" fill="${FAR[id]}"/>`}${MARK[id](NEAR[id])}<path d="${near}" fill="${NEAR[id]}"/><path d="${win}" fill="${LIT[id]}" opacity=".7"/></svg>`
  }
  const t = document.createElement('template')
  t.innerHTML = drawn[id]
  return t.content.firstChild
}
export const picture = id => new URL(`./assets/maps/${mapOf(id).id}/thumb.webp`, document.baseURI).href
const missing = new Set()
/** Picture of a map, filling its box. */
export function mapArt(id, cls = '') {
  id = mapOf(id).id
  const el = h('div.art', { class: cls, style: { '--sky': `linear-gradient(${SKY[id]})` } }, skyline(id))
  if (!missing.has(id)) {
    const img = h('img', { alt: '', draggable: 'false', onload: () => img.classList.add('on'), onerror: () => { missing.add(id); img.remove() } })
    img.src = picture(id)
    if (img.complete && img.naturalWidth) img.classList.add('on')
    el.append(img)
  }
  return el
}

/** One card per map. */
export function mapPicker(value, onpick) {
  const items = MAPS.map(m => h('button.mapcard', { role: 'radio', 'aria-checked': String(m.id === value), 'aria-label': m.name, style: { '--accent': m.accent }, onclick: () => {
    items.forEach((b, i) => b.setAttribute('aria-checked', String(MAPS[i] === m)))
    onpick(m.id)
  } }, mapArt(m.id), h('span', null, m.name), icon('check', 18)))
  return h('div.maps', { role: 'radiogroup', 'aria-label': '맵' }, items)
}

/** The part of a setup screen left of the panel: the chosen map, large, and the cards when it can be changed. */
export function mapStage(app, value, { onpick, info } = {}) {
  const art = h('div.stage-art'), sub = h('p.map-sub'), name = h('h1'), desc = h('p'), more = h('div.map-more'), bar = h('div.map-load', { hidden: true }, h('span'), h('i'))
  const el = h('div.stage', null, art, h('div.stage-b', null, h('div.map-head', null, h('div', null, sub, name, desc, more), bar), onpick && mapPicker(value, onpick)))
  let shown = null
  const set = id => {
    const m = mapOf(id), real = app.engine.map === m.id // the car stands there already: no picture needed
    if (shown !== m.id) {
      shown = m.id
      sub.textContent = m.subtitle; name.textContent = m.name; desc.textContent = m.desc
      sub.style.color = m.accent
      art.replaceChildren(mapArt(m.id))
    }
    art.classList.toggle('off', real)
    more.replaceChildren(...[trackKm(m.id), ...(info?.(m.id) || [])].filter(Boolean).map(t => h('span', null, t)))
  }
  const progress = (p, text = '맵 받는 중') => {
    bar.hidden = p == null
    if (p == null) return
    bar.firstChild.textContent = `${text} ${Math.round(p * 100)}%`
    bar.lastChild.style.setProperty('--p', p)
  }
  set(value)
  return { el, set, progress }
}
