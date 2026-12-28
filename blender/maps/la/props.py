"""Instanced trackside props: prototypes -> blender/out/props.glb, placement -> public/assets/props.json {kind: [[x,y,z,yaw,scale,sun],...]} (three.js axes).
Prototypes stand on the ground at the origin and face three.js +Z (Blender -Y). Run after atlas.py and world.py."""
from layout import *
import json, landmarks
from landmarks import tmat
from scipy.interpolate import LinearNDInterpolator
r = np.random.default_rng(5); reset(); PROTO = {}; J = {}; Z_ = np.load(os.path.join(RAW, 'terrain.npz')); surf = LinearNDInterpolator(Z_['pts'], Z_['z']); LM = json.load(open(os.path.join(RAW, 'landmarks.json'))); INFO = LM['info']; KO = np.array(LM['keepout'])
gz = lambda x, y: float(surf(np.array([[x, y]]))[0])
PAL = []; PM = mat('PropPalette', rough=.6); _nt = PM.node_tree; _b = _nt.nodes['Principled BSDF']; _im = [bpy.data.images.new(n, 64, 64) for n in ('pal_c', 'pal_mr')]; _im[1].colorspace_settings.name = 'Non-Color'
_t = []
for _i in _im: _k = _nt.nodes.new('ShaderNodeTexImage'); _k.image = _i; _t.append(_k)
_s = _nt.nodes.new('ShaderNodeSeparateColor'); _nt.links.new(_t[0].outputs[0], _b.inputs['Base Color']); _nt.links.new(_t[1].outputs[0], _s.inputs[0]); _nt.links.new(_s.outputs[1], _b.inputs['Roughness']); _nt.links.new(_s.outputs[2], _b.inputs['Metallic'])
def pal_uv(m):                                            # plain materials share one palette texture (8 x 8 cells) => one draw call
    if m.name not in PAL: PAL.append(m.name)
    i = PAL.index(m.name); return ((i % 8+.5)/8, (i//8+.5)/8)
def pal_write():
    sr = lambda x: 12.92*x if x < .0031308 else 1.055*x**(1/2.4)-.055; A = np.ones((2, 64, 64, 4), np.float32)
    for i, n in enumerate(PAL):
        b = bpy.data.materials[n].node_tree.nodes['Principled BSDF']; c = b.inputs['Base Color'].default_value; y, x = i//8*8, i % 8*8; A[0, y:y+8, x:x+8, :3] = [sr(v) for v in c[:3]]; A[1, y:y+8, x:x+8, :3] = (1, b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value)
    for q, im in zip(A, _im): im.pixels.foreach_set(q.ravel()); im.update(); im.pack()
class Geo:
    def __init__(s): s.V = []; s.F = []; s.U = []; s.M = []; s.S = []; s.mats = []
    def add(s, V, F, m, U=None, smooth=False):
        if m not in s.mats: s.mats.append(m)
        k = len(s.V); s.V += [tuple(map(float, v)) for v in V]; s.F += [tuple(k+i for i in f) for f in F]; s.U += [tuple(u) for u in U] if U is not None else [(v[0]+v[1], v[2]) for v in V]; s.M += [s.mats.index(m)]*len(F); s.S += [smooth]*len(F)
    def box(s, c, h, m, rot=0., taper=1.):
        ca, sa = math.cos(rot), math.sin(rot); q = [(c[0]+(a*k*h[0])*ca-(b*k*h[1])*sa, c[1]+(a*k*h[0])*sa+(b*k*h[1])*ca, c[2]+z*h[2]) for z, k in ((-1, 1), (1, taper)) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): s.add([q[i] for i in f], [(0,1,2,3)], m)
    def cyl(s, a, b, r0, r1, m, n=6, cap=False, smooth=True):
        a, b = Vector(a), Vector(b); t = (b-a).normalized(); u = t.orthogonal().normalized(); w = t.cross(u); V = [p+(u*math.cos(k/n*2*math.pi)+w*math.sin(k/n*2*math.pi))*q for p, q in ((a, r0), (b, r1)) for k in range(n)]; s.add(V, [(k, (k+1) % n, (k+1) % n+n, k+n) for k in range(n)], m, None, smooth)
        if cap: s.add(V[:n], [tuple(range(n))[::-1]], m); s.add(V[n:], [tuple(range(n))], m)
    def panel(s, x0_, x1_, z0, z1, y, m, uv, back=None):
        """textured board facing -Y; uv = (u0,v0,u1,v1) in 1/16 atlas units"""
        a, b, c, d = uv[0]/32, uv[1]/16, uv[2]/32, uv[3]/16; e = .0010; q = [(x0_, y, z0), (x1_, y, z0), (x1_, y, z1), (x0_, y, z1)]; s.add(q, [(0,1,2,3)], m, [(a+e, b+e), (c-e, b+e), (c-e, d-e), (a+e, d-e)])
        if back is not None: s.add([(p[0], p[1]+.03, p[2]) for p in q], [(3,2,1,0)], back)
    def done(s, name, ao=None):
        for f, mi in zip(s.F, s.M):
            m = s.mats[mi]; bs = m.node_tree.nodes['Principled BSDF']
            if not bs.inputs['Base Color'].links and bs.inputs['Emission Strength'].default_value <= 0 or m.name[:6] == 'Cloth0': 
                for i in f: s.U[i] = pal_uv(m)
        keep = [m for m in s.mats if m.name not in PAL]; s.M = [len(keep) if s.mats[i].name in PAL else keep.index(s.mats[i]) for i in s.M]; s.mats = keep+[PM]*(max(s.M) == len(keep))
        o = mesh_obj(name, s.V, s.F, s.mats, s.M); me = o.data; me.polygons.foreach_set('use_smooth', s.S); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(s.U, np.float32)[li].ravel())
        a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); z = np.array(s.V)[:, 2]; c = np.ones((len(z), 4), np.float32); c[:, 1] = (.65+.35*np.clip(z/.8, 0, 1)) if ao is None else ao; a.data.foreach_set('color', c.ravel()); me.color_attributes.active_color_index = 0; PROTO[name] = o; J[name] = []; return o
