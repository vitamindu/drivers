// Shared lighting extensions and all surface materials.
import * as THREE from 'three'

// Value noise as one texture read: random texels, blended by the linear filter at a smoothstep position.
const noise = new THREE.DataTexture(new Uint8Array(256 * 256), 256, 256, THREE.RedFormat); { let s = 7; const d = noise.image.data; for (let i = 0; i < d.length; i++) { s = Math.imul(s ^ (s >>> 15), 0x2c1b3c6d) + 0x9e3779b9 | 0; d[i] = (s ^ (s >>> 13)) >>> 24 } } noise.wrapS = noise.wrapT = THREE.RepeatWrapping; noise.magFilter = noise.minFilter = THREE.LinearFilter; noise.unpackAlignment = 1; noise.needsUpdate = true

export const U = {                       // uniforms shared by every material
  tNoise: { value: noise }, uTime: { value: 0 }, uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uCarPos: { value: new THREE.Vector3() },
  uTunDir: { value: new THREE.Vector2(1, 0) }, uTunC: { value: new THREE.Vector4(0, 0, 0, 0) },   // tunnel centre x,z at the car, road y, amount 0..1
  uTunU: { value: 24 }, uTunS: { value: new THREE.Vector2(-9, -9) },    // where the tunnel is, metres along the track
 //                 // tunnel arch perimeter
  uHalf: { value: 11.5 }, uLampS: { value: new THREE.Vector2(6.4, 7) },   // half width of the road, tunnel lamp strips (sideways, height)
  uNeon: { value: new THREE.Vector4(-9, -9, -9, -9) }, uNeonK: { value: 0 },   // streets lined with signs (metres along the track) and how strongly wet asphalt mirrors them
  uSkyR: { value: 16 }, uSkyK: { value: 1 }, uLamp: { value: new THREE.Vector3() }, uGround: { value: new THREE.Vector3(1, 1, 1) },   // brightness of white in the sky picture, sky brightness, baked artificial light colour, ground tint
  uWet: { value: 0.55 }, uRain: { value: 0 }, uSunK: { value: 1 }, uHaze: { value: new THREE.Vector3(2.1, 1.25, .62) }, uHead: { value: new THREE.Vector3(1, 0, 0) },   // rain amount, sun strength, haze glow, headlight dir + strength
}
const SC = THREE.ShaderChunk
// Aerial perspective: exponential haze that glows towards the sun, thinner with altitude.
SC.fog_pars_vertex = `#ifdef USE_FOG
varying vec3 vFogV;
#endif`
SC.fog_vertex = `#ifdef USE_FOG
vFogV = mvPosition.xyz * mat3( viewMatrix );
#endif`
SC.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor; uniform float fogDensity; varying vec3 vFogV; uniform vec3 uSunDir, uHaze;
vec4 hazeAt( vec3 v ) {
  float d = length( v ); vec3 n = v / max( d, 1e-3 ); float s = max( dot( n, uSunDir ), 0. );
  float h = max( cameraPosition.y, 0. ), k = n.y * .006; float od = d * exp( - h * .006 ) * ( abs( k * d ) < 1e-3 ? 1. : ( 1. - exp( - k * d ) ) / ( k * d ) );
  float f = 1. - exp( - fogDensity * od );
  return vec4( mix( fogColor, uHaze, .75 * pow( s, 5. ) + .15 * s ), f );
}
#endif`
SC.fog_fragment = `#ifdef USE_FOG
{ vec4 hz = hazeAt( vFogV ); gl_FragColor.rgb = mix( gl_FragColor.rgb, hz.rgb, hz.a ); }
#endif`

