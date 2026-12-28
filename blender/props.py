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
        a, b, c, d = [k/16 for k in uv]; e = .0012; q = [(x0_, y, z0), (x1_, y, z0), (x1_, y, z1), (x0_, y, z1)]; s.add(q, [(0,1,2,3)], m, [(a+e, b+e), (c-e, b+e), (c-e, d-e), (a+e, d-e)])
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
for k, (sx, sy, sz, tri) in enumerate(((1.25,.95,.80,560), (.95,1.1,1.05,480), (1.7,1.05,.55,520), (.55,.60,.40,220))):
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
for k, u in enumerate((BR[1], BR[0], (8,0,16,2))):       # hoarding on a lattice frame
    G = Geo(); G.box((0, .12, 5.2), (6.1, .10, 1.6), dark); G.panel(-6, 6, 3.7, 6.7, .015, signs, u); [G.cyl((x, .35, -.6), (x, .35, 6.6), .11, .09, steel, 6) for x in (-4, 0, 4)]; [G.cyl((x, .35, 3.4), (x, 2.0, -.4), .06, .06, steel, 5) for x in (-4, 4)]; [G.cyl((x, -.7, 6.95), (x, .1, 6.75), .025, .025, steel, 4) for x in (-3.5, 0, 3.5)]; [G.box((x, -.72, 6.95), (.35, .07, .04), lamp) for x in (-3.5, 0, 3.5)]; G.done(f'hoarding{k}')
# ---- street lamp (arm towards the road = -Y)
G = Geo(); G.cyl((0, 0, -.3), (0, 0, .9), .13, .11, dark, 8); G.cyl((0, 0, .9), (0, 0, 7.6), .085, .055, dark, 8); arc = [(0, -1.9*math.sin(a), 7.6+.75*(1-math.cos(a))*0+.8*math.sin(a)) for a in np.linspace(0, math.pi/2, 6)]
for a, b in zip(arc, arc[1:]): G.cyl(a, b, .05, .045, dark, 6)
G.box((0, -2.25, 8.38), (.16, .42, .055), dark, 0, .8); G.box((0, -2.25, 8.315), (.125, .34, .012), lamp); G.cyl((0, 0, 3.0), (0, 0, 3.12), .12, .12, dark, 8); G.done('streetlamp')
# ---- start gantry, spans the road along X; front (-Y) faces oncoming cars
G = Geo(); X_ = 14.6
for sg in (1, -1):
    for a, b in ((-.45,-.45), (.45,-.45), (.45,.45), (-.45,.45)): G.cyl((sg*X_+a, b, -.5), (sg*X_+a, b, 9.0), .07, .07, steel, 6)
    for k in range(8):
        z = .3+k*1.05; s_ = 1 if k % 2 else -1
        for a, b in (((-.45*s_, -.45), (.45*s_, -.45)), ((-.45*s_, .45), (.45*s_, .45)), ((-.45, -.45*s_), (-.45, .45*s_)), ((.45, -.45*s_), (.45, .45*s_))): G.cyl((sg*X_+a[0], a[1], z), (sg*X_+b[0], b[1], z+1.05), .035, .035, steel, 4)
    G.box((sg*X_, 0, .35), (.75, .75, .38), white); G.panel(sg*X_-.6, sg*X_+.6, 1.2, 6.0, -.53, signs, (8.2,1.6,8.6,1.9), dark)
for y_ in (-.45, .45):
    for z in (6.35, 9.0): G.cyl((-X_-.45, y_, z), (X_+.45, y_, z), .07, .07, steel, 6)
