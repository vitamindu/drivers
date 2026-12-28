import './styles/main.css'
import './styles/hud.css'
import { App } from './app/app.js'

const canvas = document.getElementById('scene')
const boot = document.getElementById('boot'), msg = document.getElementById('boot-msg'), pct = document.getElementById('boot-pct'), bar = document.getElementById('boot-bar')

// A glob, so the shell also builds and runs while src/game does not exist yet.
const real = import.meta.glob('./game/index.js')['./game/index.js']
async function engineFactory() {
  if (__MOCK__) {
    const mock = () => import('./app/mockEngine.js')
    if (!real || new URLSearchParams(location.search).has('mock')) return (await mock()).createEngine
    try { return (await real()).createEngine } catch (e) {
      console.warn('src/game failed to import, using the mock engine', e)
      return (await mock()).createEngine
    }
  }
  return (await real()).createEngine
}

function fail(text, retry) {
  msg.textContent = text
  pct.textContent = ''
  if (!retry) return
  const b = document.createElement('button')
  b.textContent = '다시 시도'
  b.onclick = () => { b.remove(); retry() }
  boot.append(b)
}

let engine
async function start(saved) {
  try {
    msg.textContent = '엔진을 준비하고 있습니다'
    engine ||= await (await engineFactory())(canvas)
  } catch (e) {
    console.error(e)
    return e?.message === 'webgl' ? fail('이 브라우저에서는 3D 그래픽(WebGL2)을 쓸 수 없습니다. 하드웨어 가속을 켜거나 다른 브라우저로 열어 주세요')
      : fail('게임을 시작하지 못했습니다', () => start(saved))
  }
  try {
    msg.textContent = '차량과 해안 서킷을 불러오는 중입니다'
    await engine.load(p => {
      const v = Math.min(1, Math.max(0, p || 0))
      bar.style.setProperty('--p', v)
      pct.textContent = Math.round(v * 100) + '%'
    })
  } catch (e) {
    console.error(e)
    return fail('파일을 불러오지 못했습니다. 연결을 확인해 주세요', () => start(saved))
  }
  const app = new App(engine, canvas, document.getElementById('ui'), saved)
  if (import.meta.env.DEV || __MOCK__) window.app = app
  app.start()
  boot.classList.add('out')
  setTimeout(() => boot.remove(), 700)
}

// State carried across a republish, when the host offers it. Never wait on it for long.
let begun = false
const once = data => { if (!begun) { begun = true; start(data && typeof data === 'object' ? data : {}) } }
const hot = window.claude?.hot
if (hot?.ready) { hot.ready(once); setTimeout(once, 1500) } else once(hot?.data)