const LFB = SC.lights_fragment_begin.replace(/getDirectionalLightInfo\( directionalLight, directLight \);/, 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= gSun;')
if (LFB === SC.lights_fragment_begin) console.warn('sun visibility hook missing')

/** Patch a standard/physical material. All snippets see gSun/gSky (baked visibility) and vW (world position). */
export function patch(m, { key, vpars = '', vert = '', vpos = '', pars = '', color = '', rough = '', normal = '', light = '', emissive = '', uniforms = {}, baked = 'attr' }) {
  m.customProgramCacheKey = () => key + baked
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U, uniforms)
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec4 vBake; ${baked === 'attr' ? 'attribute vec4 color;' : ''}\n#ifdef USE_INSTANCING\nattribute vec2 iBake;\n#endif\n${vpars}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${vert}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\n vec4 wpX = vec4( transformed, 1. );\n#ifdef USE_INSTANCING\n wpX = instanceMatrix * wpX;\n#endif\n vW = ( modelMatrix * wpX ).xyz; ${baked === 'attr' ? 'vBake = color;' : baked === 'none' ? 'vBake = vec4( 1., 1., 1., .3 );' : baked}\n#ifdef USE_INSTANCING\n vBake.ra *= iBake;\n#endif\n${vpos}`)
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vW; varying vec4 vBake; float gSun = 1., gSky = 1., gLamp = 0.;\nuniform float uTime, uWet, uRain, uSunK, uTunU, uHalf; uniform vec2 uLampS; uniform vec2 uTunS; uniform sampler2D tNoise; uniform vec3 uCarPos, uHead, uLamp, uGround; uniform vec2 uTunDir; uniform vec4 uTunC;\n#ifndef USE_FOG\nuniform vec3 uSunDir;\n#endif\n
float h21( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
float LOD( vec2 u ) { vec2 a = dFdx( u ), b = dFdy( u ); return .5 * log2( max( 1e-12, .5 * ( dot( a, a ) + dot( b, b ) ) ) ) + 10.; } // mip level for the 1024 px surface textures
float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return textureLod( tNoise, ( mod( i, 256. ) + f + .5 ) / 256., 0. ).r; }
float lampRow( float s, float w ) { float a = abs( fract( s / 12. ) - .5 ) * 12.; return smoothstep( w, 0., a - 1.3 ); }
// mirror ray against the tunnel's lamp strips
float lampReflect( vec3 p, vec3 r, float rough ) {
  if ( uTunC.w < .01 || r.y < .02 ) return 0.; float t = ( uTunC.z + uLampS.y - p.y ) / r.y; vec2 q = p.xz + r.xz * t - uTunC.xy; float s = dot( q, uTunDir ), l = abs( dot( q, vec2( - uTunDir.y, uTunDir.x ) ) );
  float w = .15 + rough * 3. + t * rough * .6; return uTunC.w * lampRow( s + uTunC.w * 0., w ) * smoothstep( w + .2, .05, abs( l - uLampS.x ) ) / ( 1. + rough * 9. ); }
${pars}`)
      .replace('#include <color_fragment>', `gSun = vBake.r; gSky = vBake.g; gLamp = vBake.a;\n${color}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${rough}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${normal}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${emissive}`)
      .replace('#include <lights_fragment_begin>', LFB)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
reflectedLight.indirectDiffuse = reflectedLight.indirectDiffuse * gSky + material.diffuseColor * uLamp * gLamp; reflectedLight.indirectSpecular *= gSky * mix( 1., gSun, .35 );
#ifdef USE_CLEARCOAT
clearcoatSpecularIndirect *= gSky;
#endif
${light}`)
  }
  return m
}
// interior light of the tunnel for static geometry, given distance along the track
const IN_TUNNEL = s => `( smoothstep( uTunS.x - 6., uTunS.x + 2., 1. - ${s} ) * ( 1. - smoothstep( uTunS.y - 2., uTunS.y + 6., 1. - ${s} ) ) )`   // glTF stores 1 - v
const TUNNEL_LIGHT = (s) => `{ float inT = ( 1. - smoothstep( .1, .8, gSky ) ) * ${IN_TUNNEL(s)}; reflectedLight.indirectDiffuse += inT * material.diffuseColor * vec3( 1., .80, .55 ) * ( .30 + .75 * lampRow( ${s}, 4.5 ) ); }`