for k in range(28): x = -X_+k*1.043; s_ = 1 if k % 2 else -1; G.cyl((x, .45, 7.67-1.3*s_), (x+1.043, .45, 7.67+1.3*s_), .035, .035, steel, 4); G.cyl((x, -.45, 9.0), (x+1.043, .45, 9.0), .03, .03, steel, 4); G.cyl((x, -.45, 6.35), (x+1.043, .45, 6.35), .03, .03, steel, 4)
G.panel(-11.5, 11.5, 6.75, 9.95, -.56, signs, (0,5.6,16,8), dark); G.panel(-11.5, 11.5, 6.0, 6.75, -.56, signs, (0,4,16,5.5), dark); G.add([(11.5, .56, 6.75), (-11.5, .56, 6.75), (-11.5, .56, 9.95), (11.5, .56, 9.95)], [(0,1,2,3)], signs, [(0, .35), (1, .35), (1, .5), (0, .5)]); G.add([(11.5, .53, 6.75), (-11.5, .53, 6.75), (-11.5, .53, 9.95), (11.5, .53, 9.95)], [(3,2,1,0)], dark)
for k in range(5):
    x = (k-2)*1.15; G.box((x, -.75, 5.62), (.42, .10, .46), dark)
    for zz in (5.42, 5.84): G.cyl((x, -.84, zz), (x, -.90, zz), .155, .155, rlamp, 10, True); G.cyl((x, -.85, zz), (x, -1.0, zz+.0), .185, .185, dark, 10)
    G.cyl((x, -.7, 6.05), (x, -.5, 6.4), .04, .04, steel, 4)
for x in np.linspace(-10, 10, 9): G.box((x, -.95, 10.22), (.32, .12, .16), dark); G.box((x, -1.06, 10.16), (.27, .015, .11), lamp); G.cyl((x, -.8, 10.1), (x, -.5, 9.1), .03, .03, steel, 4)
G.done('gantry')
# ---- tyre stack 2.1 m wide
G = Geo()
for a in range(3):
    for k in range(5 if a != 1 else 5):
        n = 8; prof = [(.31, .0), (.355, .11), (.31, .225), (.17, .205)]; m = [rubber, white, red][0 if k < 4 else 1+(a % 2)]; j = r.normal(0, .012, 2); V = [((a-1)*.70+j[0]+q*math.cos(t), j[1]+q*math.sin(t), k*.225+z) for t in np.linspace(0, 2*np.pi, n, endpoint=False) for q, z in prof[:3+(k == 4)]]; np_ = 3+(k == 4); G.add(V, [(i*np_+p, ((i+1) % n)*np_+p, ((i+1) % n)*np_+p+1, i*np_+p+1) for i in range(n) for p in range(np_-1)], m, None, True)
G.done('tyres')
# ---- flag pole
for k, m in enumerate((mat('ClothRed', (.50,.03,.03), rough=.9), mat('ClothBlue', (.03,.09,.26), rough=.9))):
    G = Geo(); G.cyl((0, 0, -.3), (0, 0, 8.2), .05, .035, white, 6); nx, nz = 9, 4; V = [(.05+1.05*i/nx, .13*math.sin(i*1.05+k)*i/nx*1.3, 8.0-2.9*j/nz-.12*(i/nx)**2) for i in range(nx+1) for j in range(nz+1)]; F = [(i*(nz+1)+j, i*(nz+1)+j+1, (i+1)*(nz+1)+j+1, (i+1)*(nz+1)+j) for i in range(nx) for j in range(nz)]; G.add(V, F, m, None, True); G.add([(v[0], v[1]+.004, v[2]) for v in V], [f[::-1] for f in F], m, None, True); G.done(f'flag{k}', 1.)