steel = mat('PropSteel', (.42,.43,.44), 0.9, .42); dark = mat('PropDark', (.025,.026,.03), rough=.6); white = mat('PropWhite', (.74,.73,.70), rough=.5); red = mat('PropRed', (.50,.022,.018), rough=.5); rubber = mat('Rubber', (.018,.018,.019), rough=.9); signs = tmat('Signs', 'signs', rough=.55); lamp = mat('WindowLamp', (.9,.75,.5), emit=(1,.68,.36), estr=9.); rlamp = mat('WindowRed', (.5,.02,.01), emit=(1,.05,.02), estr=7.)
# ---- rocks: fractured (plane-cut) and displaced boulders
rockm = tmat('Rock', 'rockt', rough=.95)
for k, (sx, sy, sz, tri) in enumerate(((1.25,.95,.80,220), (.95,1.1,1.05,200), (1.7,1.05,.55,210))):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.); V = np.array([v.co[:] for v in bm.verts]); q = np.random.default_rng(30+k)
    for _ in range(15): n = q.normal(size=3); n /= np.linalg.norm(n); d = V@n; lim = q.uniform(.62, .92); V -= np.maximum(0, d-lim)[:, None]*n*.94
    V *= 1+.10*fbm(V[:, 0]+V[:, 2]*.7+k*7, V[:, 1]-V[:, 2]*.6, 1.6, 4, 40+k)[:, None]+.03*fbm(V[:, 0]*3+V[:, 2]*2, V[:, 1]*3+V[:, 2], 1.5, 3, 50+k)[:, None]; V *= [sx, sy, sz]; V[:, 2] += sz*.62
    for v, p in zip(bm.verts, V): v.co = p
    me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('r', me); bpy.context.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tri/len(me.polygons); apply_mods(o); me = o.data; G = Geo(); nn = np.array([v.normal[:] for v in me.vertices])
    for f in me.polygons:                                 # box-projected uv in metres / 2.5
        ax = int(np.argmax(np.abs(f.normal))); vs = [me.vertices[i].co[:] for i in f.vertices]; G.add(vs, [(0, 1, 2)], rockm, [(v[(ax+1) % 3]/2.5, v[(ax+2) % 3]/2.5) for v in vs], True)
    bpy.data.objects.remove(o); o = G.done(f'rock{k}'); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); KN = cKDTree(np.array([v[:] for v in np.array([v.co[:] for v in me.vertices])])); vn = nn[KN.query(np.array([v.co[:] for v in bm.verts]))[1]]; bm.free(); fnn = np.array([f.normal[:] for f in o.data.polygons]).repeat(3, 0); mixn = vn[[l.vertex_index for l in o.data.loops]]*.45+fnn*.55; o.data.normals_split_custom_set((mixn/np.linalg.norm(mixn, axis=1, keepdims=True)).tolist())
# ---- signs
for nm, u in (('chevron_l', (0,12,4,16)), ('chevron_r', (4,12,8,16)), ('board100', (8,12,12,16)), ('board50', (12,12,16,16))):
    G = Geo(); w = .62 if nm[0] == 'c' else .6; zc = 1.55 if nm[0] == 'c' else 1.9; G.box((0, .03, zc), (w+.03, .025, w+.03), dark); G.panel(-w, w, zc-w, zc+w, -.002, signs, u); [G.cyl((x, .08, -.3), (x, .08, zc+w*.8), .032, .032, steel, 6) for x in (-w*.6, w*.6)]; G.done(nm)
BR = [(0,10,8,12), (8,10,16,12), (0,8,8,10), (8,8,16,10), (0,2,8,4), (8,2,16,4)]
for k, u in enumerate(BR):
    G = Geo(); G.box((0, .05, 1.02), (3.04, .04, .80), white); G.panel(-3, 3, .26, 1.78, .005, signs, u); [G.box((x, .22, .5), (.04, .12, .8), steel) for x in (-2.4, 0, 2.4)]; G.done(f'banner{k}')
BB = ((16,5,24,10), (24,5,32,10), (16,0,24,5), (24,0,32,5))
for k, u in enumerate(BB):                                # billboards 11 x 6.9 m on a monopole with catwalk and lamps
    G = Geo(); w, z0, z1 = 5.5, 7.2, 14.07; G.box((0, .45, (z0+z1)/2), (w+.12, .28, (z1-z0)/2+.12), dark); G.panel(-w, w, z0, z1, .15, signs, u); G.cyl((0, .6, -1), (0, .6, z0+1), .48, .42, steel, 10); G.box((0, .5, z0-.35), (w*.9, .12, .16), steel); G.box((0, -.45, z0-.28), (w, .45, .04), steel)
    for x in (-3.9, -1.3, 1.3, 3.9): G.cyl((x, .2, z0-.3), (x, -1.5, z0-.25), .03, .03, steel, 4); G.box((x, -1.5, z0-.15), (.4, .10, .07), lamp)
    G.panel(-w, w, z0, z1, .76, signs, BB[(k+1) % 4]); q = G.F.pop(); G.F.append(q[::-1]); G.done(f'billboard{k}')