export function makeMaterials(T, maxAniso) {
  const std = o => new THREE.MeshStandardMaterial({ envMapIntensity: 1, ...o })
  for (const t of Object.values(T)) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = Math.min(maxAniso, 3) } for (const t of [T.asphalt_c, T.asphalt_n]) t.anisotropy = Math.min(maxAniso, 8)   // only the road is seen at grazing angles all the time
  const M = {}
  const tri = `
vec3 unpackN( vec4 t ) { vec3 n; n.xy = t.xy * 2. - 1.; n.z = sqrt( max( 0., 1. - dot( n.xy, n.xy ) ) ); return n; }`

  M.Terrain = patch(std({ roughness: .95 }), {
    key: 'terrain', uniforms: { tG: { value: T.ground_c }, tGn: { value: T.ground_n }, tR: { value: T.rock_c }, tRn: { value: T.rock_n }, tV: { value: T.gravel_c } },
    vpars: 'varying vec3 vWN;', vpos: 'vWN = normalize( mat3( modelMatrix ) * objectNormal );',
    pars: tri + `uniform sampler2D tG, tGn, tR, tRn, tV; varying vec3 vWN; vec3 gWN; float gRg;`,
    color: `
vec3 N0 = normalize( vWN ); float dist = length( vW - cameraPosition ); float big = vn( vW.xz * .011 ), midn = vn( vW.xz * .07 );
float slope = 1. - N0.y; float rk = smoothstep( .20, .36, slope + ( midn - .5 ) * .16 + ( big - .5 ) * .10 );
vec2 bw = abs( N0.xz ); bw = pow( bw, vec2( 3. ) ); bw /= bw.x + bw.y + 1e-4; float far = smoothstep( 60., 420., dist );
vec2 u1 = vW.zy / 14., u2 = vW.xy / 14.; u1.x += vn( vW.yz * .05 ) * .3; u2.x += vn( vW.yx * .05 ) * .3;
vec2 g0 = vW.xz / 6.; float l1 = LOD( u1 ), l2 = LOD( u2 ), l3 = LOD( g0 ); vec3 rc = vec3( 0. ), gc = vec3( 0. ), vc = vec3( 0. ), dn = vec3( 0. ); float vg = 0.;
float nk = 1. - smoothstep( 25., 160., dist ) * .75;
if ( rk > .004 ) {
 float fm = .35 + .4 * far;
 if ( bw.x > .02 ) { rc += mix( textureLod( tR, u1, l1 ).rgb, textureLod( tR, u1 * .21, l1 - 2.25 ).rgb, fm ) * bw.x; if ( dist < 400. ) { vec3 n1 = unpackN( textureLod( tRn, u1, l1 ) ); dn += rk * 1.5 * bw.x * vec3( 0., n1.y, n1.x ); } }
 if ( bw.y > .02 ) { rc += mix( textureLod( tR, u2, l2 ).rgb, textureLod( tR, u2 * .21, l2 - 2.25 ).rgb, fm ) * bw.y; if ( dist < 400. ) { vec3 n2 = unpackN( textureLod( tRn, u2, l2 ) ); dn += rk * 1.5 * bw.y * vec3( n2.x, n2.y, 0. ); } }
 rc *= 1.25;
}
if ( rk < .996 ) {
gc = textureLod( tG, g0, l3 ).rgb; vec3 gc2 = textureLod( tG, vW.zx / 41., l3 - 2.77 ).rgb; gc = mix( gc, gc2, .3 + .5 * far ) * mix( .75, 1.25, big ); gc = mix( gc, gc * vec3( 1.35, 1.12, .7 ), smoothstep( .45, .75, midn ) * .6 );
vg = clamp( vBake.b * 1.5 + ( midn - .5 ) * .5, 0., 1. ); vg = max( vg, smoothstep( 4.5, 1.8, vW.y + midn * 1.5 ) );
if ( vg > .01 ) vc = textureLod( tV, g0 * 2., l3 + 1. ).rgb;
if ( dist < 160. ) { vec3 n3 = unpackN( textureLod( tGn, g0, l3 ) ); dn += ( 1. - rk ) * vec3( n3.x, 0., - n3.y ) * ( 1. - vg * .5 ); }
}
vec3 c = mix( gc, vc, vg ); c = mix( c, rc, rk ); float wetl = smoothstep( 1.6, .2, vW.y + midn ); c *= mix( 1., .38, wetl );
diffuseColor.rgb = c * mix( uGround, vec3( 1. ), rk * .6 ); gRg = mix( .95, .35, wetl );
gWN = normalize( N0 + dn * nk );`,
    rough: 'roughnessFactor = gRg;', normal: 'normal = normalize( ( viewMatrix * vec4( gWN, 0. ) ).xyz );',
  })

  M.Road = patch(std({ roughness: .8 }), {
    key: 'road', uniforms: { tA: { value: T.asphalt_c }, tAn: { value: T.asphalt_n }, tV: { value: T.gravel_c } },
    vpars: 'varying vec2 vR; varying vec3 vT;', vert: 'vR = uv;', vpos: 'vT = normalize( mat3( modelMatrix ) * objectNormal );',
    pars: tri + `uniform vec4 uNeon; uniform float uNeonK;
// Mirror ray against the shop fronts 21 m either side: a lit ground floor with coloured signs above, one bay every 7 m. Soft, because asphalt is rough.
vec3 neon( vec3 r, float x, float s, float rough ) {
  vec2 e = vec2( - uTunDir.y, uTunDir.x ); float l = dot( r.xz, e ), t = ( uHalf + 9.5 - sign( l ) * x ) / max( abs( l ), .02 ), y = r.y * t, b = ( s + dot( r.xz, uTunDir ) * t ) / 7. + 40. * step( 0., l ), i = floor( b ), f = fract( b ) - .5;
  float q = h21( vec2( i, 3.1 ) ), h = h21( vec2( i, 7.7 ) ), w = .16 + rough * .45 + t * .002, top = 7. + q * 15.;
  vec3 c = h < .22 ? vec3( 1., .08, .10 ) : h < .42 ? vec3( .10, .55, 1. ) : h < .58 ? vec3( 1., .16, .75 ) : h < .72 ? vec3( .08, 1., .62 ) : h < .86 ? vec3( 1., .62, .12 ) : vec3( .75, .80, 1. );
  float sg = smoothstep( .12 + w, .12 - w, abs( f ) ) * smoothstep( top + 5., top - 2., y ) * smoothstep( 2.5, 5., y ) * step( .3, q ), sh = smoothstep( 6., 2.5, y );
  return ( c * sg * 2.2 + mix( vec3( 1., .86, .68 ), c, .35 ) * sh * .9 ) * smoothstep( 260., 90., t );
}
uniform sampler2D tA, tAn, tV; varying vec2 vR; varying vec3 vT; float gRg; vec3 gNN; float gPud;
vec2 ripple( vec2 p, float o ) { vec2 g = floor( p ), f = fract( p ) - .5; float r = h21( g + o ), t = fract( uTime * 1.6 + r * 7. ); vec2 c = f - ( vec2( r, h21( g + 3.7 + o ) ) - .5 ) * .45; float d = length( c ) + 1e-3; return c / d * sin( ( d - t * .32 ) * 55. ) * smoothstep( .07, .0, abs( d - t * .32 ) ) * ( 1. - t ); }
float line( float x, float c, float w ) { float a = fwidth( x ) * .7; return smoothstep( w + a, w - a, abs( x - c ) ); }`,
    color: `
float open = max( smoothstep( .3, .8, vBake.g ), 1. - ${IN_TUNNEL('vR.y')} );
float dist = length( vW - cameraPosition ); vec2 ruv = vR / 4.; vec4 nt = texture2D( tAn, ruv ); vec3 a = texture2D( tA, ruv ).rgb; vec3 a2 = texture2D( tA, ruv * .23 + .37 ).rgb; a = mix( a, a2, .35 ) * 1.9;
float mac = vn( vec2( vR.x * .5, vR.y * .06 ) ), mac2 = vn( vR * vec2( .9, .22 ) + 9. );
float LW = ( uHalf - 1. ) / floor( ( uHalf - 1. ) / 5.2 ), lx = abs( vR.x ) / LW; float wp = exp( - pow( ( abs( abs( fract( lx ) - .5 ) * LW ) - .82 ) * 2.3, 2. ) ); a *= mix( 1.06, .80, wp ) * mix( .85, 1.15, mac );       // tyre-polished tracks
float patchS = step( .80, h21( vec2( floor( vR.y / 23. ), floor( vR.x / LW ) ) ) ); a *= mix( 1., .72, patchS );                      // repair patches
float corner = clamp( vBake.b, 0., 1. ); float rub = vn( vec2( vR.x * 2.6, vR.y * .018 ) ); a *= 1. - .45 * smoothstep( .55, .9, rub ) * smoothstep( .12, .4, corner );
float wear = .55 + .45 * smoothstep( .25, .6, vn( vR * 7. ) * .6 + vn( vR * 1.3 ) * .4 );
float ln = max( line( abs( vR.x ), uHalf - 1., .095 ), line( abs( fract( lx + .5 ) - .5 ) * LW, 0., .07 ) * step( fract( vR.y / 12. ), .36 ) * step( abs( vR.x ), uHalf - 2. ) ); ln *= wear;
float start = step( abs( vR.y - 1.5 ), 1.5 ) * step( abs( vR.x ), uHalf - 1.1 ); float chk = mod( floor( vR.y / .75 ) + floor( vR.x / .75 ), 2. );
vec3 c = mix( a, vec3( .62, .60, .55 ), ln ); c = mix( c, mix( vec3( .02 ), vec3( .7 ), chk ), start * wear );
float dirt = smoothstep( uHalf - .5, uHalf + .6, abs( vR.x ) + ( mac2 - .5 ) * .9 ); { vec2 vu = vR / 3.; float vl = LOD( vu ); if ( dirt > .004 ) c = mix( c, textureLod( tV, vu, vl ).rgb, dirt ); }
gPud = uWet * smoothstep( .72 - .4 * uWet, .94 - .4 * uWet, mac * .55 + mac2 * .45 + wp * .10 ) * ( 1. - dirt ) * open; float damp = max( gPud, ( uWet * .35 + uRain * .5 ) * ( 1. - dirt ) * open );
diffuseColor.rgb = c * mix( 1., .55, damp ); gRg = mix( mix( nt.b, .55, ln * .6 ), .06, gPud ); gRg = mix( gRg, gRg * .72, damp ); gRg = mix( gRg, .24, uRain * .7 * ( 1. - dirt ) * open ); gRg = max( gRg, .05 + smoothstep( 30., 260., dist ) * .12 );
vec3 n = unpackN( nt ); vec3 N0 = normalize( vT ); vec3 B = normalize( cross( N0, vec3( 0., 0., 1. ) ) ), Tn = cross( N0, B ); gNN = normalize( N0 + ( B * n.x + Tn * n.y ) * .42 * ( 1. - gPud ) * ( 1. - uRain * .5 ) * ( 1. - smoothstep( 10., 70., dist ) ) );
if ( uRain > .01 && dist < 34. ) { vec2 q = ripple( vW.xz * 3.1, 0. ) + ripple( vW.xz * 4.3 + 7., 5. ); gNN = normalize( gNN + vec3( q.x, 0., q.y ) * .30 * uRain * open * ( .35 + .65 * gPud ) * smoothstep( 34., 6., dist ) ); }`,
    rough: 'roughnessFactor = gRg;', normal: 'normal = normalize( ( viewMatrix * vec4( gNN, 0. ) ).xyz );',
    light: TUNNEL_LIGHT('vR.y') + `{ vec3 sN = normalize( mix( normalize( vT ), gNN, .22 ) ); vec3 r = reflect( normalize( vW - cameraPosition ), sN ); float fr = .04 + .96 * pow( 1. - max( dot( normalize( cameraPosition - vW ), gNN ), 0. ), 5. ); float inT = ( 1. - smoothstep( .1, .8, gSky ) ) * ${IN_TUNNEL('vR.y')};
reflectedLight.indirectSpecular += inT * fr * vec3( 1., .8, .55 ) * lampReflect( vW, r, .28 ) * 5.;
 float ns = 1. - vR.y; if ( uNeonK > 0. ) { float on = max( smoothstep( uNeon.x - 8., uNeon.x + 8., ns ) * smoothstep( uNeon.y + 8., uNeon.y - 8., ns ), smoothstep( uNeon.z - 8., uNeon.z + 8., ns ) * smoothstep( uNeon.w + 8., uNeon.w - 8., ns ) );
  if ( on > .01 ) reflectedLight.indirectSpecular += on * uNeonK * ( fr * .8 + .02 ) * mix( .07, .85, max( gPud, damp * .55 ) ) * ( .45 + .75 * mac ) * neon( r, - vR.x, ns, gRg ); } }
if ( uHead.z > .01 ) { vec2 q = vW.xz - uCarPos.xz; float f = dot( q, uHead.xy ), s = abs( dot( q, vec2( - uHead.y, uHead.x ) ) ), w = 1.1 + f * .20; reflectedLight.directDiffuse += material.diffuseColor * vec3( .95, 1., 1.1 ) * uHead.z * 1.5 * smoothstep( 2.6, 9., f ) * smoothstep( 60., 10., f ) * exp( - s * s / ( w * w ) ); }`,
  })

  const conc = (k, tint, extra = '') => patch(std({ roughness: .85, color: tint, side: k === 'tun' ? THREE.DoubleSide : THREE.FrontSide }), {
    key: k, uniforms: { tC: { value: T.concrete_c }, tCn: { value: T.concrete_n } }, vpars: 'varying vec3 vWN; varying vec2 vR;', vert: 'vR = uv;', vpos: 'vWN = normalize( mat3( modelMatrix ) * objectNormal );',
    pars: tri + 'uniform sampler2D tC, tCn; varying vec3 vWN; varying vec2 vR; vec3 gWN; float gRg;',
    color: `vec3 N0 = normalize( vWN ); vec3 w = pow( abs( N0 ), vec3( 4. ) ); w /= w.x + w.y + w.z; vec3 p = vW / 4.;
vec3 c = texture2D( tC, p.zy ).rgb * w.x + texture2D( tC, p.xz ).rgb * w.y + texture2D( tC, p.xy ).rgb * w.z; vec4 nx = texture2D( tCn, p.zy ), nz = texture2D( tCn, p.xy ); vec4 nm = nx * w.x + nz * w.z + vec4( .5, .5, .8, 1. ) * w.y; vec3 n = unpackN( nm );
gWN = normalize( N0 + ( vec3( 0., n.y, n.x ) * w.x + vec3( n.x, n.y, 0. ) * w.z ) * .8 ); gRg = nm.b; diffuseColor.rgb *= c * 1.15; ${extra}`,
    rough: 'roughnessFactor = gRg;', normal: 'normal = normalize( ( viewMatrix * vec4( gWN, 0. ) ).xyz );', light: TUNNEL_LIGHT('vR.y'),
  })
  M.Concrete = conc('conc', 0xffffff)
  M.TunnelWall = conc('tun', 0xffffff, `float seam = smoothstep( .05, .0, abs( fract( vR.y / 6. ) - .5 ) * 6. - 0. ); float hgt = min( vR.x, uTunU - vR.x ); float til = step( hgt, 3.2 ); vec2 tq = fract( vec2( vR.y / .6, hgt / .3 ) ); float gr = step( .05, tq.x ) * step( .08, tq.y );
diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .58, .55, .48 ) * ( .72 + .28 * gr ) * ( .8 + .3 * vn( vR * 3. ) ), til ); gRg = mix( gRg, .28, til * gr ); diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .55, .10, .03 ), til * step( 2.7, hgt ) * step( hgt, 3. ) ); diffuseColor.rgb *= 1. - .5 * seam;`)
  M.Steel = patch(std({ color: 0x9a9da0, metalness: .85, roughness: .42, side: THREE.DoubleSide }), { key: 'steel', color: 'float g = vn( vW.xz * 1.7 + vW.y * 3. ); diffuseColor.rgb *= .62 + .45 * g; diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .20, .09, .04 ), smoothstep( .74, .9, g ) * .6 );', rough: 'roughnessFactor += .25 * vn( vW.xz * 4. );' })
  M.Curb = patch(std({ roughness: .6 }), { key: 'curb', color: 'diffuseColor.rgb = mix( vec3( .66, .64, .60 ), vec3( .50, .03, .025 ), smoothstep( .45, .55, vBake.g ) ) * ( .72 + .4 * vn( vW.xz * 2.2 ) ); gSky = 1.;' })
  M.Lamp = new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 7, 4.4), fog: true })
  M.White = patch(std({ color: 0xd8d8d4, roughness: .5 }), { key: 'plain' })
  M.Red = patch(std({ color: 0xa01510, roughness: .5 }), { key: 'plain' })
  M.Dark = patch(std({ color: 0x141414, roughness: .7 }), { key: 'plain' })
  return M
}
/** Any other Blender material: keep it, but add baked visibility + haze. */
export function adopt(m, hasColor) {
  m.vertexColors = false; m.envMapIntensity = 1
  return patch(m, { key: 'gen' + (m.map ? 1 : 0) + m.type, baked: hasColor ? 'attr' : 'none', color: '#ifdef USE_MAP\n#endif' })
}

