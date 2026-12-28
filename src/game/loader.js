// Downloads. A "pack" is every file of one folder (listed in its manifest.json), fetched together and kept until dropped.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

export class Loader {
  base = new URL('./assets/', document.baseURI).href
  packs = new Map()
  gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)

  /** Map of file name -> ArrayBuffer. Repeated calls share one download; a failed one is tried again next time. */
  pack(dir, prog) {
    let p = this.packs.get(dir)
    if (!p) {
      for (const [k, o] of this.packs) if (this.packs.size > 1 && o.done) this.packs.delete(k) // at most two maps wait in memory
      p = { got: 0, total: 1, on: new Set(), done: false }
      p.ready = this.#fetch(dir, p).then(f => { p.done = true; return f }, e => { if (this.packs.get(dir) === p) this.packs.delete(dir); throw e })
      this.packs.set(dir, p)
    }
    if (prog) { p.on.add(prog); prog(p.got / p.total) }
    return p.ready
  }
  drop(dir) { this.packs.delete(dir) }

  async #fetch(dir, p) {
    const get = async (url, opt) => { const r = await fetch(this.base + dir + url, opt); if (!r.ok) throw new Error(dir + url + ' ' + r.status); return r }
    const { files } = await (await get('manifest.json', { cache: 'no-cache' })).json(), out = new Map()
    const names = Object.keys(files).filter(f => !f.startsWith('thumb')); p.total = names.reduce((a, f) => a + (files[f].size ?? files[f]), 0) || 1
    const add = n => { p.got += n; for (const f of p.on) f(Math.min(1, p.got / p.total)) }
    await Promise.all(names.map(async f => {
      const res = await get(files[f].hash ? `${f}?v=${files[f].hash}` : f), rd = res.body?.getReader(); if (!rd) { const b = await res.arrayBuffer(); add(b.byteLength); return out.set(f, b) }
      const ch = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; ch.push(value); n += value.length; add(value.length) }
      const o = new Uint8Array(n); let q = 0; for (const c of ch) { o.set(c, q); q += c.length } out.set(f, o.buffer)
    }))
    return out
  }

  async glb(files, name) { const b = files.get(name); return b ? this.gltf.parseAsync(b, '') : null }
  async json(files, name) { const b = files.get(name); return b ? JSON.parse(new TextDecoder().decode(b)) : null }
  async textures(files, names) {
    const out = {}
    await Promise.all(names.map(async n => {
      const b = files.get(n + '.webp'); if (!b) return
      const im = await createImageBitmap(new Blob([b], { type: 'image/webp' }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: n.startsWith('sky') ? 'flipY' : 'none' })
      const t = out[n] = new THREE.Texture(im); t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.colorSpace = n.endsWith('_c') ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.needsUpdate = true
    }))
    return out
  }
}
