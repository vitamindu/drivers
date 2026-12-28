import { h, icon, btn } from '../dom.js'
import { checkNickname } from '../profile.js'
import * as store from '../store.js'
import { toast } from '../overlay.js'

export function title(app) {
  const { auth } = app
  const guest = auth.guestSave
  let busy = false

  const choice = (ic, label, sub, onclick) => {
    const l = h('b', null, label), s = h('small', null, sub)
    const el = h('button.choice', { onclick }, icon(ic, 26), h('span', null, l, s))
    return { el, set(a, b, off) { l.textContent = a; s.textContent = b; el.disabled = off } }
  }
  const claude = choice('cloud', '', '', async () => {
    if (busy) return
    busy = true; update()
    const r = await auth.loginClaude()
    busy = false
    if (r === 'ok') return app.enter()
    update()
    toast(r === 'newer' ? '더 새로운 버전에서 저장한 기록입니다. 페이지를 새로 열어 주세요'
      : '저장된 기록을 불러오지 못했습니다. 잠시 뒤 다시 시도하거나 게스트로 시작해 주세요')
  })
  const guestBtn = choice('user', guest?.nickname ? '게스트로 이어하기' : '게스트로 시작',
    (guest?.nickname ? guest.nickname + ' · ' : '') + (store.persistent ? '이 브라우저에만 저장됩니다' : '창을 닫으면 기록이 사라집니다'),
    () => { if (!busy) { auth.loginGuest(); app.enter() } })
  const note = h('p.note')

  function update() {
    claude.el.hidden = auth.cloud === 'none'
    note.hidden = !(auth.cloud === 'none' && globalThis.claude?.use)
    note.textContent = '지금은 Claude 계정을 연결할 수 없습니다. 게스트로는 바로 달릴 수 있어요.'
    if (busy) claude.set('Claude 계정으로 계속', '저장된 기록을 불러오는 중입니다', true)
    else if (auth.cloud === 'ready') claude.set('Claude 계정으로 계속', '기록이 계정에 저장되고 순위표에 오릅니다', false)
    else claude.set('Claude 계정으로 계속', '계정을 확인하고 있습니다', true)
    claude.el.classList.toggle('wait', busy || auth.cloud === 'checking')
    claude.el.classList.toggle('main', auth.cloud === 'ready')
    guestBtn.el.classList.toggle('main', auth.cloud === 'none')
    guestBtn.el.disabled = busy
  }
  update()
  return {
    el: h('section.screen.title', null,
      h('h1.mark', null, 'DRIVERS'),
      h('div.login', null, h('p.lead', null, '노을이 지기 전에, 코스타 세레나를 가장 빠르게'), claude.el, guestBtn.el, note)),
    update,
  }
}

/** First sign-in, and later renames (opts.rename). */
export function nickname(app, { rename } = {}) {
  const { auth } = app
  const err = h('p.err', { id: 'nick-err', role: 'alert' })
  const input = h('input', { id: 'nick', type: 'text', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false', enterkeyhint: 'done', maxlength: '24', placeholder: '2~12자', 'aria-describedby': 'nick-err', oninput: () => { err.textContent = '' } })
  input.value = rename ? auth.profile.nickname : ''
  const back = () => { if (rename) app.show('hub'); else { auth.logout(); app.show('title') } }
  const form = h('form.nick', { onsubmit: e => {
    e.preventDefault()
    const r = checkNickname(input.value)
    if (r.error) { err.textContent = r.error; input.focus(); return }
    auth.profile.nickname = r.value
    auth.save()
    app.show('hub')
  } },
    h('h2', null, rename ? '닉네임 변경' : '드라이버 닉네임'),
    h('p', null, auth.kind === 'claude' ? '순위표에 표시되는 이름입니다. 이 게임을 열 수 있는 사람은 누구나 볼 수 있어요.' : '게임 안에서 쓸 이름입니다. 언제든 바꿀 수 있어요.'),
    h('label', { for: 'nick' }, '닉네임'), input, err,
    h('div.btns', null, btn('뒤로', back, { cls: 'ghost' }), h('button.btn.primary', { type: 'submit' }, h('span', null, rename ? '저장' : '시작하기'))))
  form.querySelector('[type=submit],.primary').type = 'submit'
  return { el: h('section.screen.nickname', null, form), back, focus: input }
}
