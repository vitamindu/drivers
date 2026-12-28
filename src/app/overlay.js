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
    el.addEventListener('close', () => { el.remove(); resolve(value) })
    el.addEventListener('click', e => { if (dismiss && e.target === el) el.close() })
    document.body.append(el)
    el.showModal()
  })
}
export const dialogOpen = () => !!document.querySelector('dialog[open]')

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