export function makeWater(T, skyU) {
  T.water_n.wrapS = T.water_n.wrapT = THREE.RepeatWrapping
  return new THREE.ShaderMaterial({
    fog: true,
    uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...U, tN: { value: T.water_n }, tSky: skyU },
    vertexShader: `varying vec3 vW;\n#include <fog_pars_vertex>\nvoid main() { vec4 w = modelMatrix * vec4( position, 1. ); vW = w.xyz; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}`,
    fragmentShader: `varying vec3 vW; uniform float uTime, uSunK, uSkyR, uSkyK; uniform sampler2D tN, tSky;\n#include <common>\n#include <fog_pars_fragment>
vec2 nn( vec2 p ) { return texture2D( tN, p ).xy * 2. - 1.; }
vec3 sky( vec3 d ) { float v = asin( clamp( d.y, 0.004, 1. ) ) / 1.5708; vec3 c = textureLod( tSky, vec2( .5 + atan( d.z, d.x ) / 6.28318, v ), 2.5 ).rgb; return min( c * c * uSkyR, vec3( 5. ) ) * uSkyK; }
void main() { vec3 V = cameraPosition - vW; float d = length( V ); V /= d; float t = uTime;
 vec2 n = nn( vW.xz / 19. + t * vec2( .013, .021 ) ) * .55 + nn( vW.zx / 47. - t * vec2( .011, .007 ) ) * .6 + nn( vW.xz / 7. + t * vec2( -.05, .03 ) ) * .45 * smoothstep( 260., 20., d ) + nn( vW.xz / 210. + t * .003 ) * .5;
 float sp = mix( .34, .12, smoothstep( 80., 1800., d ) ); vec3 N = normalize( vec3( n.x * sp, 1., n.y * sp ) ); vec3 R = reflect( - V, N ); R.y = abs( R.y ) + .015; R = normalize( R );
 float F = .02 + .98 * pow( 1. - max( dot( N, V ), 0. ), 5. ); F = min( F, .82 );
 vec3 deep = vec3( .006, .045, .062 ) + vec3( .010, .055, .050 ) * max( dot( N, uSunDir ), 0. ) * 2. * uSunK; vec3 c = mix( deep * min( uSkyK * 1.5, 1. ), sky( R ), F );
 vec3 H = normalize( V + uSunDir ); float nh = max( dot( N, H ), 0. ); float gl = pow( nh, 900. ) * 26. + pow( nh, 160. ) * 1.1; c += vec3( 1., .66, .36 ) * gl * uSunK * smoothstep( -.05, .05, uSunDir.y );
 gl_FragColor = vec4( c, 1. );\n#include <fog_fragment>\n}`,
  })
}

