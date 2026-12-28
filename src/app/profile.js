// Save data: schema, migration, merge, economy. Pure functions, no I/O.
//
// Credits are never stored as a balance. They are START + everything earned - the price of the
// owned upgrades, with earnings kept per device and only ever growing. Two copies of a save (two
// devices, or a guest and an account) therefore merge without losing or duplicating anything.

import { MAP_IDS, FIRST_MAP } from './maps.js'

export const SCHEMA = 4
export const START_CREDITS = 1000
export const MAX_LEVEL = 5
export const UPGRADE_COST = [600, 1200, 2200, 3600, 5500]
export const UPGRADES = [
  { id: 'engine', name: '엔진', desc: '최고 속도와 가속력을 높입니다' },
  { id: 'handling', name: '핸들링', desc: '코너 접지력과 조향 반응을 높입니다' },
  { id: 'nitro', name: '부스터', desc: '출력과 충전 속도를 높입니다' },
]
export const PAINTS = [
  { id: 'corsa', name: '볼카노 레드', color: '#b3140f', metal: 0.55, rough: 0.24 },
  { id: 'ember', name: '선셋 오렌지', color: '#d9480f', metal: 0.5, rough: 0.26 },
  { id: 'sole', name: '솔레 옐로', color: '#e5a50a', metal: 0.2, rough: 0.2 },
  { id: 'pearl', name: '펄 화이트', color: '#e9e6df', metal: 0.25, rough: 0.22 },
  { id: 'silver', name: '리퀴드 실버', color: '#a9adb0', metal: 0.95, rough: 0.22 },
  { id: 'graphite', name: '그래파이트', color: '#3b3f42', metal: 0.85, rough: 0.3 },
  { id: 'nero', name: '네로 블랙', color: '#0b0c0d', metal: 0.4, rough: 0.12 },
  { id: 'costa', name: '코스타 블루', color: '#0f4c81', metal: 0.7, rough: 0.24 },
  { id: 'laguna', name: '라구나 틸', color: '#0e6b6b', metal: 0.7, rough: 0.25 },
  { id: 'pine', name: '파인 그린', color: '#15402b', metal: 0.65, rough: 0.26 },
  { id: 'bronze', name: '브론즈', color: '#7a5230', metal: 0.9, rough: 0.32 },
  { id: 'mattgrey', name: '무광 그레이', color: '#6d7072', metal: 0.3, rough: 0.7 },
]
export const paintOf = p => {
  const { color, metal, rough } = PAINTS.find(x => x.id === p.paint) || PAINTS[0]
  return { color, metal, rough }
}

export const LAPS = [1, 2, 3, 4, 5]
export const DIFFICULTY = [[0.2, '초급'], [0.45, '중급'], [0.7, '고급'], [0.95, '전문가']]

const COUNTERS = ['earned', 'races', 'wins', 'podiums']
const MIN_LAP = 5000, MAX_TIME = 3600000

const TIMES = ['lap', 'r1', 'r2', 'r3', 'r4', 'r5']
const noRecords = () => ({ lap: null, r1: null, r2: null, r3: null, r4: null, r5: null, drift: 0, speed: 0 })
export const recordsOf = (p, map) => p.records[map] || noRecords()

export const blank = () => ({
  v: SCHEMA, nickname: '', createdAt: Date.now(), updatedAt: Date.now(),
  counters: {}, upgrades: { engine: 0, handling: 0, nitro: 0 }, paint: PAINTS[0].id,
  records: Object.fromEntries(MAP_IDS.map(id => [id, noRecords()])),
  board: true,
})

// Each entry lifts a save from that version to the next.
const MIGRATIONS = {
  // v1 kept a plain credit balance and a flat best lap.
  1: s => ({
    ...s, v: 2,
    counters: { v1: { earned: Math.max(0, (+s.credits || 0) - START_CREDITS + spentOn(s.upgrades || {})), races: +s.races || 0, wins: +s.wins || 0, podiums: 0 } },
    records: { lap: s.bestLap ?? null },
  }),
  // v2 had a single map.
  2: s => ({ ...s, v: 3, records: { [FIRST_MAP]: s.records || {} } }),
  // v4: every circuit was laid out anew, so times from the old ones mean nothing.
  3: s => ({ ...s, v: 4, records: {} }),
}

/** Any stored value -> a valid current save, or null. Throws 'newer' for a save from a later version. */
export function load(raw) {
  if (!raw || typeof raw !== 'object') return null
  let s = structuredClone(raw)
  s.v = Number.isInteger(s.v) ? s.v : 1
  if (s.v > SCHEMA) throw new Error('newer')
  while (s.v < SCHEMA) s = MIGRATIONS[s.v](s)
  return sanitize(s)
}

const count = v => (Number.isFinite(v) && v > 0 ? Math.min(Math.floor(v), 1e9) : 0)
export const validTime = v => (Number.isFinite(v) && v >= MIN_LAP && v <= MAX_TIME ? Math.round(v) : null)