FW = ((16,13,24,16), (24,13,32,16), (16,10,24,13), (24,10,32,13))
for k, (a, b) in enumerate(((0, 1), (2, 3), (3, 1))):     # overhead freeway sign bridge, steel monotube
    G = Geo(); X_ = 15.0
    for sg in (1, -1): G.cyl((sg*X_, 0, -.6), (sg*X_, 0, 7.6), .30, .26, steel, 10); G.cyl((sg*X_, 0, 7.6), (sg*(X_-1.1), 0, 8.5), .26, .24, steel, 10)
    G.cyl((-X_+1.1, 0, 8.5), (X_-1.1, 0, 8.5), .24, .24, steel, 10)
    for x, u in ((-5.9, FW[a]), (5.9, FW[b])): G.box((x, -.36, 8.45), (4.85, .04, 1.83), steel); G.panel(x-4.8, x+4.8, 6.65, 10.25, -.41, signs, u); G.box((x, -1.25, 6.55), (4.5, .06, .05), steel); [G.box((x+q, -1.25, 6.68), (.45, .14, .07), dark) for q in (-2.6, 2.6)]; [G.cyl((x+q, -.3, 6.7), (x+q, -1.25, 6.55), .03, .03, steel, 4) for q in (-4, 0, 4)]
    G.done(f'freeway{k}')
# ---- street lamp (arm towards the road = -Y)
G = Geo(); G.cyl((0, 0, -.3), (0, 0, .9), .13, .11, dark, 8); G.cyl((0, 0, .9), (0, 0, 7.6), .085, .055, dark, 8); arc = [(0, -1.9*math.sin(a), 7.6+.75*(1-math.cos(a))*0+.8*math.sin(a)) for a in np.linspace(0, math.pi/2, 6)]
for a, b in zip(arc, arc[1:]): G.cyl(a, b, .05, .045, dark, 6)
G.box((0, -2.25, 8.38), (.16, .42, .055), dark, 0, .8); G.box((0, -2.25, 8.315), (.125, .34, .012), lamp); G.cyl((0, 0, 3.0), (0, 0, 3.12), .12, .12, dark, 8); G.done('streetlamp')
# ---- traffic light on a mast arm over the road (arm towards -Y)
glight = mat('WindowGreen', (.02,.4,.15), emit=(.10,1.5,.55), estr=5.); yel = mat('PropYellow', (.50,.29,.02), rough=.5); alu = mat('PropAlu', (.36,.37,.37), .6, .45)
G = Geo(); G.cyl((0, 0, -.3), (0, 0, 9.2), .13, .09, alu, 8); G.cyl((0, 0, 6.3), (0, -8.6, 6.9), .10, .055, alu, 8); G.cyl((0, 0, 9.2), (0, -2.6, 9.7), .05, .04, alu, 6); G.box((0, -2.9, 9.68), (.14, .40, .05), alu); G.box((0, -2.9, 9.62), (.10, .30, .012), lamp); G.box((0, 0, .5), (.24, .24, .5), alu)
def signal(x, y, z):
    G.box((x, y, z), (.20, .16, .52), yel)
    for k, m in ((1, dark), (0, dark), (-1, glight)): G.cyl((x-.21, y, z+k*.33), (x-.23, y, z+k*.33), .125, .125, m, 10, True); G.cyl((x-.2, y, z+k*.33), (x-.42, y, z+k*.33+.0), .15, .15, yel, 8)
signal(0, -8.4, 6.75); signal(0, -5.0, 6.5); signal(-.05, -.28, 3.4); G.V += []; n0 = len(G.V)
G.add([(-.05, -4.4, 5.95), (-.05, -1.6, 5.95), (-.05, -1.6, 6.52), (-.05, -4.4, 6.52)][::-1], [(0, 1, 2, 3)], signs, [(16/32-.001, 0.124), (8/32+.001, .124), (8/32+.001, .001), (16/32-.001, .001)][::1]); G.done('traffic')
# ---- timber power pole with cross-arms and transformer (arms along X)
pw = mat('PoleWood', (.13,.085,.055), rough=.95); ins = mat('Insulator', (.35,.36,.33), rough=.3); G = Geo(); G.cyl((0, 0, -.8), (0, 0, 11.4), .17, .12, pw, 7); [G.box((0, 0, z), (w, .05, .06), pw) for z, w in ((10.0, 1.35), (8.9, 1.0))]; [G.cyl((x, 0, 10.05), (x, 0, 10.25), .05, .04, ins, 5, True) for x in (-1.15, -.5, .5, 1.15)]; [G.cyl((s_*.9, 0, 10.0), (0, 0, 9.3), .02, .02, steel, 4) for s_ in (-1, 1)]; G.cyl((.38, 0, 7.4), (.38, 0, 8.4), .24, .24, alu, 9, True); G.done('powerpole')
# ---- lifeguard tower (ramp towards +Y, windows to the sea = -Y)
lg = mat('LifeBlue', (.20,.42,.55), rough=.7); G = Geo(); [G.cyl((x, y, -1), (x, y, 1.9), .07, .07, white, 5) for x in (-1.5, 1.5) for y in (-1.5, 1.5)]; G.box((0, 0, 1.95), (2.2, 2.1, .06), white); G.box((0, .2, 3.05), (1.35, 1.35, 1.05), lg); G.box((0, -1.17, 3.35), (1.15, .02, .5), dark); [G.box((q*1.37, .2, 3.35), (.02, .9, .45), dark) for q in (-1, 1)]; G.box((0, .1, 4.18), (1.9, 1.95, .07), white); [G.box((q*2.15, 0, 2.55), (.03, 2.1, .04), white) for q in (-1, 1)]; G.box((0, -2.08, 2.55), (2.15, .03, .04), white); [G.box((x, y, 2.3), (.03, .03, .3), white) for x in (-2.15, 2.15) for y in (-2.05, -1, 0, 1, 2.05)]
G.add([(.8, 2.1, 1.95), (1.9, 2.1, 1.95), (1.9, 7, .1), (.8, 7, .1)][::-1], [(0, 1, 2, 3)], white); G.cyl((1.7, 1.2, 4.2), (1.7, 1.2, 5.9), .025, .025, white, 4); G.add([(1.7, 1.2, 5.9), (2.6, 1.2, 5.8), (2.6, 1.2, 5.3), (1.7, 1.2, 5.35)], [(0, 1, 2, 3), (3, 2, 1, 0)], red); G.done('lifeguard')
# ---- beach umbrella with towel
for k, (c1, c2) in enumerate(((red, white), (yel, lg))):
    G = Geo(); G.cyl((0, 0, -.2), (0, 0, 2.1), .025, .02, white, 4); n = 10; [G.add([(0, 0, 2.35), (1.25*math.cos(a), 1.25*math.sin(a), 1.9), (1.25*math.cos(b), 1.25*math.sin(b), 1.9)], [(0, 1, 2), (2, 1, 0)], (c1, c2)[i % 2]) for i in range(n) for a, b in [(i/n*2*math.pi, (i+1)/n*2*math.pi)]]; G.box((1.2, .2, .04), (.45, .95, .03), c1); G.done(f'umbrella{k}')