/** Camera-facing impostors, lit with their Blender-rendered normals. */
export function makeFoliage(atlasC, atlasN, meta) {
  const m = new THREE.MeshStandardMaterial({ map: atlasC, roughness: .9, alphaTest: .42, side: THREE.DoubleSide, envMapIntensity: .8 })
  const vp = `attribute vec3 iPos; attribute vec4 iUv; attribute vec4 iDim; varying vec2 vFu; varying vec3 vRt; varying vec3 vFw; uniform vec3 uCarPos; uniform float uTime;`
  const place = (right) => `
vec3 toC = cameraPosition - iPos; float dC = length( toC.xz ); vec3 fw = ${right ? 'uSunDir' : 'vec3( toC.x, 0., toC.z ) / max( dC, .01 )'}; fw.y = 0.; fw = normalize( fw ); vec3 rt = vec3( fw.z, 0., - fw.x );
float fade = iDim.z > .5 ? smoothstep( 95., 60., dC ) : 1.; float sway = sin( uTime * 1.7 + iPos.x * .7 + iPos.z ) * .012 * position.y * position.y * iDim.y;
transformed = iPos + rt * ( position.x * iDim.x * fade + sway ) + vec3( 0., ( position.y * iDim.y ) * fade - iDim.y * .02, 0. );
vFu = iUv.xy + vec2( iDim.w * ( position.x ) + .5, 1. - position.y ) * iUv.zw; vRt = rt; vFw = fw;`
  patch(m, {
    key: 'foliage', baked: 'vBake = vec4( iSun, 1., 1., iLamp );', uniforms: { tFn: { value: atlasN } }, vpars: vp + 'attribute float iSun, iTint, iLamp; varying float vTint; varying float vHg;',
    vert: place(false) + 'vTint = iTint; vHg = position.y;',
    pars: 'uniform sampler2D tFn; varying vec2 vFu; varying vec3 vRt, vFw; varying float vTint, vHg; float gTr;',
    normal: 'vec4 fn = texture2D( tFn, vFu ); vec3 q = fn.xyz * 2. - 1.; normal = normalize( ( viewMatrix * vec4( vRt * q.x + vec3( 0., 1., 0. ) * q.y + vFw * q.z, 0. ) ).xyz ); gTr = fn.a;',
    light: `{ float bk = pow( max( dot( normalize( vW - cameraPosition ), uSunDir ), 0. ), 3. ); reflectedLight.directDiffuse += diffuseColor.rgb * vec3( 1.5, 1.15, .45 ) * uSunK * gSun * ( .25 + 2.2 * bk ) * gTr; reflectedLight.indirectDiffuse *= .55 + .45 * vHg; reflectedLight.indirectSpecular *= .15; reflectedLight.directSpecular *= .2; }`,
  })
  const obc = m.onBeforeCompile
  m.onBeforeCompile = s => { obc(s); s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'diffuseColor *= texture2D( map, vFu, -.6 ); diffuseColor.rgb *= mix( vec3( .72, .82, .7 ), vec3( 1.28, 1.12, .92 ), vTint );') ; s.vertexShader = s.vertexShader.replace('attribute vec4 iUv;', 'attribute vec4 iUv; uniform vec3 uSunDir;') }
  const depth = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: atlasC } }, side: THREE.DoubleSide,
    vertexShader: `uniform vec3 uSunDir;\n${vp}\nvoid main() { vec3 transformed; ${place(true)} if ( iDim.z > .5 ) transformed = vec3( 0., -999., 0. ); transformed -= uSunDir * iDim.x * .55 * position.y; gl_Position = projectionMatrix * viewMatrix * vec4( transformed, 1. ); }`,
    fragmentShader: `uniform sampler2D map; varying vec2 vFu;\nvoid main() { if ( texture2D( map, vFu ).a < .4 ) discard; gl_FragColor = vec4( 1. ); }` })
  return { material: m, depth }
}

