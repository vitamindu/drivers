// localStorage that never throws; falls back to memory (sandboxed frames may deny storage).
const mem = new Map()
const PREFIX = 'drivers.'
export let persistent = true
try {
  localStorage.setItem(PREFIX + 'probe', '1')
  localStorage.removeItem(PREFIX + 'probe')
} catch { persistent = false }

export function read(key) {
  let raw = mem.get(key)
  if (raw === undefined && persistent) try { raw = localStorage.getItem(PREFIX + key) } catch { /* memory only */ }
  if (raw == null) return null
  try { return JSON.parse(raw) } catch { return null }
}
export function write(key, value) {
  const raw = JSON.stringify(value)
  mem.set(key, raw)
  if (persistent) try { localStorage.setItem(PREFIX + key, raw) } catch { /* memory only */ }
}
export function remove(key) {
  mem.delete(key)
  if (persistent) try { localStorage.removeItem(PREFIX + key) } catch { /* memory only */ }
}
/** Everything held in memory, for the hot-reload snapshot when storage is denied. */
export const dump = () => Object.fromEntries(mem)
export const restore = o => { for (const [k, v] of Object.entries(o || {})) if (typeof v === 'string' && !mem.has(k)) mem.set(k, v) }

export const uid = () => Array.from(crypto.getRandomValues(new Uint8Array(9)), b => b.toString(36).padStart(2, '0')).join('').slice(0, 14)