# ---- parked cars, about 330 triangles each: cross-sections lofted along the length (front = -Y)
cglass = mat('CarGlass', (.015,.02,.026), .3, .06); chrome = mat('PropChrome', (.62,.63,.65), 1., .2); tail = mat('CarTail', (.30,.012,.01), rough=.3); headl = mat('CarHead', (.70,.70,.66), rough=.15)
def car(name, col, L=4.6, W=1.82, H=1.42, hood=.30, trunk=.20, belt=.88, truck=False, conv=False, fins=False):
    G = Geo(); P_ = mat('CarPaint_'+name, col, .35, .28); h = L/2; w = W/2; low = .24
    disc = lambda x, y, z, r_, m, n, q: G.add([(x, y+q*r_*math.cos(t), z+r_*math.sin(t)) for t in np.linspace(0, 2*math.pi, n, endpoint=False)], [tuple(range(n))], m)
    st = [(-h, .52, .78), (-h+.10, .30, .92), (-h+.55, low, .98), (-h+L*hood, low, 1.), (0, low, 1.), (h-L*trunk, low, 1.), (h-.35, low, .98), (h-.06, .32, .93), (h, .50, .84)]; top = [.66, .74, .80, belt, belt, belt, belt-.02+(.12 if fins else 0), belt-.05+(.16 if fins else 0), belt-.10+(.1 if fins else 0)]
    ring = lambda y, z0, k, z1: [(-w*k*.88, y, z0), (-w*k, y, z0+.22), (-w*k, y, z1-.12), (-w*k*.93, y, z1), (w*k*.93, y, z1), (w*k, y, z1-.12), (w*k, y, z0+.22), (w*k*.88, y, z0)]
    V = [p for (y, z0, k), z1 in zip(st, top) for p in ring(y, z0, k, z1)]; G.add(V, [(i*8+j, (i+1)*8+j, (i+1)*8+j+1, i*8+j+1) for i in range(len(st)-1) for j in range(7)], P_, None, False); G.add(V[:8], [(0,1,2,3,4,5,6,7)], P_); G.add(V[-8:], [(7,6,5,4,3,2,1,0)], P_)
    a, b = -h+L*hood, h-L*trunk; rf, rb = a+.75, (b-.62 if not truck else a+2.0); b = b if not truck else rb+.18
    if conv: G.add([(-w*.84, a, belt), (w*.84, a, belt), (w*.74, a+.5, belt+.42), (-w*.74, a+.5, belt+.42)], [(0,1,2,3), (3,2,1,0)], cglass); G.box((0, (a+b)/2+.25, belt+.01), (w*.80, (b-a)/2-.35, .015), dark); [G.box((q*w*.4, a+1.35+e, belt+.12), (w*.28, .10, .22), mat('CarSeat', (.36,.12,.05), rough=.8)) for q in (-1, 1) for e in (0, .85)]
    else:
        A = [(-w*.90, a, belt), (w*.90, a, belt), (w*.90, b, belt), (-w*.90, b, belt)]; B = [(-w*.70, rf, H), (w*.70, rf, H), (w*.70, rb, H), (-w*.70, rb, H)]; G.add(A+B, [(0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], cglass); G.add([(x, y, z+.012) for x, y, z in B], [(0,1,2,3)], P_)
        for k in range(4): G.cyl(A[k], B[k], .045, .04, P_, 4)
        [G.cyl((q*w*.90, (a+b)/2, belt), (q*w*.70, (rf+rb)/2, H), .04, .035, P_, 4) for q in (-1, 1)]
    if truck: G.box((0, (b+h)/2-.05, belt+.005), (w*.78, (h-b)/2-.15, .01), dark)
    for q in (-1, 1):
        for y in (-h+L*.19, h-L*.21): G.cyl((q*(w-.20), y, .33), (q*(w+.005), y, .33), .335, .335, rubber, 8, True); disc(q*(w+.012), y, .33, .20, chrome, 7, q); disc(q*(w-.004), y, .36, .40, dark, 9, q)
        G.box((q*w*.66, -h+.02, .64), (.17, .05, .08), headl); G.box((q*w*.68, h-.03, .72), (.16, .05, .07), tail)
    G.box((0, -h-.02, .42), (w*.86, .06, .07), chrome if fins or conv else dark); G.box((0, h+.02, .44), (w*.86, .06, .07), chrome if fins or conv else dark); G.done(name)
car('car_sedan', (.55,.55,.53)); car('car_dark', (.02,.022,.03), 4.75, 1.88, 1.66, .24, .06, .98); car('car_classic', (.10,.38,.36), 5.3, 1.98, 1.38, .32, .27, .86, fins=True); car('car_conv', (.50,.03,.02), 4.7, 1.82, 1.3, .36, .24, .84, conv=True); car('car_pickup', (.52,.30,.07), 5.3, 1.95, 1.72, .24, .34, 1.0, truck=True)
# ---- start gantry, spans the road along X; front (-Y) faces oncoming cars
G = Geo(); X_ = 14.6
for sg in (1, -1):
    for a, b in ((-.45,-.45), (.45,-.45), (.45,.45), (-.45,.45)): G.cyl((sg*X_+a, b, -.5), (sg*X_+a, b, 9.0), .07, .07, steel, 6)
    for k in range(8):
        z = .3+k*1.05; s_ = 1 if k % 2 else -1
        for a, b in (((-.45*s_, -.45), (.45*s_, -.45)), ((-.45*s_, .45), (.45*s_, .45)), ((-.45, -.45*s_), (-.45, .45*s_)), ((.45, -.45*s_), (.45, .45*s_))): G.cyl((sg*X_+a[0], a[1], z), (sg*X_+b[0], b[1], z+1.05), .035, .035, steel, 3)
    G.box((sg*X_, 0, .35), (.75, .75, .38), white); G.panel(sg*X_-.6, sg*X_+.6, 1.2, 6.0, -.53, signs, (8.2,.1,8.6,.3), dark)
for y_ in (-.45, .45):
    for z in (6.35, 9.0): G.cyl((-X_-.45, y_, z), (X_+.45, y_, z), .07, .07, steel, 6)
for k in range(28): x = -X_+k*1.043; s_ = 1 if k % 2 else -1; G.cyl((x, .45, 7.67-1.3*s_), (x+1.043, .45, 7.67+1.3*s_), .035, .035, steel, 3); G.cyl((x, -.45, 9.0), (x+1.043, .45, 9.0), .03, .03, steel, 3)
G.panel(-11.5, 11.5, 6.75, 9.95, -.56, signs, (0,5.6,16,8), dark); G.panel(-11.5, 11.5, 6.0, 6.75, -.56, signs, (0,4,16,5.5), dark); G.add([(11.5, .56, 6.75), (-11.5, .56, 6.75), (-11.5, .56, 9.95), (11.5, .56, 9.95)], [(0,1,2,3)], signs, [(0, .35), (.5, .35), (.5, .5), (0, .5)]); G.add([(11.5, .53, 6.75), (-11.5, .53, 6.75), (-11.5, .53, 9.95), (11.5, .53, 9.95)], [(3,2,1,0)], dark)
for k in range(5):
    x = (k-2)*1.15; G.box((x, -.75, 5.62), (.42, .10, .46), dark)
    for zz in (5.42, 5.84): G.cyl((x, -.84, zz), (x, -.90, zz), .155, .155, rlamp, 10, True); G.cyl((x, -.85, zz), (x, -1.0, zz+.0), .185, .185, dark, 10)
    G.cyl((x, -.7, 6.05), (x, -.5, 6.4), .04, .04, steel, 4)
for x in np.linspace(-10, 10, 9): G.box((x, -.95, 10.22), (.32, .12, .16), dark); G.box((x, -1.06, 10.16), (.27, .015, .11), lamp); G.cyl((x, -.8, 10.1), (x, -.5, 9.1), .03, .03, steel, 4)
G.done('gantry')
# ---- tyre stack 2.1 m wide
G = Geo()
for a in range(3):
    for k in range(3):
        n = 6; prof = [(.31, .0), (.355, .11), (.31, .225), (.17, .205)]; m = [rubber, white, red][0 if k < 2 else 1+(a % 2)]; j = r.normal(0, .012, 2); V = [((a-1)*.70+j[0]+q*math.cos(t), j[1]+q*math.sin(t), k*.35+z*1.55) for t in np.linspace(0, 2*np.pi, n, endpoint=False) for q, z in prof[:3+(k == 2)]]; np_ = 3+(k == 2); G.add(V, [(i*np_+p, ((i+1) % n)*np_+p, ((i+1) % n)*np_+p+1, i*np_+p+1) for i in range(n) for p in range(np_-1)], m, None, True)
G.done('tyres')
# ---- flag pole
for k, m in enumerate((mat('ClothRed', (.50,.03,.03), rough=.9), mat('ClothBlue', (.03,.09,.26), rough=.9))):
    G = Geo(); G.cyl((0, 0, -.3), (0, 0, 8.2), .05, .035, white, 6); nx, nz = 9, 4; V = [(.05+1.05*i/nx, .13*math.sin(i*1.05+k)*i/nx*1.3, 8.0-2.9*j/nz-.12*(i/nx)**2) for i in range(nx+1) for j in range(nz+1)]; F = [(i*(nz+1)+j, i*(nz+1)+j+1, (i+1)*(nz+1)+j+1, (i+1)*(nz+1)+j) for i in range(nx) for j in range(nz)]; G.add(V, F, m, None, True); G.add([(v[0], v[1]+.004, v[2]) for v in V], [f[::-1] for f in F], m, None, True); G.done(f'flag{k}', 1.)
# ---- spectators: a 4.4 m row of eight
CL = [mat(f'Cloth{i}', c, rough=.9) for i, c in enumerate(((.55,.52,.47), (.42,.04,.03), (.03,.08,.22), (.55,.33,.04), (.03,.032,.04), (.05,.20,.16)))]; skin = [mat('Skin0', (.48,.27,.17), rough=.7), mat('Skin1', (.20,.10,.06), rough=.7)]; hair = mat('Hair', (.035,.022,.014), rough=.9)
for k in range(2):
    G = Geo()
    for i in range(8):
        x = (i-3.5)*.56+r.normal(0, .05); y = r.normal(0, .06); h = r.uniform(.90, 1.06); sk = skin[int(r.random() < .3)]; to = CL[r.integers(6)]; le = CL[r.choice([2, 4, 4, 0])]; up_ = r.random() < .35
        [G.cyl((x+q*.09, y, 0), (x+q*.09, y, .86*h), .06, .085, le, 4, False, True) for q in (-1, 1)]; G.box((x, y, 1.14*h), (.15, .10, .30*h), to, 0, 1.25); G.cyl((x, y, 1.42*h), (x, y, 1.54*h), .05, .05, sk, 4); G.box((x, y-.01, 1.62*h), (.075, .09, .11), sk, 0, .85); G.box((x, y+.015, 1.70*h), (.088, .10, .055), hair if r.random() < .7 else to, 0, .8)
        for q in (-1, 1):
            e = (x+q*.27, y-.10, 1.72*h) if up_ else (x+q*.24, y-.10, 1.08*h); g = (x+q*.24, y-.12, 2.02*h) if up_ else (x+q*.13, y-.32, 1.16*h); G.cyl((x+q*.20, y, 1.40*h), e, .05, .04, to, 4); G.cyl(e, g, .038, .032, sk, 4)
    G.done(f'crowd{k}')
# ---- boats (bow towards -Y, waterline at z = 0)
def hull(G, L, B, D, m, stripe, deck, tr=.72):
    st = 12; V = []
    for i in range(st):
        t = i/(st-1); y = L*(.5-t); b = B/2*(tr+(1-tr)*math.sin(min(t*2.2, 1)*math.pi/2))*(1-max(0, (t-.42)/.58)**2.3); sh = D*(.92+.35*t*t); kz = -D*.45*(1-max(0, (t-.7)/.3)**2*1.3); rake = (0 if t < .8 else (t-.8)*L*.30); V += [(sx*b*w, y-rake*z_, z0+(sh-z0)*z_) for z0 in (kz,) for sx, w, z_ in ((0, 0, 0), (1, .62, .22), (1, .90, .52), (1, .97, .84), (1, 1., 1.))]
    n = 5; F = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(st-1) for j in range(n-1)]; a = [f for f in F if f[0] % n != 3]; c = [f for f in F if f[0] % n == 3]; W = [(-x, y, z) for x, y, z in V]
    for fs, mm in ((a, m), (c, stripe)): G.add(V, fs, mm, None, True); G.add(W, [f[::-1] for f in fs], mm, None, True)
    for i in range(st-1): p, q = V[i*n+4], V[(i+1)*n+4]; G.add([(p[0]*.97, p[1], p[2]-.05), (q[0]*.97, q[1], q[2]-.05), (-q[0]*.97, q[1], q[2]-.05), (-p[0]*.97, p[1], p[2]-.05)], [(0,1,2,3)], deck)
    G.add([V[j] for j in range(5)]+[W[j] for j in range(4, 0, -1)], [tuple(range(8, -1, -1))], m)
