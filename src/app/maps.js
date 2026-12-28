// Every map, in menu order. Also read by the server (records and leaderboards are kept per map id).
export const MAPS = [
  { id: 'la', name: '로스앤젤레스', subtitle: 'Hollywood', desc: '노을 진 할리우드 거리를 달립니다', accent: '#ff7a3d' },
  { id: 'seoul', name: '서울', subtitle: 'Seoul', desc: '해 질 녘 한강 다리와 도심을 달립니다', accent: '#7fa8ff' },
  { id: 'tokyo', name: '도쿄', subtitle: 'Tokyo', desc: '네온 가득한 밤거리와 도쿄만을 달립니다', accent: '#ff5fa2' },
  { id: 'london', name: '런던', subtitle: 'London', desc: '템스강을 따라 옛 도심을 달립니다', accent: '#d9b26a' },
]
// Raise this when a circuit changes shape: pages with different circuits then never meet in one room.
export const CIRCUITS = 2
export const MAP_IDS = MAPS.map(m => m.id)
export const FIRST_MAP = MAP_IDS[0] // records from before there were several maps belong here
export const mapOf = id => MAPS.find(m => m.id === id) || MAPS[0]
export const mapId = v => (MAP_IDS.includes(v) ? v : FIRST_MAP)
