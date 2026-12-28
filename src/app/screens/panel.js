import { h, icon } from '../dom.js'

/** A docked side panel; the car stays visible in the rest of the screen. */
export function panel(app, title, body, { extra, scene, stage, foot, update, progress, back = () => app.show('hub'), wide } = {}) {
  return {
    el: h('section.screen.with-panel', { class: wide ? 'wide' : '' },
      stage, scene && h('div.scene-label', null, scene),
      h('div.panel', null,
        h('header', null, h('button.ibtn', { 'aria-label': '뒤로', onclick: back }, icon('back')), h('h2', null, title), extra),
        h('div.panel-b', null, body),
        foot && h('footer', null, foot))),
    back, update, progress, shift: true,
  }
}