hw, hn, hr, teak = mat('HullWhite', (.72,.72,.70), rough=.22), mat('HullNavy', (.018,.035,.09), rough=.2), mat('HullRed', (.36,.03,.025), rough=.35), mat('Teak', (.30,.18,.095), rough=.8); sail = mat('Sail', (.78,.75,.68), rough=.9); cover = mat('SailCover', (.03,.07,.17), rough=.9)
def sailer(name, L, hm, ms, sails=False):
    G = Geo(); B = L*.30; D = L*.105; hull(G, L, B, D, hm, ms, teak); dz = D*1.0; G.box((0, -L*.02, dz+.20), (B*.27, L*.17, .24), hw, 0, .82); G.box((0, -L*.02, dz+.24), (B*.262, L*.13, .09), dark, 0, .9); G.box((0, L*.31, dz-.02), (B*.24, L*.12, .05), dark); H_ = L*1.22; my = -L*.08; G.cyl((0, my, dz), (0, my, dz+H_), .07, .05, steel, 6); bz = dz+1.35; G.cyl((0, my, bz), (0, L*.33, bz+.1), .05, .05, steel, 5)
    [G.cyl(a, b, .012, .012, steel, 3) for a, b in (((0, my, dz+H_), (0, -L*.55, D*1.25)), ((0, my, dz+H_), (0, L*.48, dz)), ((0, my, dz+H_*.96), (B*.46, my+.2, dz)), ((0, my, dz+H_*.96), (-B*.46, my+.2, dz)))]; G.cyl((-B*.27, my, dz+H_*.55), (B*.27, my, dz+H_*.55), .025, .025, steel, 4)
    if sails:
        def tri(a, b, c, bulge):                          # curved triangular sail
            a, b, c = map(np.array, (a, b, c)); n = 7; V = []; F = []; rows = []
            for i in range(n+1):
                row = []
                for j in range(n+1-i): u, v = i/n, j/n; row.append(len(V)); V.append(a*(1-u-v)+c*u+b*v+np.array([bulge*4*v*(1-u-v)*(1-u)+bulge*.5*v, 0, 0]))
                rows.append(row)
            for i in range(n):
                for j in range(len(rows[i+1])): F.append((rows[i][j], rows[i][j+1], rows[i+1][j])); 
                for j in range(len(rows[i+1])-1): F.append((rows[i][j+1], rows[i+1][j+1], rows[i+1][j]))
            G.add(V, F, sail, None, True); G.add([v+[.01, 0, 0] for v in V], [f[::-1] for f in F], sail, None, True)
        tri((0, my+.08, bz+.12), (0, L*.33, bz+.2), (0, my+.08, dz+H_*.98), L*.07); tri((0, -L*.53, D*1.35), (0, my+L*.06, bz-.3), (0, my-.1, dz+H_*.90), L*.07)
    else: G.cyl((0, my+.1, bz+.16), (0, L*.32, bz+.24), .17, .10, cover, 6, True)
    G.done(name, 1.)
