// HDR pipeline: MSAA half-float scene -> bloom pyramid -> radial speed blur, flare, grade, tone map, sharpen.
import * as THREE from 'three'
const VS = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }'
const pass = (fs, u) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: 'varying vec2 vUv;\n' + fs, depthTest: false, depthWrite: false, toneMapped: false })
export class Post {
  constructor(r) {
    this.r = r; this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.levels = 5; this.mips = []; this.samples = 4; this.taps = 10
    const t = () => ({ value: null }), tx = { value: new THREE.Vector2() }
    this.down = pass(`uniform sampler2D t; uniform vec2 px; uniform float first; vec3 s( vec2 o ) { vec3 c = min( texture2D( t, vUv + o * px ).rgb, vec3( 40. ) ); return first > .5 ? c * smoothstep( .9, 2.6, max( c.r, max( c.g, c.b ) ) ) / ( 1. + .06 * dot( c, vec3( .33 ) ) ) : c; }
void main() { vec3 c = s( vec2( 0. ) ) * 4.; c += s( vec2( -1., -1. ) ) + s( vec2( 1., -1. ) ) + s( vec2( -1., 1. ) ) + s( vec2( 1., 1. ) ); gl_FragColor = vec4( c / 8., 1. ); }`, { t: t(), px: tx, first: { value: 0 } })
    this.up = pass(`uniform sampler2D t; uniform vec2 px; uniform float k; void main() { vec3 c = vec3( 0. ); c += texture2D( t, vUv + px * vec2( -1., 0. ) ).rgb + texture2D( t, vUv + px * vec2( 1., 0. ) ).rgb + texture2D( t, vUv + px * vec2( 0., 1. ) ).rgb + texture2D( t, vUv + px * vec2( 0., -1. ) ).rgb; c += 2. * ( texture2D( t, vUv + px * .5 ).rgb + texture2D( t, vUv - px * .5 ).rgb + texture2D( t, vUv + px * vec2( .5, -.5 ) ).rgb + texture2D( t, vUv + px * vec2( -.5, .5 ) ).rgb ); gl_FragColor = vec4( c / 12. * k, 1. ); }`, { t: t(), px: tx, k: { value: 1 } })
    this.up.blending = THREE.CustomBlending; this.up.blendSrc = THREE.OneFactor; this.up.blendDst = THREE.OneFactor
    this.final = pass(`uniform sampler2D tS, tB; uniform vec2 px, c0; uniform vec3 sun; uniform float blur, time, asp, exposure, nitro, fadeK, sharp; 
float h( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( .06711056, .00583715 ) ) ) ); }
vec3 tm( vec3 x ) { // ACES fit (Hill)
 mat3 a = mat3( .59719, .07600, .02840, .35458, .90834, .13383, .04823, .01566, .83777 ), b = mat3( 1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602 ); x = a * x; x = ( x * ( x + .0245786 ) - .000090537 ) / ( x * ( .983729 * x + .4329510 ) + .238081 ); return clamp( b * x, 0., 1. ); }
void main() { vec2 d = vUv - c0; float r = length( d * vec2( asp, 1. ) ); vec3 c = texture2D( tS, vUv ).rgb;
 float amt = blur * smoothstep( .16, .95, r );
#if TAPS > 0
 if ( amt > .0008 ) { float j = h( gl_FragCoord.xy + time * 60. ); vec3 a = c; for ( int i = 0; i < TAPS; i ++ ) a += min( texture2D( tS, vUv - d * amt * ( float( i ) + j ) / float( TAPS ) ).rgb, vec3( 12. ) ); c = a / float( TAPS + 1 ); }
 else
#endif
 { vec3 n = texture2D( tS, vUv + vec2( 0., px.y ) ).rgb + texture2D( tS, vUv - vec2( 0., px.y ) ).rgb + texture2D( tS, vUv + vec2( px.x, 0. ) ).rgb + texture2D( tS, vUv - vec2( px.x, 0. ) ).rgb; vec3 e = c * 4. - n; c = max( c + clamp( e * sharp, - c * .3, c * .3 ), 0. ); }
 vec3 b = texture2D( tB, vUv ).rgb; c += b * .055;
 if ( sun.z > 0. ) { vec2 s = ( vUv - sun.xy ) * vec2( asp, 1. ); float ds = length( s ); c += vec3( 1., .62, .30 ) * sun.z * ( .10 / ( 1. + ds * ds * 26. ) + .05 * exp( - abs( s.y ) * 90. ) * exp( - abs( s.x ) * 2.2 ) );
  for ( int i = 1; i < 5; i ++ ) { float f = float( i ); vec2 g = ( vUv - ( vec2( .5 ) - ( sun.xy - .5 ) * ( .35 * f - .25 ) ) ) * vec2( asp, 1. ); float w = .025 + .022 * mod( f * 1.7, 2.3 ); c += vec3( .5 + .5 * sin( f * 2. ), .45, .5 + .5 * cos( f * 2.4 ) ) * smoothstep( w, w * .82, length( g ) ) * .022 * sun.z; } }
 c *= exposure; c = tm( c ); float l = dot( c, vec3( .2126, .7152, .0722 ) ); c = mix( vec3( l ), c, 1.10 ); c = mix( c, c * vec3( 1.05, 1., .93 ) , smoothstep( .3, .9, l ) ); c = mix( c, c * vec3( .92, .99, 1.10 ), smoothstep( .35, .0, l ) * .8 );
 c *= 1. - .34 * smoothstep( .45, 1.15, r ); c += vec3( .05, .12, .26 ) * nitro * smoothstep( .55, 1.2, r ) * .5; c = pow( c, vec3( 1. / 2.2 ) ); c += ( h( gl_FragCoord.xy + fract( time ) * 91. ) - .5 ) * .016; gl_FragColor = vec4( c * fadeK, 1. ); }`,
      { tS: t(), tB: t(), px: { value: new THREE.Vector2() }, c0: { value: new THREE.Vector2(.5, .48) }, sun: { value: new THREE.Vector3() }, blur: { value: 0 }, time: { value: 0 }, asp: { value: 1 }, exposure: { value: 1 }, nitro: { value: 0 }, fadeK: { value: 1 }, sharp: { value: .12 } })
    this.final.defines = { TAPS: 10 }
  }
  setTaps(n) { if (this.final.defines.TAPS !== n) { this.final.defines.TAPS = n; this.final.needsUpdate = true } }
  size(w, h, samples) {
    w = Math.max(2, w | 0); h = Math.max(2, h | 0); if (this.w === w && this.h === h && this.s === samples) return
    this.w = w; this.h = h; this.s = samples; this.rt?.dispose(); this.mips.forEach(m => m.dispose()); const small = this.r.extensions.has('EXT_color_buffer_float'), o = { type: small ? THREE.UnsignedInt101111Type : THREE.HalfFloatType, format: small ? THREE.RGBFormat : THREE.RGBAFormat, // half the memory traffic of RGBA16F; nothing reads alpha
       depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }
    this.rt = new THREE.WebGLRenderTarget(w, h, { ...o, depthBuffer: true, samples }); this.mips = []; let a = w, b = h
    for (let i = 0; i < this.levels; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); this.mips.push(new THREE.WebGLRenderTarget(a, b, o)) }
    this.final.uniforms.px.value.set(1 / w, 1 / h); this.final.uniforms.asp.value = w / h
  }
  draw(m, target, clear = true) { this.q.material = m; this.r.setRenderTarget(target); const a = this.r.autoClear; this.r.autoClear = false; this.r.render(this.q, this.cam); this.r.autoClear = a }
  render(scene, cam) {
    const r = this.r; r.setRenderTarget(this.rt); r.render(scene, cam); let src = this.rt; const d = this.down.uniforms, u = this.up.uniforms
    this.mips.forEach((m, i) => { d.t.value = src.texture; d.px.value.set(1 / src.width, 1 / src.height); d.first.value = i ? 0 : 1; this.draw(this.down, m); src = m })
    for (let i = this.mips.length - 1; i > 0; i--) { const m = this.mips[i]; u.t.value = m.texture; u.px.value.set(1 / m.width, 1 / m.height); u.k.value = 1.1; this.draw(this.up, this.mips[i - 1]) }
    this.final.uniforms.tS.value = this.rt.texture; this.final.uniforms.tB.value = this.mips[0].texture; this.draw(this.final, null)
  }
}
