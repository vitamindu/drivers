// In-page dialogs and toasts (the hosting frame refuses alert/confirm/prompt).
import { h, btn } from './dom.js'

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
/** Must run directly in a click handler. */
export async function toggleFullscreen() {
  try {
    if (document.fullscreenElement || document.webkitFullscreenElement) await (document.exitFullscreen || document.webkitExitFullscreen).call(document)
    else {
      const ask = root.requestFullscreen || root.webkitRequestFullscreen
      if (!ask) throw 0
      await ask.call(root, { navigationUI: 'hide' })
      await screen.orientation?.lock?.('landscape').catch(() => {})
    }
  } catch { toast('이 화면에서는 전체 화면을 쓸 수 없습니다') }
}