sailer('sailboat0', 9.5, hw, hn); sailer('sailboat1', 8.2, hn, hw); sailer('yacht', 13., hw, hn, True)
G = Geo(); hull(G, 5.6, 1.9, .75, mat('HullBlue', (.03,.16,.30), rough=.4), hw, teak, .8); G.box((0, .5, 1.15), (.45, .5, .55), hw, 0, .9); G.box((0, .5, 1.42), (.46, .46, .14), dark, 0, .97); G.box((0, .5, 1.74), (.55, .62, .04), hr); [G.box((0, y, .62), (.75, .13, .03), teak) for y in (-.9, 1.6)]; G.done('fishingboat', 1.)

# ================================================================== placement
def put(k, x, y, z, yaw, sc=1., sun=None): J[k].append([round(float(x), 2), round(float(z), 2), round(float(-y), 2), round(float(yaw), 3), round(float(sc), 3), round(float(sunvis(x, y, z+1.2)[0]) if sun is None else sun, 2)])
face = lambda f: math.atan2(f[0], -f[1])                  # yaw that turns the front towards f
rows_ = lambda i, l: at(i, l, 0)
put('gantry', *P[2, :2], P[2, 2], face(-T[2]))
for sg in (1, -1):                                        # chevrons, tyre walls and hoardings on the outside of the corners
    for a, b in runs((sg*K > 1/190) & ~TUN & ~BRI):
        R = 1/np.abs(K[a:b]).max(); tight = R < 110; step = 5 if tight else 9
        for i in range(a, b, step): p = P[i]-LN[i]*sg*14.6; d_ = -T[i]*.80+LN[i]*sg*.42; put('chevron_l' if sg > 0 else 'chevron_r', p[0], p[1], gz(*p[:2]), face(d_))
        if tight:
            for i in range(a+4, b-6): p = rows_(i, -sg*13.35); put('tyres', p[0], p[1], p[2]-.12, math.atan2(T[i, 1], T[i, 0]), 1.)