# ---- spectators: a 4.4 m row of eight
CL = [mat(f'Cloth{i}', c, rough=.9) for i, c in enumerate(((.55,.52,.47), (.42,.04,.03), (.03,.08,.22), (.55,.33,.04), (.03,.032,.04), (.05,.20,.16)))]; skin = [mat('Skin0', (.48,.27,.17), rough=.7), mat('Skin1', (.20,.10,.06), rough=.7)]; hair = mat('Hair', (.035,.022,.014), rough=.9)
for k in range(3):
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
sailer('sailboat0', 9.5, hw, hn); sailer('sailboat1', 8.2, hn, hw); sailer('sailboat2', 10.5, hw, hr); sailer('yacht', 13., hw, hn, True)
G = Geo(); hull(G, 5.6, 1.9, .75, mat('HullBlue', (.03,.16,.30), rough=.4), hw, teak, .8); G.box((0, .5, 1.15), (.45, .5, .55), hw, 0, .9); G.box((0, .5, 1.42), (.46, .46, .14), dark, 0, .97); G.box((0, .5, 1.74), (.55, .62, .04), hr); [G.box((0, y, .62), (.75, .13, .03), teak) for y in (-.9, 1.6)]; G.done('fishingboat', 1.)

# ================================================================== placement
def put(k, x, y, z, yaw, sc=1., sun=None): J[k].append([round(float(x), 2), round(float(z), 2), round(float(-y), 2), round(float(yaw), 3), round(float(sc), 3), round(float(sunvis(x, y, z+1.2)[0]) if sun is None else sun, 2)])
face = lambda f: math.atan2(f[0], -f[1])                  # yaw that turns the front towards f
rows_ = lambda i, l: at(i, l, 0)
put('gantry', *P[2, :2], P[2, 2], face(-T[2]))
for sg in (1, -1):                                        # chevrons, tyre walls and hoardings on the outside of the corners
    for a, b in runs((sg*K > 1/190) & ~TUN & ~BRI):
        R = 1/np.abs(K[a:b]).max(); tight = R < 110; step = 5 if tight else 9
        for i in range(a, b, step): p = P[i]-LN[i]*sg*14.6; d_ = -T[i]*.80+LN[i]*sg*.42; put('chevron_l' if sg > 0 else 'chevron_r', p[0], p[1], min(P[i, 2]-bank[i]*sg*9-.3, max(gz(*p[:2]), P[i, 2]-1.5)) if False else gz(*p[:2]), face(d_))
        if tight:
            for i in range(a+4, b-6): p = rows_(i, -sg*13.35); put('tyres', p[0], p[1], p[2]-.12, math.atan2(T[i, 1], T[i, 0]), 1.)
for i0, sd_ in ((690, -1), (2036, -1)):                   # 100 / 50 boards before the braking corners
    for k, m in (('board100', 50), ('board50', 25)):
        for sg in (1, -1): p = at(i0-m, sg*13.9, 0); put(k, p[0], p[1], gz(*p[:2]), face(-T[i0-m]))
