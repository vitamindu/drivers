// Tiny DOM helpers. Text always goes through text nodes, never markup.

export function h(tag, props, ...kids) {
  const [name, ...cls] = tag.split('.')
  const el = document.createElement(name || 'div')
  if (cls.length) el.className = cls.join(' ')
  if (name === 'button') el.type = 'button'
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v)
    else if (k === 'class') el.className += ' ' + v
    else if (k === 'style') for (const [p, x] of Object.entries(v)) el.style.setProperty(p, x)
    else if (k in el && typeof v !== 'string') el[k] = v
    else el.setAttribute(k, v === true ? '' : v)
  }
  add(el, kids)
  return el
}

export function add(el, kids) {
  for (const k of [kids].flat(9)) if (k != null && k !== false) el.append(k)
  return el
}

const ICONS = {
  play: '<path d="M7 4.5v15l12-7.5z" fill="currentColor" stroke="none"/>',
  pause: '<path d="M8 5v14M16 5v14" stroke-width="3.2"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  garage: '<path d="M3 20V9.5L12 4l9 5.5V20M7 20v-7h10v7M7 16.5h10"/>',
  trophy: '<path d="M7 4h10v5.5a5 5 0 0 1-10 0zM7 6H4c0 3.2 1.200 4.700 3.300 5M17 6h3c0 3.200-1.200 4.700-3.300 5M12 14.500V18M8.500 20h7"/>',
  gear: '<path d="M4 7h9M18 7h2M4 17h2M11 17h9"/><circle cx="15.500" cy="7" r="2.500"/><circle cx="8.500" cy="17" r="2.500"/>',
  user: '<circle cx="12" cy="8" r="3.800"/><path d="M4.500 20c.8-4 3.800-6 7.500-6s6.700 2 7.500 6"/>',
  full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  unfull: '<path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/>',
  camera: '<path d="M4 8h3.500L9 5.500h6L16.500 8H20v11H4z"/><circle cx="12" cy="13" r="3.400"/>',
  reset: '<path d="M5 5v5h5"/><path d="M5.600 10A7.200 7.200 0 1 1 5 14"/>',
  left: '<path d="M15.500 4.500L7 12l8.500 7.500z" fill="currentColor"/>',
  right: '<path d="M8.500 4.500L17 12l-8.500 7.500z" fill="currentColor"/>',
  nitro: '<path d="M13.500 2.500c.6 4.200 5 5.600 5 11a6.500 6.500 0 0 1-13 0c0-2.600 1.300-4.300 2.900-5.600.1 2 .8 3 1.900 3.400-.4-3.800.8-6.800 3.200-8.800z" fill="currentColor" stroke="none"/>',
  drift: '<path d="M4 20c1-7 4.500-11 12-12M11 21c.8-4 3-6.500 8-7"/><path d="M13.500 4L17 8l-4 3.500"/>',
  brake: '<circle cx="12" cy="12" r="7"/><path d="M12 8.500v4M12 15.300v.2M3.500 7a10 10 0 0 0 0 10M20.500 7a10 10 0 0 1 0 10"/>',
  gas: '<path d="M8 20l1.500-16h5L16 20zM9.500 9h5M9 14h6"/>',
  versus: '<path d="M4 4l12 12M20 4L8 16M13.5 18.5l5-5M5.5 13.5l5 5M17 16l3.5 3.5M7 16l-3.500 3.500"/>',
  check: '<path d="M5 12.500l4.500 4.500L19 7.500"/>',
  spark: '<path d="M12 3v18M4.200 7.500l15.600 9M19.800 7.500l-15.600 9"/>',
  rotate: '<rect x="8" y="3" width="8" height="13" rx="1.500"/><path d="M4 14v3.500A2.500 2.500 0 0 0 6.500 20H18M15.500 17.500L18 20l-2.500 2.500"/>',
  friends: '<circle cx="9" cy="8.500" r="3.300"/><path d="M2.500 19.500c.7-3.600 3.200-5.400 6.500-5.400s5.800 1.800 6.500 5.400M15.500 5.400a3.300 3.300 0 0 1 0 6.200M17.500 14.600c2.200.7 3.600 2.300 4 4.900"/>',
  add: '<path d="M12 5v14M5 12h14"/>',
  more: '<path d="M5 12h.1M12 12h.1M19 12h.1" stroke-width="3"/>',
  link: '<path d="M10 14l4-4M8.500 11.500L6 14a3 3 0 0 0 4 4l2.500-2.500M11.500 8.500L14 6a3 3 0 0 1 4 4l-2.500 2.500"/>',
  cloud: '<path d="M7 18.500a4 4 0 0 1-.4-8A5.500 5.500 0 0 1 17.200 10 4.300 4.300 0 0 1 17 18.500z"/>',
}
export function icon(name, size = 22) {
  const t = document.createElement('template')
  t.innerHTML = `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true">${ICONS[name]}</svg>`
  return t.content.firstChild
}

export const btn = (label, onclick, { cls = '', ic, ...rest } = {}) =>
  h('button.btn', { class: cls, onclick, ...rest }, ic && icon(ic, 20), h('span', null, label))

/** Segmented single choice. */
export function segment(label, options, value, onchange) {
  const box = h('div.seg', { role: 'radiogroup', 'aria-label': label })
  const items = options.map(([v, text]) => {
    const b = h('button', { role: 'radio', 'aria-checked': String(v === value), onclick: () => {
      items.forEach(i => i.setAttribute('aria-checked', String(i === b)))
      onchange(v)
    } }, text)
    return b
  })
  box.append(...items)
  return box
}

export function slider(id, value, onchange, { min = 0, max = 100, step = 5, fmt = v => String(v), label } = {}) {
  const out = h('output', { for: id }, fmt(value))
  const paint = v => input.style.setProperty('--v', (v - min) / (max - min))
  const input = h('input', { type: 'range', id, min: String(min), max: String(max), step: String(step), 'aria-label': label, oninput: () => {
    const v = +input.value
    out.textContent = fmt(v); paint(v); onchange(v)
  } })
  input.value = value
  paint(value)
  return h('div.slider', null, input, out)
}

export const toggle = (id, on, onchange, label) => {
  const b = h('button.toggle', { id, role: 'switch', 'aria-checked': String(!!on), 'aria-label': label, onclick: () => {
    on = !on
    b.setAttribute('aria-checked', String(on))
    onchange(on)
  } }, h('i'))
  return b
}

export const row = (label, control, hint) =>
  h('div.row', null, h('div.row-l', null, h('span', null, label), hint && h('small', null, hint)), control)

// ---- formatting
export function fmtTime(ms) {
  if (ms == null || !isFinite(ms)) return '-:--.---'
  ms = Math.max(0, Math.round(ms))
  const m = Math.floor(ms / 60000), s = Math.floor(ms / 1000) % 60
  return `${m}:${String(s).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`
}
export const num = n => Math.round(n || 0).toLocaleString('ko-KR')
/** A figure with a small unit after it. */
export const unit = (n, u) => [String(n), h('span.u', null, u)]