for i0, sd_ in ((690, -1), (2040, -1)):                   # 100 / 50 boards before the braking corners
    for k, m in (('board100', 50), ('board50', 25)):
        for sg in (1, -1): p = at(i0-m, sg*13.9, 0); put(k, p[0], p[1], gz(*p[:2]), face(-T[i0-m]))
def fence(a, b, l, step=4, seq=None, off=0):
    for n, i in enumerate(range(a, b, step)): k = ((n//3 if seq is None else n)+off) % 6; p = at(i, l, 0); put(f'banner{k}', p[0], p[1], p[2]-.22, face(-LN[i % N]*np.sign(l)))
fence(N-22, N+60, -14.6, 4, 1); fence(706, 768, -15.6, 3, 1, 2); fence(1640, 1700, 13.9, 4, 1, 1); fence(2046, 2106, -15.6, 3, 1); fence(880, 985, -15.6, 4, None, 3)
def side(k, i, l, turn=.36): p = P[i % N]+LN[i % N]*l; put(k, p[0], p[1], gz(*p[:2]), face(-T[i % N]*.93-LN[i % N]*np.sign(l)*turn))
for k, i, l in ((3, 185, -25), (1, 345, -26), (2, 640, 21), (0, 775, 23), (3, 1002, -23), (1, 1150, 24), (0, 1262, -24), (2, 1570, 25), (0, 1700, -25), (1, 1905, 26), (3, 2012, -24), (2, 2110, -26)): side(f'billboard{k}', i, l)
for k, i in ((1, 372), (0, 1592), (2, 1880), (1, 1200)): put(f'freeway{k}', *P[i, :2], P[i, 2]-.05, face(-T[i]))
for q in landmarks.CROSS:                                 # signals at the far side of each cross street, both directions of view
    p = at(q+5, 15.0, 0); put('traffic', p[0], p[1], p[2]-.1, face(-LN[q % N]))
CARS = ['car_sedan', 'car_dark', 'car_classic', 'car_conv', 'car_pickup']; WGT = [.34, .27, .15, .11, .13]
i = N-84.
while i < N+366:                                          # parked nose to tail along the boulevard
    if all(abs(i-q) > 6.5 and abs(i-N-q) > 6.5 for q in landmarks.CROSS) and not 8 < i-N < 20 and r.random() < .62: f_ = i-int(i); p = at(int(i), 14.55, -.11); put(r.choice(CARS, p=WGT), p[0]+T[int(i) % N, 0]*f_*DS, p[1]+T[int(i) % N, 1]*f_*DS, p[2], face(T[int(i) % N])+r.normal(0, .015))
    i += r.uniform(3.0, 3.7)
for a, l, n, st, tn in ((108, -34, 9, 1.6, 1), (237, -42.5, 11, 1.6, 1), (1980, -33, 0, 1.6, 1)):      # lots of the diner and the motel
    for k in range(n):
        if r.random() < .75: ii = a+k*st+(10 if a == 108 and k > 4 else 0); p = at(int(ii), l+10.5 if a == 108 else l+12.5, 0); put(r.choice(CARS, p=WGT), p[0]+T[int(ii), 0]*(ii % 1)*DS, p[1], P[int(ii), 2]-.18, face(LN[int(ii)])+r.normal(0, .03)+math.pi*(r.random() < .5))
for i in list(range(N-86, N+376, 16)): p = at(i, -14.5, 0); put('streetlamp', p[0], p[1], gz(*p[:2]), face(LN[i % N]))     # street lamps on the sea side, arm over the road
for i in list(range(br[1]+6, 690, 17))+list(range(1888, 2050, 17)): p = at(i, -14.9, 0); put('streetlamp', p[0], p[1], gz(*p[:2]), face(LN[i]))
for k in range(12): i = N-24+k*7; p = at(i, -15.6, 0); put(f'flag{k % 2}', p[0], p[1], gz(*p[:2]), r.normal(0, .12)+.25)
for i in list(np.arange(N+9.5, N+19, 2.4))+list(range(N+24, N+60, 9))+[N-20, N-8, N+4]: p = at(int(i), 16.4+r.uniform(0, .5), 0); put(f'crowd{r.integers(2)}', p[0], p[1], p[2]+.03, face(-LN[int(i) % N]))
for i in range(712, 762, 7): p = P[i]-LN[i]*(18.5+r.uniform(0, 2)); put(f'crowd{r.integers(2)}', p[0], p[1], gz(*p[:2]), face(LN[i]))
for x, y, z, a in INFO['poles']: put('powerpole', x, y, z-.05, a+math.pi/2)
for k, i in enumerate(range(N-70, N+350, 52)):            # beach: lifeguard towers and umbrellas on the outer sand
    y = float(np.interp(0, *(lambda q: (q[1][::1], q[0]))((np.linspace(-640, -380, 200), inland(np.full(200, P[i % N, 0]), np.linspace(-640, -380, 200)))))); x = P[i % N, 0]; put('lifeguard', x, y+24, gz(x, y+24), face((0, -1)))
    for _ in range(11): x_, y_ = x+r.normal(25, 24), y+r.uniform(9, 34); put(f'umbrella{r.integers(2)}', x_, y_, gz(x_, y_), r.uniform(0, 6.28), r.uniform(.9, 1.1))
for (x, y0_) in INFO['piers']:                            # moored boats
    for n, y in enumerate(np.arange(y0_-9, y0_-47, -5.2)):
        for sg in (1, -1):
            if r.random() < .22: continue
            k = r.choice(['sailboat0', 'sailboat1', 'fishingboat'], p=[.45, .33, .22]); L = {'sailboat0': 9.5, 'sailboat1': 8.2, 'sailboat2': 10.5, 'fishingboat': 5.6}[k]; bx = x+sg*(1.6+L*.55)
            if inland(np.array([bx+sg*L/2]), np.array([y]))[0] < -4: put(k, bx, y+r.normal(0, .15), 0, face((-sg, r.normal(0, .03))), 1., 1.)
for x, y, yaw, sc in ((-900, -700, 1.2, 1.), (-620, -820, 1.5, 1.15), (-300, -680, 1.7, 1.), (330, -470, 1.6, .95), (640, -620, 1.1, 1.05), (240, -205, 2.4, .8), (1010, -230, .3, 1.), (1090, 120, -.4, 1.1), (470, -930, 1.9, 1.2)): put('yacht', x, y, 0, yaw, sc, 1.)
nr = 0; slope = np.hypot(*np.gradient(fields()[0], CELL)); T0 = tree                                      # rocks: scree at the foot of cuts, shoreline boulders, scattered on slopes
kt = cKDTree(KO[:, :2])
def rock(x, y, sc, k=None, sink=.12):
    z = gz(x, y); d, i = kt.query([x, y])
    if not np.isfinite(z) or d < KO[i, 2]+1 or tree.query([x, y])[0] < 14.8+sc*1.8: return 0
    put(f'rock{r.integers(3) if k is None else k}', x, y, z-sink*sc, r.uniform(0, 6.28), sc); return 1
for _ in range(9000):
    i = r.integers(0, N); l = r.choice([-1, 1])*(15.6+r.exponential(7)); x, y = P[i, :2]+LN[i, :2]*l; z = float(smp(fields()[0], [x], [y])[0]); sl = float(smp(slope, [x], [y])[0])
    if BRI[i] or TUN[i] or z < .5 or nr >= 330 or sl > 1.15 or r.random() > np.clip((sl-.32)*2.2, .02, 1): continue
    nr += rock(x, y, r.uniform(.25, .75) if abs(l) < 19 else r.uniform(.4, 1.9))
ns = 0
for _ in range(9000):
    x, y = r.uniform(390, 940), r.uniform(-460, 60); d_ = inland(np.array([x]), np.array([y]))[0]
    if ns >= 170 or not -9 < d_ < 5 or x < 390: continue
    ns += rock(x, y, r.uniform(.8, 3.6), None, .35)
print('rocks', nr, ns)
pal_write()
for o in PROTO.values(): o.data.validate()
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PROTO.values()]
for im in [i for i in bpy.data.images if i.name[:3] != 'pal']: im.file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'props.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=84)
json.dump(J, open(os.path.join(OUT, 'props.json'), 'w'), separators=(',', ':')); tot = 0; dr = 0
for k, o in PROTO.items(): t = sum(len(p.vertices)-2 for p in o.data.polygons); tot += t*len(J[k]); dr += len(o.data.materials); print(f'{k:12s} tris {t:5d} x {len(J[k])}')
print('instanced tris', tot, 'primitives', dr, 'bytes', os.path.getsize(os.path.join(RAW, 'props.glb')), os.path.getsize(os.path.join(OUT, 'props.json')))
