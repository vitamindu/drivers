// In-page dialogs and toasts (the hosting frame refuses alert/confirm/prompt).
import { h, btn, icon } from './dom.js'

/** Resolves the chosen action's value; null when dismissed. */
export function dialog({ title, body, actions, dismiss = true }) {
  return new Promise(resolve => {
    let value = null
    const el = h('dialog.dlg', { 'aria-label': title },
      h('h2', null, title),
      body && (typeof body === 'string' ? h('p', null, body) : body),
      h('div.dlg-a', null, actions.map(([label, v, cls]) => btn(label, () => { value = v; el.close() }, { cls }))))
    el.addEventListener('cancel', e => { if (!dismiss) e.preventDefault() })
    el.addEventListener('close', () => { if (cards && el.contains(cards)) document.body.append(cards); el.remove(); resolve(value) })
    el.addEventListener('click', e => { if (dismiss && e.target === el) el.close() })
    document.body.append(el)
    if (cards) el.append(cards) // stays usable above a modal dialog
    el.showModal()
  })
}
export const dialogOpen = () => !!document.querySelector('dialog[open]')

let cards
/** A small notice at the top that does not interrupt: {close}. `left` ms until it goes away by itself. */
export function card({ title, text, actions, left, onclose }) {
  if (!cards) document.body.append(cards = h('div.cards', { 'aria-live': 'polite' }))
  const open = document.querySelector('dialog[open]')
  if (open && !open.contains(cards)) open.append(cards)
  const close = () => { clearTimeout(timer); el.remove() }
  const el = h('section.card', { 'aria-label': title }, h('b', null, title), text && h('p', null, text),
    h('div.btns', null, actions.map(([label, f, cls]) => btn(label, () => { close(); f?.() }, { cls }))),
    h('i', { style: { 'animation-duration': left + 'ms' } }))
  const timer = setTimeout(() => { close(); onclose?.() }, left)
  cards.append(el)
  return { close }
}

let host
export function toast(text) {
  host ||= document.body.appendChild(h('div.toasts', { role: 'status' }))
  host.replaceChildren(h('div.toast', null, text))
  const el = host.firstChild
  setTimeout(() => el.remove(), 3200)
}

const root = document.documentElement
export const fsAvailable = () => !!(document.fullscreenEnabled || document.webkitFullscreenEnabled)
const isFull = () => !!(document.fullscreenElement || document.webkitFullscreenElement)
/** Must run directly in a click or key handler. */
export async function toggleFullscreen() {
  try {
    if (isFull()) await (document.exitFullscreen || document.webkitExitFullscreen).call(document)
    else {
      const ask = root.requestFullscreen || root.webkitRequestFullscreen
      if (!ask) throw 0
      await ask.call(root, { navigationUI: 'hide' })
      await screen.orientation?.lock?.('landscape').catch(() => {})
    }
  } catch { toast('이 화면에서는 전체 화면을 쓸 수 없습니다') }
}

/** A button that switches full screen and always shows the current state; nothing where the browser has none (iPhone). */
export function fsButton(cls, { text } = {}) {
  if (!fsAvailable()) return null
  const el = h('button.fs', { class: cls, onclick: toggleFullscreen }, icon('full', text ? 20 : 22), icon('unfull', text ? 20 : 22), text && h('span'))
  paint(el)
  return el
}
function paint(el) {
  const on = isFull(), name = on ? '전체 화면 끄기' : '전체 화면', text = el.querySelector('span')
  el.classList.toggle('on', on)
  if (text) text.textContent = on ? name : name + ' 켜기'
  else el.setAttribute('aria-label', name)
}
// Also left with Esc, a swipe or the back button, so the state comes from the browser and not from our clicks.
for (const t of ['fullscreenchange', 'webkitfullscreenchange']) document.addEventListener(t, () => document.querySelectorAll('.fs').forEach(paint))
addEventListener('keydown', e => {
  if (e.code !== 'KeyF' || e.repeat || e.ctrlKey || e.metaKey || e.altKey || !fsAvailable() || dialogOpen() || e.target.closest?.('input:not([type=range])')) return
  e.preventDefault()
  toggleFullscreen()
})
