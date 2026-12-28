// Friends, requests, invitations and who is online, for a signed-in account (server/social.js).
// One socket per open page brings everything; actions are ordinary requests. Nothing here polls.
import { api } from './auth.js'

const PING = 30000, INVITE = 60000

export class Friends extends EventTarget {
  status = 'off' // off (guest) | connecting | on | lost | expired
  code = null
  friends = []; incoming = []; outgoing = []; blocked = []
  recent = []   // people raced against or partied with since the page opened: {c, n}
  invites = []  // {id, c, n, room, until}
  #sent = new Map(); #who = null; #ws = null; #tries = 0; #mine = ''

  constructor(auth) {
    super()
    this.auth = auth
    auth.addEventListener('change', () => this.#follow())
    // A sleeping tablet drops the connection without a word.
    document.addEventListener('visibilitychange', () => { if (!document.hidden && this.status === 'lost') { this.#tries = 0; this.#open() } })
    addEventListener('online', () => { if (this.status === 'lost') this.#open() })
  }
  #emit(type = 'change', detail) { this.dispatchEvent(new CustomEvent(type, { detail })) }

  // ---- connection
  #follow() {
    const who = this.auth.kind === 'account' && !this.auth.expired ? this.auth.id : null
    if (who === this.#who) return
    this.#who = who
    this.#close()
    this.code = null
    this.friends = []; this.incoming = []; this.outgoing = []; this.blocked = []; this.invites = []; this.recent = []
    this.#sent.clear()
    this.status = who ? 'connecting' : this.auth.expired ? 'expired' : 'off'
    if (who) this.#open()
    this.#emit()
  }
  #close() { clearTimeout(this.retry); clearInterval(this.beat); const ws = this.#ws; this.#ws = null; ws?.close() }
  #open() {
    this.#close()
    const ws = this.#ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/api/live`)
    let seen = Date.now()
    this.beat = setInterval(() => { if (Date.now() - seen > PING * 3) ws.close(); else if (ws.readyState === 1) ws.send('ping') }, PING)
    ws.onmessage = e => { if (ws !== this.#ws) return; seen = Date.now(); if (e.data !== 'pong') this.#take(JSON.parse(e.data)) }
    ws.onclose = e => {
      if (ws !== this.#ws) return
      this.#close()
      if (e.code === 4401) return this.auth.expire()
      if (this.status !== 'connecting' || this.#tries > 2 || e.code === 4001) { this.status = 'lost'; for (const f of this.friends) { f.s = 'off'; f.r = null } this.#emit() }
      // 4001: too many pages of this account; this one comes back when it is looked at again.
      if (e.code !== 4001) this.retry = setTimeout(() => this.#open(), Math.min(120000, 1000 * 2 ** this.#tries++) * (0.7 + Math.random() * 0.6))
    }
  }
  #take(m) {
    if (m.t === 'all') {
      if (this.status !== 'on') { this.#tries = 0; this.status = 'on'; if (this.#mine) this.#ws.send(this.#mine) }
      this.#lists(m)
    } else if (m.t === 'f') { const f = this.friends.find(f => f.c === m.c); if (f) { Object.assign(f, m); this.#sort() } }
    else if (m.t === 'inv') { this.#invited(m); this.#emit('invite') }
    else if (m.t === 'uninv') {
      const i = this.invites.find(i => i.id === m.id)
      if (i) { m.done ? this.drop(i.id) : i.until = 0; this.#emit('invite') }
    } else if (m.t === 'ans') { this.#sent.delete(m.c); this.#emit('say', m.yes ? `${m.n}님이 곧 들어옵니다` : `${m.n}님은 지금 참가하기 어렵습니다`) }
    else if (m.t === 'new') this.#emit('say', `${m.n}님이 친구 요청을 보냈습니다`)
    else if (m.t === 'yes') this.#emit('say', `${m.n}님과 친구가 되었습니다`)
    this.#emit()
  }
  #lists(m) {
    this.code = m.me
    this.friends = m.friends; this.incoming = m.in; this.outgoing = m.out; this.blocked = m.blocked
    this.#sort()
    const old = new Set(this.invites.map(i => i.id))
    for (const i of m.invites) if (!old.has(i.id)) this.#invited(i)
    if (m.invites.some(i => !old.has(i.id))) this.#emit('invite')
  }
  #invited(i) { this.invites = [...this.invites.filter(x => x.c !== i.c), { id: i.id, c: i.c, n: i.n, room: i.room, until: Date.now() + Math.min(i.left, INVITE) }] }
  #sort() { const k = f => (f.s === 'off' ? 1 : 0); this.friends.sort((a, b) => k(a) - k(b) || a.n.localeCompare(b.n, 'ko')) }
  /** What friends see of this page: {s: 'menu'|'party'|'race', r: party, o: can be joined}. Sent only when it changes. */
  publish(state) {
    const s = JSON.stringify(state)
    if (s === this.#mine) return
    this.#mine = s
    if (this.status === 'on' && this.#ws?.readyState === 1) this.#ws.send(s)
  }

  // ---- lists
  get online() { return this.friends.filter(f => f.s !== 'off') }
  knows(code) { return code === this.code || this.friends.some(f => f.c === code) || this.outgoing.some(o => o.k === 'c:' + code) || this.blocked.some(b => b.c === code) }
  met(people) { const c = new Set(people.map(p => p.c)); this.recent = [...people, ...this.recent.filter(p => !c.has(p.c))].slice(0, 10) }
  invited(code) { return this.#sent.get(code) > Date.now() }
  drop(id) { this.invites = this.invites.filter(i => i.id !== id) }

  // ---- actions. Resolve {ok, ...} or {error}
  async act(what, body) {
    try {
      const { status, data } = await api('POST', 'friends/' + what, body)
      if (status === 401) this.auth.expire()
      return status === 200 ? { ok: true, ...data } : { error: data.error || 'error' }
    } catch { return { error: 'error' } }
  }
  async invite(code, room) {
    const r = await this.act('invite', { code, room })
    if (r.ok) { this.#sent.set(code, Date.now() + r.left); setTimeout(() => this.#emit(), r.left + 50); this.#emit() }
    return r
  }
  answer(id, yes) { this.drop(id); return this.act('answer', { id, yes }) }
}

export const PROBLEMS = {
  invalid: '아이디는 영문 소문자, 숫자, _ 로 4~20자입니다', self: '내 아이디입니다. 친구의 아이디를 입력해 주세요', already: '이미 친구입니다',
  full: '친구는 100명까지 둘 수 있습니다', their_full: '상대의 친구 목록이 가득 찼습니다', too_many: '더 추가할 수 없습니다. 오래된 항목을 먼저 정리해 주세요',
  slow_down: '너무 자주 눌렀습니다. 잠시 뒤 다시 해 주세요', gone: '더 이상 없는 요청이거나 친구가 아닙니다', offline: '지금은 접속해 있지 않습니다', expired: '이미 끝난 초대입니다',
  signed_out: '로그인이 만료되었습니다. 다시 로그인해 주세요', error: '서버에 연결하지 못했습니다. 잠시 뒤 다시 시도해 주세요',
}