// Small car parts and the distant car are one mesh; COLOR_0.g * 16 is the part: paint, carbon, dark, glass, rim, tyre, disc, caliper, chrome, headlight, tail light
const PARTS = `uniform vec3 uPaint; uniform vec2 uPaintR; vec2 gPR;
const vec3 PC[11] = vec3[11]( vec3( .1 ), vec3( .004 ), vec3( .0015 ), vec3( .002 ), vec3( .042, .044, .048 ), vec3( .006 ), vec3( .25, .246, .23 ), vec3( .69, .246, .003 ), vec3( .58, .58, .60 ), vec3( .1 ), vec3( .03, 0., 0. ) );
const vec2 PR[11] = vec2[11]( vec2( .3, .5 ), vec2( .35, .1 ), vec2( .75, 0. ), vec2( .06, 0. ), vec2( .28, 1. ), vec2( .85, 0. ), vec2( .35, 1. ), vec2( .35, .2 ), vec2( .12, 1. ), vec2( .3, 0. ), vec2( .3, 0. ) );`
export function makeCarMaterials() {
  const P = o => new THREE.MeshPhysicalMaterial(o)
  const shared = { uCarLamp: { value: 0 }, uCarSun: { value: 1 }, uCarSky: { value: 1 }, uBrake: { value: 0 }, uDirt: { value: .15 }, uPaint: { value: new THREE.Color(.35, 0, 0) }, uPaintR: { value: new THREE.Vector2(.22, .5) } }
  const mk = (m, key, x = {}) => patch(m, { key, baked: 'attr', uniforms: shared, pars: 'uniform float uCarSun, uCarSky, uCarLamp, uBrake, uDirt; float gAO;' + (x.pars || ''), color: 'gAO = vBake.r; gSun = uCarSun; gSky = uCarSky * mix( .22, 1., gAO ); gLamp = uCarLamp * gAO * .6;' + (x.color || ''), emissive: x.emissive || '', normal: x.normal || '', rough: x.rough || '',
    light: `{ vec3 wn = normalize( ( vec4( normal, 0. ) * viewMatrix ).xyz ), r = reflect( normalize( vW - cameraPosition ), wn ); float up = .5 + .5 * wn.y; reflectedLight.indirectDiffuse += material.diffuseColor * vec3( 1., .8, .55 ) * uTunC.w * ( .25 + .5 * up ) * gAO;
float ndv = max( dot( wn, normalize( cameraPosition - vW ) ), 0. ); float fr = .04 + .96 * pow( 1. - ndv, 5. ); vec3 F0t = mix( vec3( .04 ), diffuseColor.rgb, metalnessFactor ); float L = lampReflect( vW, r, ${x.lr || '.02'} );
reflectedLight.indirectSpecular += ( F0t * .6 + fr ) * vec3( 1., .8, .55 ) * L * 9. * gAO;
float grd = smoothstep( .15, -.35, r.y ); reflectedLight.indirectSpecular *= mix( 1., .35, grd * gAO );
#ifdef USE_CLEARCOAT
clearcoatSpecularIndirect *= mix( 1., .22, grd ) * mix( .4, 1., gAO );
#endif
}` })
  const flake = `float fk = h21( floor( vL.xy * 900. ) + floor( vL.z * 900. ) ); vec3 fw = vec3( h21( floor( vL.xz * 700. ) ), h21( floor( vL.yz * 700. ) ), fk ) - .5; normal = normalize( normal + fw * .035 * smoothstep( 9., 2., length( vW - cameraPosition ) ) );`
  const M = {
    Paint: mk(P({ color: 0xa00404, metalness: .5, roughness: .32, clearcoat: 1, clearcoatRoughness: .03 }), 'paint', { pars: 'varying vec3 vL;', normal: flake }),
    Carbon: mk(P({ color: 0x0b0b0c, metalness: .1, roughness: .42, clearcoat: .6, clearcoatRoughness: .12 }), 'carbon', { pars: 'varying vec3 vL;', color: 'vec2 cw = fract( vL.xy * 90. + vL.z * 90. ); diffuseColor.rgb *= .75 + .6 * step( .5, abs( step( .5, cw.x ) - step( .5, cw.y ) ) ) * smoothstep( 9., 3., length( vW - cameraPosition ) );', lr: '.08' }),
    Glass: mk(P({ color: 0x050607, metalness: 0, roughness: .03, clearcoat: 1, clearcoatRoughness: .0, specularIntensity: 1 }), 'glass'),
    Parts: mk(new THREE.MeshStandardMaterial({ metalness: 1 }), 'parts', { lr: 'gPR.x * .6', pars: PARTS, color: 'int pid = int( vBake.g * 16. + .5 ); gPR = PR[ pid ]; diffuseColor.rgb = pid == 0 ? uPaint : PC[ pid ]; if ( pid == 0 ) gPR = uPaintR;', rough: 'roughnessFactor = gPR.x;', normal: 'metalnessFactor = gPR.y;',
      emissive: 'if ( pid == 10 ) totalEmissiveRadiance += vec3( 1., .035, .02 ) * mix( 2.2, 11., uBrake ); if ( pid == 9 ) totalEmissiveRadiance += vec3( 5.5, 6., 7. );' }),
    Lens: P({ color: 0x111114, roughness: .03, clearcoat: 1, transparent: true, opacity: .22, depthWrite: false }),
  }
  for (const k of ['Paint', 'Carbon']) { const o = M[k].onBeforeCompile; M[k].onBeforeCompile = s => { o(s); s.vertexShader = s.vertexShader.replace('varying vec4 vBake;', 'varying vec4 vBake; varying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = ( modelMatrix * vec4( position, 1. ) ).xyz; vL = position * vec3( length( modelMatrix[0].xyz ), length( modelMatrix[1].xyz ), length( modelMatrix[2].xyz ) );') } }
  return { M, shared }
}
