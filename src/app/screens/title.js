import { h, icon, btn } from '../dom.js'
import { checkNickname } from '../profile.js'
import { fsButton } from '../overlay.js'
import * as store from '../store.js'
import { mapOf } from '../maps.js'

export function title(app) {
  const { auth } = app
  const guest = auth.guestSave

  const choice = (ic, label, sub, onclick) => {
    const l = h('b', null, label), s = h('small', null, sub)
    const el = h('button.choice', { onclick }, icon(ic, 26), h('span', null, l, s))
    return { el, set(a, b, off) { l.textContent = a; s.textContent = b; el.disabled = off } }
  }
  const login = choice('user', '로그인', '기록이 계정에 저장되고 순위표에 오릅니다', () => app.show('account', { mode: 'login' }))
  const signup = choice('check', '회원가입', '아이디와 비밀번호만 있으면 됩니다', () => app.show('account', { mode: 'signup' }))
  const guestBtn = choice('user', guest?.nickname ? '게스트로 이어하기' : '게스트로 시작',
    (guest?.nickname ? guest.nickname + ' · ' : '') + (store.persistent ? '이 브라우저에만 저장됩니다' : '창을 닫으면 기록이 사라집니다'),
    () => { auth.loginGuest(); app.enter() })
  const note = h('p.note')

  function update() {
    const off = auth.cloud !== 'ready'
    login.el.disabled = signup.el.disabled = off
    login.el.classList.toggle('main', !off)
    guestBtn.el.classList.toggle('main', auth.cloud === 'none')
    note.hidden = auth.cloud !== 'none'
    note.textContent = '지금은 서버에 연결할 수 없어 게스트로만 달릴 수 있습니다.'
  }
  update()
  return {
    el: h('section.screen.title', null,
      fsButton('ibtn corner'),
      h('h1.mark', null, 'DRIVERS'),
      h('div.login', null, h('p.lead', null, `${mapOf(app.engine.map).name}에서 가장 빠른 드라이버가 되어 보세요`), login.el, signup.el, guestBtn.el, note)),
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
    app.home()
  } },
    h('h2', null, rename ? '닉네임 변경' : '드라이버 닉네임'),
    h('p', null, auth.kind === 'account' ? '순위표에 표시되는 이름입니다. 누구나 볼 수 있으니 실명은 피해 주세요.' : '게임 안에서 쓸 이름입니다. 언제든 바꿀 수 있어요.'),
    h('label', { for: 'nick' }, '닉네임'), input, err,
    h('div.btns', null, btn('뒤로', back, { cls: 'ghost' }), h('button.btn.primary', { type: 'submit' }, h('span', null, rename ? '저장' : '시작하기'))))
  form.querySelector('[type=submit],.primary').type = 'submit'
  return { el: h('section.screen.nickname', null, form), back, focus: input }
}

const ERRORS = {
  wrong: '아이디나 비밀번호가 맞지 않습니다', taken: '이미 쓰고 있는 아이디입니다', slow_down: '시도가 너무 많았습니다. 10분 뒤에 다시 해 주세요',
  newer: '더 새로운 버전에서 저장한 기록입니다. 페이지를 새로 열어 주세요', error: '서버에 연결하지 못했습니다. 잠시 뒤 다시 시도해 주세요',
}
/** Log in or sign up with an id and password. */
export function account(app, { mode = 'login' } = {}) {
  const { auth } = app, make = mode === 'signup'
  const err = h('p.err', { id: 'acc-err', role: 'alert' }), clear = () => { err.textContent = '' }
  const field = (id, props) => h('input', { id, autocapitalize: 'off', spellcheck: 'false', 'aria-describedby': 'acc-err', oninput: clear, ...props })
  const name = field('acc-id', { type: 'text', name: 'username', autocomplete: 'username', maxlength: '20', placeholder: '영문 소문자, 숫자, _ 4~20자' })
  const pw = field('acc-pw', { type: 'password', name: 'password', autocomplete: make ? 'new-password' : 'current-password', maxlength: '100', placeholder: '8자 이상' })
  const again = make && field('acc-pw2', { type: 'password', autocomplete: 'new-password', maxlength: '100' })
  const send = h('button.btn.primary', null, h('span', null, make ? '가입하기' : '로그인'))
  send.type = 'submit'
  const fail = (text, input) => { err.textContent = text; input?.focus() }
  const back = () => app.show('title')
  const form = h('form.nick', { onsubmit: async e => {
    e.preventDefault()
    if (send.disabled) return
    const id = name.value.trim().toLowerCase()
    if (!/^[a-z0-9_]{4,20}$/.test(id)) return fail('아이디는 영문 소문자, 숫자, _ 로 4~20자입니다', name)
    if (pw.value.length < 8) return fail('비밀번호는 8자 이상입니다', pw)
    if (make && pw.value !== again.value) return fail('비밀번호가 서로 다릅니다', again)
    send.disabled = true
    const r = await auth.sign(mode, id, pw.value)
    send.disabled = false
    if (app.name !== 'account') return
    r === 'ok' ? app.enter() : fail(ERRORS[r] || ERRORS.error, r === 'wrong' ? pw : r === 'taken' ? name : null)
  } },
    h('h2', null, make ? '회원가입' : '로그인'),
    make && h('p', null, '이메일을 받지 않아 비밀번호를 잊으면 찾을 수 없습니다. 꼭 적어 두세요.'),
    h('label', { for: 'acc-id' }, '아이디'), name, h('label', { for: 'acc-pw' }, '비밀번호'), pw,
    make && [h('label', { for: 'acc-pw2' }, '비밀번호 확인'), again], err,
    h('div.btns', null, btn('뒤로', back, { cls: 'ghost' }), send))
  return { el: h('section.screen.nickname', null, form), back, focus: name }
}