def fence(a, b, l, step=4, seq=None, off=0):
    for n, i in enumerate(range(a, b, step)): k = ((n//3 if seq is None else n)+off) % 6; p = at(i, l, 0); put(f'banner{k}', p[0], p[1], p[2]-.22, face(-LN[i % N]*np.sign(l)))
fence(62, 182, 13.7); fence(N-22, N+60, 13.7, 4, 1); fence(706, 768, -15.6, 3, 1, 2); fence(1640, 1700, 13.9, 4, 1, 1); fence(2046, 2106, -15.6, 3, 1); fence(880, 985, -15.6, 4, None, 3); fence(1905, 1960, -14., 4, None, 1)
for k, i, l in ((0, 215, 24), (2, 632, 21), (1, 835, 21.5), (0, 1012, -21.5), (1, 1222, 20.5), (2, 1575, -21.5), (0, 1735, 21.5), (1, 1990, 21.5)): 
    p = P[i % N]+LN[i % N]*l
    k = k if k != 2 or i == 632 else 1; put(f'hoarding{k}', p[0], p[1], gz(*p[:2]), face(-T[i]*.93-LN[i]*np.sign(l)*.36))
for i in list(range(10, br[0]-4, 17))+list(range(br[1]+6, 690, 17))+list(range(N-86, N, 17)):   # street lamps on the sea side, arm over the road
    p = at(i, -14.9, 0); put('streetlamp', p[0], p[1], gz(*p[:2]), face(LN[i]))
for k in range(12): i = N-24+k*7; p = at(i, 15.4, 0); put(f'flag{k % 2}', p[0], p[1], gz(*p[:2]), r.normal(0, .12)+.25)
s_, t_, u_, g0 = [np.array(q) for q in INFO['stand']]     # spectators in the stand, along the paddock and at the hairpin
for k in range(9):
    for c in range(9):
        if r.random() < .5: q = s_+u_*(-5+k*1.05-.05)+t_*(-20.5+c*5.1+r.uniform(-.3, .3)); put(f'crowd{r.integers(3)}', q[0], q[1], g0+.5+k*.52, face(-u_), 1.)
for i in list(range(62, 84, 4))+list(range(14, 24, 4)): p = at(i, 15.7+r.uniform(0, 1.2), 0); put(f'crowd{r.integers(3)}', p[0], p[1], gz(*p[:2]), face(-LN[i]))
for i in range(712, 762, 7): p = P[i]-LN[i]*(18.5+r.uniform(0, 2)); put(f'crowd{r.integers(3)}', p[0], p[1], gz(*p[:2]), face(LN[i]))
for (x, y0_) in INFO['piers']:                            # moored boats
    for n, y in enumerate(np.arange(y0_-9, y0_-47, -4.4)):
        for sg in (1, -1):
            if r.random() < .12: continue
            k = r.choice(['sailboat0', 'sailboat1', 'sailboat2', 'fishingboat'], p=[.32, .26, .2, .22]); L = {'sailboat0': 9.5, 'sailboat1': 8.2, 'sailboat2': 10.5, 'fishingboat': 5.6}[k]; bx = x+sg*(1.6+L*.55)
            if inland(np.array([bx+sg*L/2]), np.array([y]))[0] < -4: put(k, bx, y+r.normal(0, .15), 0, face((-sg, r.normal(0, .03))), 1., 1.)
for x, y, yaw, sc in ((-900, -640, 1.2, 1.), (-1180, -780, 2.2, 1.1), (-620, -820, 1.5, 1.15), (-300, -560, 1.7, 1.), (40, -690, 1.3, 1.1), (330, -470, 1.6, .95), (640, -620, 1.1, 1.05), (240, -205, 2.4, .8), (1010, -230, .3, 1.), (1090, 120, -.4, 1.1), (-1400, -560, 2.0, 1.2), (470, -930, 1.9, 1.2)): put('yacht', x, y, 0, yaw, sc, 1.)
nr = 0; slope = np.hypot(*np.gradient(fields()[0], CELL)); T0 = tree                                      # rocks: scree at the foot of cuts, shoreline boulders, scattered on slopes
kt = cKDTree(KO[:, :2])
def rock(x, y, sc, k=None, sink=.12):
    z = gz(x, y); d, i = kt.query([x, y])
    if not np.isfinite(z) or d < KO[i, 2]+1 or tree.query([x, y])[0] < 14.8+sc*1.8: return 0
    put(f'rock{r.integers(4) if k is None else k}', x, y, z-sink*sc, r.uniform(0, 6.28), sc); return 1
for _ in range(9000):
    i = r.integers(0, N); l = r.choice([-1, 1])*(15.6+r.exponential(7)); x, y = P[i, :2]+LN[i, :2]*l; z = float(smp(fields()[0], [x], [y])[0]); sl = float(smp(slope, [x], [y])[0])
    if BRI[i] or TUN[i] or z < .5 or nr >= 560 or sl > 1.15 or r.random() > np.clip((sl-.32)*2.2, .02, 1): continue
    nr += rock(x, y, r.uniform(.25, .75) if abs(l) < 19 else r.uniform(.4, 1.9))
ns = 0
for _ in range(9000):
    x, y = r.uniform(-1180, 940), r.uniform(-460, 60); d_ = inland(np.array([x]), np.array([y]))[0]
    if ns >= 420 or not -9 < d_ < 5 or 215 < x < 370 and y > -165: continue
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