function sanitize(s) {
  const b = blank()
  b.nickname = checkNickname(s.nickname).value || ''
  b.createdAt = count(s.createdAt) ? s.createdAt : b.createdAt
  b.updatedAt = Number.isFinite(s.updatedAt) ? s.updatedAt : 0
  for (const [dev, c] of Object.entries(s.counters || {}))
    if (c && typeof c === 'object') b.counters[dev] = Object.fromEntries(COUNTERS.map(k => [k, count(c[k])]))
  for (const u of UPGRADES) b.upgrades[u.id] = Math.min(MAX_LEVEL, count(s.upgrades?.[u.id]))
  if (PAINTS.some(p => p.id === s.paint)) b.paint = s.paint
  // Maps this version does not know yet are kept: another device may be ahead.
  for (const map of new Set([...MAP_IDS, ...Object.keys(s.records || {}).filter(k => /^[a-z]{2,16}$/.test(k)).slice(0, 30)])) {
    const r = s.records?.[map], o = b.records[map] = noRecords()
    for (const k of TIMES) o[k] = validTime(r?.[k])
    o.drift = count(r?.drift)
    o.speed = Math.min(999, count(r?.speed))
  }
  b.board = s.board !== false
  return b
}

const best = (a, b) => (a == null ? b : b == null ? a : Math.min(a, b))

/** Combine two saves. Order does not matter; merging twice changes nothing. */
export function merge(a, b) {
  const [old, now] = a.updatedAt <= b.updatedAt ? [a, b] : [b, a]
  const out = { ...now, nickname: now.nickname || old.nickname, createdAt: Math.min(a.createdAt, b.createdAt), counters: {}, upgrades: {}, records: {} }
  for (const dev of new Set([...Object.keys(a.counters), ...Object.keys(b.counters)]).values())
    out.counters[dev] = Object.fromEntries(COUNTERS.map(k => [k, Math.max(a.counters[dev]?.[k] || 0, b.counters[dev]?.[k] || 0)]))
  for (const u of UPGRADES) out.upgrades[u.id] = Math.max(a.upgrades[u.id], b.upgrades[u.id])
  for (const map of new Set([...Object.keys(a.records), ...Object.keys(b.records)])) {
    const x = recordsOf(a, map), y = recordsOf(b, map)
    out.records[map] = Object.fromEntries(Object.keys(x).map(k => [k, k === 'drift' || k === 'speed' ? Math.max(x[k], y[k]) : best(x[k], y[k])]))
  }
  return out
}

/** Key-order independent comparison. */
export const same = (a, b) => canon(a) === canon(b)
const canon = v => (v && typeof v === 'object' && !Array.isArray(v)
  ? '{' + Object.keys(v).sort().map(k => k + ':' + canon(v[k])).join() + '}' : JSON.stringify(v))

export const total = (p, key) => Object.values(p.counters).reduce((n, c) => n + (c[key] || 0), 0)
function spentOn(up) {
  let n = 0
  for (const u of UPGRADES) for (let i = 0; i < Math.min(MAX_LEVEL, +up[u.id] || 0); i++) n += UPGRADE_COST[i]
  return n
}
export const credits = p => Math.max(0, START_CREDITS + total(p, 'earned') - spentOn(p.upgrades))
export const hasProgress = p => total(p, 'races') > 0 || spentOn(p.upgrades) > 0

export function bump(p, dev, delta) {
  const c = p.counters[dev] ||= Object.fromEntries(COUNTERS.map(k => [k, 0]))
  for (const [k, v] of Object.entries(delta)) c[k] = (c[k] || 0) + v
}

/** What a finished race pays. Returns labelled lines so the results screen can show the sum. */
export function reward(result, cfg, newBestLap) {
  const laps = Math.max(1, result.laps || cfg.laps)
  const lines = []
  if (cfg.mode === 'race') {
    const beaten = Math.max(0, (result.racers || 1) - (result.position || 1))
    lines.push(['완주', laps * 100])
    if (beaten) lines.push([`${result.position}위 보너스`, Math.round(laps * beaten * 60 * (0.7 + cfg.difficulty * 0.8) / 10) * 10])
  } else lines.push(['완주', laps * 140])
  const drift = Math.min(laps * 200, Math.floor((result.driftScore || 0) / 50) * 5)
  if (drift) lines.push(['드리프트', drift])
  if (newBestLap) lines.push(['최고 랩 경신', 300])
  return { lines, sum: lines.reduce((n, l) => n + l[1], 0) }
}

/** Fold a finish event into the save. Returns what is new for the results screen. */
export function applyResult(p, dev, result, cfg) {
  const lap = validTime(result.bestLapMs), time = validTime(result.timeMs), rec = p.records[cfg.map] ||= noRecords()
  const raceKey = 'r' + (result.laps || cfg.laps)
  const newLap = lap != null && (rec.lap == null || lap < rec.lap)
  const newRace = time != null && raceKey in rec && (rec[raceKey] == null || time < rec[raceKey])
  const pay = reward(result, cfg, newLap)
  if (newLap) rec.lap = lap
  if (newRace) rec[raceKey] = time
  rec.drift = Math.max(rec.drift, count(result.driftScore))
  rec.speed = Math.max(rec.speed, Math.min(999, count(result.topSpeed)))
  const contest = cfg.mode === 'race' && result.racers > 1
  bump(p, dev, { earned: pay.sum, races: 1, wins: +(contest && result.position === 1), podiums: +(contest && result.position <= 3) })
  return { ...pay, newLap, newRace }
}

export function checkNickname(raw) {
  const value = String(raw ?? '').normalize('NFC').replace(/\s+/g, ' ').trim()
  const n = [...value].length
  if (n < 2) return { error: '두 글자 이상 입력해 주세요' }
  if (n > 12) return { error: '열두 글자까지 쓸 수 있어요' }
  if (!/^[\p{L}\p{N} _.-]+$/u.test(value)) return { error: '글자, 숫자, 띄어쓰기와 - _ . 만 쓸 수 있어요' }
  if (!/[\p{L}\p{N}]/u.test(value)) return { error: '글자나 숫자를 넣어 주세요' }
  return { value }
}
