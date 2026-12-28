"""Everything built in Los Angeles, merged into world.glb: boulevard with theatre, diner and motel, HOLLYWOOD sign, observatory, hill houses, pier, marina, overpass, downtown, wires.
build(add, ...) is called by world.py; add(name, V, F, material, col(sun, sky, 1), uv, smooth) creates the mesh. Almost all geometry shares one atlas material (cells.py)."""
from layout import *
from cells import *
TEX = os.path.join(RAW, 'tex'); r = np.random.default_rng(11); INFO = {}; H = []
def tmat(name, tex, rough=.85, emis=None, estr=1., nrm=None, mr=None, nstr=1.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, rough=rough); nt = m.node_tree; L = nt.links.new; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .5
    def img(f, data=False):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{TEX}/{f}.png', check_existing=True)
        if data: t.image.colorspace_settings.name = 'Non-Color'
        return t.outputs[0]
    L(img(tex), b.inputs['Base Color'])
    if emis: L(img(emis), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = estr
    if nrm: n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = nstr; L(img(nrm, True), n.inputs[1]); L(n.outputs[0], b.inputs['Normal'])
    if mr: s = nt.nodes.new('ShaderNodeSeparateColor'); L(img(mr, True), s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    return m
class Batch:
    """collects polygons per material and block of track, flat shaded"""
    def __init__(s): s.d = {}
    def poly(s, m, pts, uv, sky=None):
        pts = np.asarray(pts, float); V, F, U, C = s.d.setdefault(m, ([], [], [], [])); k = len(V); V += list(pts); U += list(uv); C += [1.]*len(pts) if sky is None else list(sky); F.append(tuple(range(k, k+len(pts))))
    def flush(s, add, name, sun=None):
        for m, (V, F, U, C) in s.d.items():
            V = np.array(V); fc = V[[f[0] for f in F]]+0; key = tree.query(fc[:, :2])[1]//440 if name[:2] != 'F_' else np.zeros(len(F), int)
            for q in np.unique(key):
                fs = [F[i] for i in np.where(key == q)[0]]; idx_ = np.concatenate(fs); rm = {int(v): i for i, v in enumerate(idx_)}; v = V[idx_]; n = np.zeros_like(v); k = 0
                for f in fs: p = V[list(f[:3])]; nn = np.cross(p[1]-p[0], p[2]-p[0]); n[k:k+len(f)] = nn/max(np.linalg.norm(nn), 1e-9); k += len(f)
                sv = sunvis(*(v+n*.7).T) if sun is None else np.full(len(v), sun); add(name, v, [tuple(rm[int(i)] for i in f) for f in fs], m, np.c_[sv, np.array(C)[idx_], np.ones(len(v))], np.array(U)[idx_], False)
        s.d = {}
BT = Batch(); MT = {}
def crect(n, a=0., b=1., c=0., d=1., e=.03): x, y, w, h = CELLS[n]; return [(x+e+(w-2*e)*u)/32 for u in (a, b)]+[(y+e+(h-2*e)*v)/32 for v in (c, d)]
def suv(n): x, y = swatch(n); return x/32, y/32
class Fr:
    """building frame: o = left front corner (xy), t = reading direction along the front, z = ground. l along t, d towards the viewer, h up"""
    def __init__(s, o, t, z): s.o = np.asarray(o, float)[:2]; s.t = np.asarray(t, float)[:2]/np.linalg.norm(t[:2]); s.n = np.array([s.t[1], -s.t[0]]); s.z = z
    def p(s, l, d, h): q = s.o+s.t*l+s.n*d; return (q[0], q[1], s.z+h)
    def sub(s, l, d, turn=0): t = {0: s.t, 1: -s.n, -1: s.n, 2: -s.t}[turn]; q = s.o+s.t*l+s.n*d; return Fr(q, t, s.z)     # turn 1: right-hand side wall, -1: left-hand side wall
    def cell(s, n, l0, l1, h0, h1, d=0., a=0., b=1., c=0., e=1., sky=(.75, 1.), m='la'):
        u0, u1, v0, v1 = crect(n, a, b, c, e); BT.poly(MT[m], [s.p(l0, d, h0), s.p(l1, d, h0), s.p(l1, d, h1), s.p(l0, d, h1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [sky[0]]*2+[sky[1]]*2)
    def poly(s, sw, pts, sky=None): BT.poly(MT['la'], [s.p(*q) for q in pts], [suv(sw)]*len(pts), sky)
    def box(s, sw, l0, l1, d0, d1, h0, h1, skip='', sky=None, top=None):
        """skip: faces left out of f(ront) b(ack) l r t(op) u(nder)"""
        k = [None]*4 if sky is None else [sky]*4; A = lambda *q: q
        for f, q in (('f', [(l0, d1, h0), (l1, d1, h0), (l1, d1, h1), (l0, d1, h1)]), ('b', [(l1, d0, h0), (l0, d0, h0), (l0, d0, h1), (l1, d0, h1)]), ('l', [(l0, d0, h0), (l0, d1, h0), (l0, d1, h1), (l0, d0, h1)]), ('r', [(l1, d1, h0), (l1, d0, h0), (l1, d0, h1), (l1, d1, h1)]), ('t', [(l0, d1, h1), (l1, d1, h1), (l1, d0, h1), (l0, d0, h1)]), ('u', [(l0, d0, h0), (l1, d0, h0), (l1, d1, h0), (l0, d1, h0)])):
            if f not in skip: s.poly(top if f == 't' and top else sw, q, None if sky is None else [sky]*4)
    def cyl(s, sw, l, d, r0, r1, h0, h1, n=12, a0=0., cap=True):
        a = [a0+2*math.pi*i/n for i in range(n)]
        for i in range(n): p, q = a[i], a[(i+1) % n]; s.poly(sw, [(l+r0*math.cos(p), d-r0*math.sin(p), h0), (l+r0*math.cos(q), d-r0*math.sin(q), h0), (l+r1*math.cos(q), d-r1*math.sin(q), h1), (l+r1*math.cos(p), d-r1*math.sin(p), h1)][::-1])
        if cap and r1 > .05: s.poly(sw, [(l+r1*math.cos(p), d-r1*math.sin(p), h1) for p in a][::-1])
    def dome(s, sw, l, d, R, h, n=16, m=5, k=1.):
        for j in range(m): a, b = j*math.pi/2/m, (j+1)*math.pi/2/m; s.cyl(sw, l, d, R*math.cos(a), max(.02, R*math.cos(b)), h+R*k*math.sin(a), h+R*k*math.sin(b), n, 0, False)
    def bar(s, sw, a, b, w):                              # thin square strut between two local points
        a, b = np.array(s.p(*a)), np.array(s.p(*b)); t = (b-a)/np.linalg.norm(b-a); u = np.cross(t, [0, 0, 1.] if abs(t[2]) < .95 else [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(t, u); q = [(-u-v)*w/2, (u-v)*w/2, (u+v)*w/2, (v-u)*w/2]
        for i in range(4): BT.poly(MT['la'], [a+q[i], b+q[i], b+q[(i+1) % 4], a+q[(i+1) % 4]], [suv(sw)]*4)
def keep(f, l0, l1, d0, d1, rad=5.):
    """register a rectangle of the frame as free of plants"""
    for l in np.arange(l0, l1+rad, rad*1.5):
        for d in np.arange(d0, d1+rad, rad*1.5): p = f.p(min(l, l1), min(d, d1), 0); H.append((p[0], p[1], rad*1.1))
# ------------------------------------------------------------------ boulevard
def blade(f, n, l, d0, w, h0, h1):
    """vertical sign perpendicular to the front; the atlas strip is turned by 90 degrees"""
    u0, u1, v0, v1 = crect(n); th = .22; f.box('black', l-th, l+th, d0, d0+w, h0, h1, 'lr')
    for sg in (-1, 1): a, b = (d0, d0+w) if sg < 0 else (d0+w, d0); BT.poly(MT['la'], [f.p(l+sg*th, a, h0), f.p(l+sg*th, b, h0), f.p(l+sg*th, b, h1), f.p(l+sg*th, a, h1)], [(u1, v0), (u1, v1), (u0, v1), (u0, v0)])
def shopb(f, w, k, floors=0, up='deco', depth=16., sign=None, h=6.5, aw=None, flag=0, mural=False):
    """one storefront building; returns its height"""
    f.cell(f's{k}', 0, w, 0, h, sky=(.7, 1)); z = h
    for i in range(floors):
        n = max(1, round(w/6.6))
        for j in range(n): f.cell(up, w*j/n, w*(j+1)/n, z, z+3.3, 0, 0, 1, i % 2*.5, i % 2*.5+.5)
        z += 3.3
    if floors: f.box('cream' if up == 'deco' else 'white', -.05, w+.05, -.3, .35, z, z+.9, 'b'); f.box('cream', -.05, w+.05, -.3, .22, h-.25, h+.12, 'b'); z += .9
    for g, a in ((f.sub(w, 0, 1), 1), (f.sub(0, -depth, -1), 0)): [g.cell('s10' if mural and not a and i else 's11', depth*i/2, depth*(i+1)/2, 0, z, sky=(.6, 1)) for i in range(2)]
    f.poly('roof', [(0, -.0, z-.45), (w, 0, z-.45), (w, -depth, z-.45), (0, -depth, z-.45)]); f.poly('cream', [(0, 0, z), (w, 0, z), (w, -.3, z), (0, -.3, z)])
    if r.random() < .6: f.box('steel', w*.3, w*.3+2, -9, -6.5, z-.45, z+.95, 'u')
    if sign is not None: f.box('black', w*.5-3.1, w*.5+3.1, 0, .20, h*.55, h*.55+1.06, 'fbu'); f.cell(f'n{sign}', w*.5-3.1, w*.5+3.1, h*.55, h*.55+1.06, .20)
    if aw:                                                # striped canvas awning over the window
        n = 8; y0 = h*.47
        for i in range(n): a, b = w*.06+w*.88*i/n, w*.06+w*.88*(i+1)/n; c = aw if i % 2 else 'white'; f.poly(c, [(a, 1.5, y0-.75), (b, 1.5, y0-.75), (b, 0, y0+.1), (a, 0, y0+.1)]); f.poly(c, [(a, 1.5, y0-1.0), (b, 1.5, y0-1.0), (b, 1.5, y0-.75), (a, 1.5, y0-.75)]); f.poly(c, [(b, 1.5, y0-.76), (a, 1.5, y0-.76), (a, 0, y0+.08), (b, 0, y0+.08)], [.45]*4)
    if flag: blade(f, 'blade1', w*.92, .1, .95, h*.62, h*.62+3.6)
    return z
def theatre(f, W=19., Ht=18.3):
    f.cell('theatre', 0, W, 0, Ht); d = 24.
    for g in (f.sub(W, 0, 1), f.sub(0, -d, -1)): [g.cell('s11', d*i/3, d*(i+1)/3, 0, Ht*.8, sky=(.6, 1)) for i in range(3)]
    f.box('red', 0, W, -d, -.02, Ht*.8-.1, Ht*.8, 'fu', top='roof'); f.poly('sand', [(W, -.02, 0), (0, -.02, 0), (0, -.02, Ht), (W, -.02, Ht)]); [f.box('cream', a, b, -2.4, .0, Ht*.0, Ht*k, 'fub') for a, b, k in ((0, W*.09, .72), (W*.91, W, .72), (W*.17, W*.23, .89), (W*.77, W*.83, .89))]
    c = W/2; z0, z1 = 4.3, 6.35; q = [(c-7.5, 0), (c-5.2, 4.4), (c+5.2, 4.4), (c+7.5, 0)]                # marquee: two angled boards and the name
    for (a, da), (b, db), n in ((q[0], q[1], 'marq'), (q[1], q[2], 'marq2'), (q[2], q[3], 'marq')): u0, u1, v0, v1 = crect(n); BT.poly(MT['la'], [f.p(a, da, z0), f.p(b, db, z0), f.p(b, db, z1), f.p(a, da, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]); [f.poly('neonr' if h_ > z0 else 'bulb', [(a, da+.12, h_), (b, db+.12, h_), (b, db+.12, h_+.16), (a, da+.12, h_+.16)]) for h_ in (z0-.18, z1)]
    f.poly('warm', [(x, y, z0-.02) for x, y in q[::-1]]); f.poly('red', [(x, y, z1+.1) for x, y in q]); f.poly('bronze', [(c-6, 0, z1+.1), (c+6, 0, z1+.1), (c+3.5, 0, z1+1.5), (c-3.5, 0, z1+1.5)])
    [f.bar('steel', (c+k*4, .2, 12), (c+k*4, 3.9, z1), .09) for k in (-1, 1)]; blade(f, 'blade0', W-1.4, .3, 1.9, 7.2, 19.4); f.box('bulb', W-1.7, W-1.1, .9, 1.7, 19.4, 20.0); f.poly('red', [(2, 4.6, .05), (W-2, 4.6, .05), (W-2, 0, .06), (2, 0, .06)]); keep(f, 0, W, -d, 5)
def strip(m, a, b, prof, uvs=None, sw=None, step=2, flat=False):
    """ribbon along the track between samples a and b; prof [(lateral, height)] from left to right seen in driving direction"""
    pr = [(l+math.copysign(W_, l)*(abs(l) > 10), h) for l, h in prof]; pr = sorted(pr, reverse=True) if not flat else pr
    for i in range(a, b, step):
        j = min(i+step, b)
        for (l0, h0), (l1, h1) in zip(pr, pr[1:]):
            p = [at(i, l1, h1), at(j, l1, h1), at(j, l0, h0), at(i, l0, h0)]; uv = [suv(sw)]*4 if sw else [(i*DS/uvs, l1/3), (j*DS/uvs, l1/3), (j*DS/uvs, l0/3), (i*DS/uvs, l0/3)]; BT.poly(MT[m], p, uv, [.9]*4)
def road_fr(i, lat, z=0.):
    """frame facing the road at sample i; lateral > 0 = left side"""
    p = wide(i, lat, 0); return Fr(p, T[i % N]*(1 if lat > 0 else -1), P[i % N, 2]+z)
CROSS = [N-42, 58, 106]; THEATRE = (7, 21)                         # cross streets
def boulevard():
    a0, a1 = N+BLV[0], N+BLV[1]+1; st = 'star'
    strip('la', a0, a1, [(15.6, -.12), (13.6, -.11)], sw='asphalt', step=4); strip(st, a0, a1, [(20.7, .06), (15.75, .03)], 6., step=3); strip('la', a0, a1, [(15.75, .03), (15.6, .03), (15.59, -.12)], sw='concrete', step=4)
    order = []; last = None; s_ = a0+2; k_ = 0; sg = 0; tall = 0
    free = True
    while s_ < a1-6:
        c = next((q for q in CROSS+[N+q for q in CROSS] if -4.9 < s_-q < 4), None)
        if c is not None:                                 # side street: asphalt, buildings step aside
            f = road_fr(c-4, 20.7); f.poly('asphalt', [(0, 5, .03), (16, 5, .03), (16, -26, .05), (0, -26, .05)]); keep(f, 0, 16, -26, 0); [f.box('concrete', x, x+.3, -26, 0, -.3, .14, 'u') for x in (-.3, 16)]; [f.poly('white', [(x, 4, .045), (x+.5, 4, .045), (x+.5, .8, .045), (x, .8, .045)]) for x in np.arange(1.2, 15, 1.1)]; s_ = c+4.2; free = True; continue
        if N+9 <= s_ < N+19: theatre(road_fr(N+9, 20.7)); s_ = N+19; continue
        nx = min([q-4.2 for q in CROSS+[N+q for q in CROSS]+[N+13] if q-4 > s_]+[a1]); w = r.uniform(8.2, 11.5); rem = (nx-s_)*DS
        if rem < 6: s_ = nx+.2; continue
        w = rem/max(1, round(rem/w)); f = road_fr(int(s_), 20.7); f.o = f.o+f.t*(s_-int(s_))*DS; 
        while not order: order = [q for q in r.permutation(11) if True]; order = order if order[0] != last else order[1:]+order[:1]
        k = int(order.pop()); last = k; rel = s_-N; fl = 0
        if (rel < -12 or 19 <= rel < 24) and r.random() < .75: fl = int(r.integers(1, 4))
        elif rel > 128 and r.random() < .4: fl = 1                # low shops keep the sign on the hill in sight
        sign = None if k in (1, 7, 10) or r.random() < .2 else sg % 8; sg += sign is not None
        shopb(f, w, k, fl, 'deco' if k in (1, 5, 7, 0) else 'hotel', sign=sign, h=6.3*r.uniform(.92, 1.03), aw=r.choice(['red', 'teal', 'green', 'navy', 'orange']) if k in (0, 4, 6, 8) and r.random() < .7 else None, flag=int(r.random() < .09), mural=free and r.random() < .35); free = False; keep(f, 0, w, -16, 2); s_ += w/DS
    # sea side: paved park walk on the bluff, balustrade
    for u, w in ((a0, N+MOT-1), (N+MOT+22, a1-2)):
        strip('la', u, w, [(-14.2, -.06), (-19.5, -.06)], sw='sand', step=6); strip('la', u, w, [(-21.6, .55), (-21.9, .55)], sw='concrete', step=6)
        for i in range(u, w, 3): p = wide(i, -21.75, 0); Fr(p, T[i % N], P[i % N, 2]).box('concrete', -.14, .14, -.14, .14, -.4, .55, 'ut')
def lot(f, l0, d, n, st=3.3): INFO.setdefault('lots', []).extend([[*map(float, f.p(l0+k*st, d, 0)), *map(float, f.n[:2])] for k in range(n)])
def diner(f):
    """googie coffee shop: folded roof, glass front, pylon"""
    f.poly('asphalt', [(-8, 15, .02), (32, 15, .02), (32, -3, .02), (-8, -3, .02)]); W = 22; keep(f, -8, 32, -14, 15); lot(f, -5, 11, 9)
    for i in range(3): f.cell('s9', W*i/3, W*(i+1)/3, 0, 3.4, 0, 0, .72, .0, .52)
    for g, w in ((f.sub(W, 0, 1), 11), (f.sub(0, -11, -1), 11)): [g.cell('s9', w*i/2, w*(i+1)/2, 0, 3.4, 0, 0, .70, 0, .52) for i in range(2)]
    f.poly('stone', [(W, -11, 0), (0, -11, 0), (0, -11, 4), (W, -11, 4)])
    zz = [(-2.5, 5.6), (4, 3.6), (11, 5.4), (18, 3.6), (25, 6.2)]
    for (a, ha), (b, hb) in zip(zz, zz[1:]): f.poly('white', [(a, 3, ha), (b, 3, hb), (b, -12, hb), (a, -12, ha)]); f.poly('wood', [(b, 3, hb-.4), (a, 3, ha-.4), (a, -12, ha-.4), (b, -12, hb-.4)], [.6]*4); f.poly('orange', [(a, 3, ha-.4), (b, 3, hb-.4), (b, 3, hb), (a, 3, ha)]); f.poly('orange', [(b, -12, hb-.4), (a, -12, ha-.4), (a, -12, ha), (b, -12, hb)]); f.poly('warm', [(a, 3.02, ha-.55), (b, 3.02, hb-.55), (b, 3.02, hb-.45), (a, 3.02, ha-.45)])
    f.poly('orange', [(-2.5, -12, 5.2), (-2.5, 3, 5.2), (-2.5, 3, 5.6), (-2.5, -12, 5.6)]); f.poly('orange', [(25, 3, 5.8), (25, -12, 5.8), (25, -12, 6.2), (25, 3, 6.2)])
    [f.poly('lglass', [(a, 0, 3.4), (b, 0, 3.4), (b, 0, max(3.41, hb-.4)), (a, 0, max(3.41, ha-.4))]) for (a, ha), (b, hb) in zip(zz, zz[1:])]
    for x in (28.5, 30.6): f.box('stone' if x < 29 else 'chrome', x, x+(.9 if x < 29 else .35), 7, 7.7, 0, 13, 'u')
    f.box('black', 25.2, 33.4, 7.1, 7.6, 9.2, 11.1, 'fb'); f.cell('n1', 25.2, 33.4, 9.2, 11.1, 7.62); g = f.sub(33.4, 7.08, 2); g.cell('n1', 0, 8.2, 9.2, 11.1, 0.)
    for a in np.linspace(0, math.pi, 6)[:-1]: [f.bar('neony', (29.4-1.7*math.cos(a)*(1+.4*e), 7.35, 13.8-1.7*math.sin(a)), (29.4+1.7*math.cos(a)*(1+.4*e), 7.35, 13.8+1.7*math.sin(a)), .12) for e in (0,)]
def motel(f):
    f.poly('asphalt', [(-6, 17, .02), (40, 17, .02), (40, -2, .02), (-6, -2, .02)]); keep(f, -6, 40, -12, 17); W = 36; lot(f, -3, 12.5, 11)
    for i in range(6): [f.cell('hotel', W*i/6, W*(i+1)/6, h, h+3.1, -1.6, 0, 1, c, c+.5) for h, c in ((0, 0), (3.1, .5))]
    f.box('pink', 0, W, -11, -1.6, 6.2, 6.5, 'fu', top='roof'); [g.cell('s11', 0, 9.4, 0, 6.5, 0) for g in (f.sub(W, -1.6, 1), f.sub(0, -11, -1))]
    f.box('concrete', 0, W, -1.6, .2, 2.95, 3.15, 'b'); f.box('teal', -.4, W+.4, -1.6, .9, 6.2, 6.55, 'b'); [f.box('white', x, x+.14, .0, .14, 0, 6.2, 'ut') for x in np.linspace(0, W-.14, 13)]; f.box('white', 0, W, .1, .16, 3.95, 4.05); [f.box('teal', x, x+.04, .11, .15, 3.15, 3.95, 'ut') for x in np.arange(.5, W, .75)]
    x = 34.; f.box('teal', x, x+.6, 13, 13.5, 0, 12.5, 'u'); blade(f, 'blade1', x+.3, 13.6, 1.9, 4.6, 12.2); f.box('orange', x-.1, x+.7, 12.2, 15.8, 12.5, 13.3); f.box('black', x-.1, x+.7, 13.6, 15.5, 3.1, 4.3, 'lr'); [f.cyl('neony', x+.3, 14.5, .9, .05, 13.3, 16.0, 5)]
def gas(f):
    f.poly('concrete', [(-4, 12, .02), (26, 12, .02), (26, -4, .02), (-4, -4, .02)]); keep(f, -4, 26, -12, 12); f.box('white', 2, 20, 1, 9.5, 4.9, 5.9, sky=.9); f.box('orange', 1.95, 20.05, .95, 9.55, 5.15, 5.4, 'tu'); f.poly('warm', [(3, 2, 4.88), (3, 8.6, 4.88), (19, 8.6, 4.88), (19, 2, 4.88)])
    for x in (5, 16.6): f.box('chrome', x, x+.45, 5, 5.45, 0, 4.9, 'ut'); f.box('red', x-1.8, x-1.1, 4.8, 5.7, .15, 1.8); f.box('white', x+1.6, x+2.3, 4.8, 5.7, .15, 1.8); f.box('concrete', x-2.4, x+2.9, 4.4, 6.1, 0, .16, 'u')
    f.cell('s2', 3, 19, 0, 4.2, -4, 0, 1, 0, .62); [g.cell('s11', 0, 8, 0, 4.2) for g in (f.sub(19, -4, 1), f.sub(3, -12, -1))]; f.box('white', 2.6, 19.4, -12, -3.2, 4.2, 4.6); f.box('steel', 23.4, 23.75, 9, 9.35, 0, 10, 'ut'); f.cyl('orange', 23.6, 9.2, 1.5, 1.5, 9.6, 12.4, 12); f.cyl('white', 23.6, 9.2, 1.53, 1.53, 10.6, 11.4, 12, 0, False)
# ------------------------------------------------------------------ houses on the hills
def lowest(TZ, f, pts): return min(float(TZ(*f.p(l, d, 0)[:2])[0]) for l, d in pts)
def modern(TZ, x, y, yaw, w=15., d=8., kind=0):
    """case-study house: slab on stilts over the slope, glass front with a lit room, floating roof, pool"""
    n = np.array([math.cos(yaw), math.sin(yaw)]); t = np.array([-n[1], n[0]]); f = Fr(np.array([x, y])-t*w/2+n*d/2, t, 0.); crn = [(0, 0), (w, 0), (0, -d), (w, -d), (w/2, -d/2)]; zs = [float(TZ(*f.p(l, q, 0)[:2])[0]) for l, q in crn]; f.z = max(zs[2], zs[3], zs[4])+.35; pt = 5.
    f.box('white', -1.5, w+1.5, -d-1, pt, -.45, 0, 'b', top='deck'); [f.box('steel', l, l+.22, q, q+.22, lowest(TZ, f, [(l, q)])-f.z-1, -.45, 'ut') for l in (.5, w-.7) for q in (pt-1, -.6)]; f.box('concrete', w*.25, w*.8, -d, -1.5, min(zs)-f.z-2, -.45, 'tub'); H_ = 3.1
    f.cell('glass', 0, w*.68, 0, H_, 0); f.box(('wood', 'stone', 'white')[kind % 3], w*.68, w, -d, .0, 0, H_, 'tub'); f.sub(0, -d, -1).cell('glass', 0, d, 0, H_, 0, .2, .75); f.poly('cream', [(w, -d, 0), (0, -d, 0), (0, -d, H_), (w, -d, H_)])
    f.box('white', -1.6, w+1., -d-.6, 2.4, H_, H_+.38); f.poly('wood', [(-1.5, -.1, H_-.01), (w+.9, -.1, H_-.01), (w+.9, 2.3, H_-.01), (-1.5, 2.3, H_-.01)][::-1], [.6]*4)
    if kind % 2: g = 2.8; f.box('white', w*.35, w*1.05, -d, -1.2, H_+.38, H_+.38+g, 'ub', top='roof'); f.cell('glass', w*.38, w*.95, H_+.9, H_+g, -1.17, .0, .6, .1, 1); f.box('white', w*.32, w*1.08, -d, -.4, H_+.38+g, H_+.7+g, 'b')
    else: f.box('stone', w*.62, w*.72, -d*.7, -d*.4, H_, H_+1.7, 'u')
    f.box('white', w*.1, w*.62, 1.2, pt-.5, 0, .10, 'u'); f.poly('pool', [(w*.1+.25, 1.45, .11), (w*.62-.25, 1.45, .11), (w*.62-.25, pt-.75, .11), (w*.1+.25, pt-.75, .11)][::-1]); f.box('lglass', -1.4, w+1.4, pt-.08, pt-.04, 0, 1., 'lrtu'); keep(f, -1, w+1, -d, pt)
def spanish(TZ, x, y, yaw, nx=4, ny=3, fl=1):
    n = np.array([math.cos(yaw), math.sin(yaw)]); t = np.array([-n[1], n[0]]); W, D = nx*3., ny*3.; f = Fr(np.array([x, y])-t*W/2+n*D/2, t, 0.); zs = [float(TZ(*f.p(l, q, 0)[:2])[0]) for l in (0, W) for q in (0, -D)]; f.z = min(max(zs), min(zs)+3)+.1; b = min(zs)-f.z-1.2
    for g, m in ((f, nx), (f.sub(W, 0, 1), ny), (f.sub(W, -D, 2), nx), (f.sub(0, -D, -1), ny)):
        g.cell('stucco', 0, m*3, b, 0, 0, sky=(.5, .7)); dr = r.integers(m)
        for k in range(fl): [g.cell('arch' if j == dr and k == 0 and m == nx else 'garage' if j == (dr+1) % m and k == 0 and g is f else 'win' if r.random() < .65 else 'stucco', j*3, j*3+3, k*3, k*3+3, 0, sky=(.7, 1) if k == 0 else (1, 1)) for j in range(m)]
    z = fl*3.; o = .6; h = min(W, D)*.5*.42; a, c = (D/2, W-D/2) if W > D else (W/2, W/2); e = [(-o, o, z-.1), (W+o, o, z-.1), (W+o, -D-o, z-.1), (-o, -D-o, z-.1)]; R0, R1 = (a, -D/2, z+h), (c, -D/2, z+h); sl = math.hypot(D/2+o, h)/3
    for q, L in (((e[0], e[1], R1, R0), W), ((e[1], e[2], R1), D), ((e[2], e[3], R0, R1), W), ((e[3], e[0], R0), D)): k = (L+2*o)/3; m_ = D/2/3; BT.poly(MT['roof'], [f.p(*p) for p in q], [(0, 0), (k, 0), (k-m_, sl), (m_, sl)] if len(q) == 4 else [(0, 0), (k, 0), (k/2, sl)])
    f.poly('wood', e[::-1], [.35]*4); f.box('white', W*.7, W*.7+.8, -D*.4, -D*.4+.6, z, z+h+.8, 'u'); H.append((x, y, math.hypot(W, D)/2+1.5))
# ------------------------------------------------------------------ HOLLYWOOD sign
def letter(ch):
    """convex pieces in unit height, plus width"""
    b = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; s = .19
    def ring(w, l, r_): c = .23; O = [(c if l else 0, 0), (w-c, 0), (w, c), (w, 1-c), (w-c, 1), (c if l else 0, 1), (0, 1-c if l else 1), (0, c if l else 0)]; k = c*.62; I = [(max(s, k) if l else s, s), (w-max(s, k), s), (w-s, max(s, k)+.03), (w-s, 1-max(s, k)-.03), (w-max(s, k), 1-s), (max(s, k) if l else s, 1-s), (s, 1-max(s, k)-.03 if l else 1-s), (s, max(s, k)+.03 if l else s)]; return [[O[i], O[(i+1) % 8], I[(i+1) % 8], I[i]] for i in range(8) if math.dist(O[i], O[(i+1) % 8]) > 0 or True]
    if ch == 'H': return [b(0, 0, s, 1), b(.50, 0, .50+s, 1), b(s, .41, .50, .59)], .69
    if ch == 'L': return [b(0, 0, s, 1), b(s, 0, .55, s)], .55
    if ch == 'O': return ring(.76, 1, 1), .76
    if ch == 'D': return ring(.70, 0, 1), .70
    if ch == 'Y': return [b(.28, 0, .28+s, .45), [(.28, .45), (.47, .45), (.20, 1), (0, 1)], [(.28, .45), (.47, .45), (.75, 1), (.55, 1)]], .75
    if ch == 'W': return [[(.17, 0), (.33, 0), (.18, 1), (0, 1)], [(.17, 0), (.33, 0), (.56, .80), (.42, .80)], [(.65, 0), (.81, 0), (.56, .80), (.42, .80)], [(.65, 0), (.81, 0), (.98, 1), (.80, 1)]], .98
def sign(TZ, S_=25.5, z0=138., z1=127.):
    v = 0; L = []; TXT = 'HOLLYWOOD'; gap = .16*S_; wd = [letter(c)[1]*S_ for c in TXT]; tot = sum(wd)+gap*8; v = -tot/2-4; dz = [0, 1.2, 2.2, 1.4, -.6, -.2, 1.8, 2.6, .6]; us = np.arange(38, 92, 1.); U = []
    for i, (ch, w) in enumerate(zip(TXT, wd)):
        c = v+w/2; zt = z0+(z1-z0)*i/8+dz[i]; p = SIGN_C+SIGN_U*c; U.append(us[np.argmin(np.abs(TZ(p[0]+SIGN_D[0]*us, p[1]+SIGN_D[1]*us)-zt))]); L.append((ch, c, w, zt)); v += w+gap
    U = np.array(U); U = .15*U+.85*np.polyval(np.polyfit(np.arange(9), U, 2), np.arange(9)); INFO['sign'] = [float(SIGN_C[0]), float(SIGN_C[1]), z0, float(tot)]
    for (ch, c, w, z), u in zip(L, U):
        f = Fr(SIGN_C+SIGN_U*(c-w/2)+SIGN_D*u, SIGN_U, z); g = float(np.max([TZ(*f.p(l, 0, 0)[:2])[0] for l in (0, w/2, w)])); f.z = z = max(min(z, g+9), g-.3); pcs, _ = letter(ch); D_ = .9; print('letter', ch, 'u', round(float(u)), 'z', round(z, 1), 'ground', round(g, 1))
        for q in pcs:
            q = [(a*S_, b*S_) for a, b in q]; n = len(q); f.poly('sign', [(a, D_, b) for a, b in q]); f.poly('steel', [(a, 0, b) for a, b in q[::-1]])
            for i in range(n): (a, b), (c_, d) = q[i], q[(i+1) % n]; f.poly('sign', [(c_, D_, d), (a, D_, b), (a, 0, b), (c_, 0, d)], [.7]*4)
        for l in ((.1*w, .9*w) if ch != 'Y' else (.4*w, .6*w)): gd = lambda d: float(TZ(*f.p(l, d, 0)[:2])[0])-z; f.bar('steel', (l, .2, gd(0)-1.5), (l, .2, S_*.92 if ch not in 'LY' else S_*.5), .5); [f.bar('steel', (l, -.1, S_*k), (l, -S_*.42*k-2, gd(-S_*.42*k-2)-.5), .35) for k in (.42, .85)]
        for k in (.25, .5, .75): f.bar('steel', (.1*w, -.15, S_*k), (.9*w, -.15, S_*k), .28)
        keep(f, 0, w, -16, 30, 8)
    q = SIGN_C-SIGN_D*12+SIGN_U*-30; z = float(TZ(*q)[0]); f = Fr(q, SIGN_U, z-1)               # relay mast on the summit
    for k in range(9):
        a, b = 2.2*(1-k/9)+.35, 2.2*(1-(k+1)/9)+.35; h0, h1 = k*5., (k+1)*5.; c = 'red' if k % 2 == 0 else 'white'
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): f.bar(c, (x*a, y*a, h0), (x*b, y*b, h1), .22)
        for (x, y), (x2, y2) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): f.bar(c, (x*a, y*a, h0), (x2*b, y2*b, h1), .13)
    f.bar('white', (0, 0, 45), (0, 0, 54), .3); f.box('redlamp', -.4, .4, -.4, .4, 54, 54.8); f.box('white', 4, 10, -3, 2, 0, 4.2, 'u', top='roof'); INFO['mast'] = [float(q[0]), float(q[1])]
def observatory():
    x, y, z = OBS; f = Fr((x-46, y-14), (1, 0), z)                                     # front faces south; l 0..92
    f.box('concrete', -4, 96, -34, 8, -9, .3, 'u', top='sand'); f.box('white', -4, 96, 7.7, 8, .3, 1.4, 'u'); f.box('white', -4, -3.7, -34, 7.7, .3, 1.4, 'uf'); f.box('white', 95.7, 96, -34, 7.7, .3, 1.4, 'uf')
    def block(l0, l1, d0, d1, h, n, skip='u'):
        f.box('sign', l0, l1, d0, d1, .3, h, skip, top='roof'); f.box('white', l0-.4, l1+.4, d0-.4, d1+.4, h-1.1, h-.4, 'u'); f.box('white', l0-.25, l1+.25, d0-.25, d1+.25, .3, 1.7, 'ut')
        for i in range(n): a = l0+(l1-l0)*(i+.5)/n; f.poly('dglass', [(a-.6, d1+.03, 2.4), (a+.6, d1+.03, 2.4), (a+.6, d1+.03, h-2.0), (a-.6, d1+.03, h-2.0)]); [f.box('white', a+q-.16, a+q+.16, d1, d1+.35, 1.7, h-1.1, 'btu') for q in (-1.05, 1.05)]
        m = max(1, round((d1-d0)/5))
        for g, L_ in ((f.sub(l1, d1, 1), d1-d0), (f.sub(l0, d0, -1), d1-d0)):
            for i in range(m): a = L_*(i+.5)/m; g.poly('dglass', [(a-.6, .03, 2.4), (a+.6, .03, 2.4), (a+.6, .03, h-2.0), (a-.6, .03, h-2.0)])
    block(16, 76, -20, -4, 9.5, 14); block(34, 58, -24, 0, 13.5, 5); f.cyl('sign', 46, -12, 11.2, 11.2, 13.4, 18.4, 28); f.cyl('white', 46, -12, 11.7, 11.7, 17.7, 18.6, 28); f.dome('copper', 46, -12, 11.0, 18.5, 28, 7, .98); f.box('bronze', 45.4, 46.6, -12.6, -11.4, 29, 30.4)
    for i in range(14): a = 2*math.pi*(i+.5)/14; f.bar('dglass', (46+11.25*math.cos(a), -12+11.25*math.sin(a), 14.4), (46+11.25*math.cos(a), -12+11.25*math.sin(a), 17.2), .9)
    for l in (8, 84): f.cyl('sign', l, -10, 7.2, 7.2, .3, 10.5, 16); f.cyl('white', l, -10, 7.7, 7.7, 9.6, 10.7, 16); f.dome('copper', l, -10, 6.8, 10.6, 18, 5); [f.bar('dglass', (l+7.25*math.cos(a), -10+7.25*math.sin(a), 2.5), (l+7.25*math.cos(a), -10+7.25*math.sin(a), 8), .8) for a in np.linspace(0, 6.283, 9)[:-1]]
    f.box('white', 88, 90.4, 1, 3.4, .3, 2.2, 'u'); f.cyl('white', 89.2, 2.2, .9, .35, 2.2, 13.5, 6); f.cyl('bronze', 89.2, 2.2, .5, .5, 13.5, 14.3, 8); keep(f, -8, 100, -38, 12, 7); INFO['observatory'] = [x, y, z]
# ------------------------------------------------------------------ coast
def pier(TZ):
    x = 14.; j0 = near(x, -420); Y0 = float(P[j0, 1])-EDGE-2.2; Z0 = float(P[j0, 2])-.25; ys = np.linspace(-420, -680, 261); ye = float(ys[np.where(inland(np.full(261, x), ys) < 0)[0][0]]); f = Fr((x-9, Y0), (1, 0), Z0)       # d grows seawards (towards -y)
    D1 = Y0-(ye-127); f.box('deck', 0, 18, 0, D1, -.5, 0, ''); f.box('deck', -26, 60, D1-105, D1-18, -.5, .02); INFO['pier'] = [x, ye, Y0-D1]; PL_ = (D1-105, D1-18)
    for d in np.arange(22, D1, 9.): [f.box('wood', l, l+.45, d, d+.45, -7.5-9, -.5, 'ut') for l in (.6, 8.7, 17)]
    for d in np.arange(PL_[0]+1, PL_[1], 12.): [f.box('wood', l, l+.45, d, d+.45, -7.5-12, -.5, 'ut') for l in np.arange(-25, 60, 12)]
    for a, b, c, d in ((0, .08, 0, PL_[0]), (17.92, 18, 0, PL_[0]), (-26, -25.9, *PL_), (59.9, 60, *PL_), (-26, 60, PL_[1]-.08, PL_[1]), (-26, 0, PL_[0], PL_[0]+.08)): [f.box('white', a, b, c, d, h, h+.09, 'u') for h in (.55, 1.05)]; n = int(max(b-a, d-c)/3); [f.box('white', a+(b-a)*i/n, a+(b-a)*i/n+.1, c+(d-c)*i/n, c+(d-c)*i/n+.1, 0, 1.05, 'ut') for i in range(n)]
    # entrance arch, arcade halls, carousel house
    [f.box('teal', l, l+.7, 6, 6.7, 0, 8, 'u') for l in (.2, 17.1)]; f.box('teal', 0, 18, 5.9, 6.8, 7, 9.2); f.cell('n5', 3, 15, 7.1, 9.1, 6.82); f.sub(15, 5.88, 2).cell('n5', 0, 12, 7.1, 9.1, 0)
    for l0, l1, d0, d1, h, c in ((-24, -2, PL_[0]+4, PL_[0]+22, 7, 'cream'), (30, 56, PL_[0]+4, PL_[0]+20, 6, 'mint'), (-22, -4, PL_[0]+62, PL_[0]+80, 6, 'pink')):
        f.box(c, l0, l1, d0, d1, 0, h, 'ut'); m = (l0+l1)/2; e = .8; f.poly('red' if c != 'mint' else 'blue', [(l0-e, d1+e, h), (l1+e, d1+e, h), (m, (d0+d1)/2, h+4.5)]); f.poly('white', [(l1+e, d1+e, h), (l1+e, d0-e, h), (m, (d0+d1)/2, h+4.5)]); f.poly('red' if c != 'mint' else 'blue', [(l1+e, d0-e, h), (l0-e, d0-e, h), (m, (d0+d1)/2, h+4.5)]); f.poly('white', [(l0-e, d0-e, h), (l0-e, d1+e, h), (m, (d0+d1)/2, h+4.5)])
        for g, L_ in ((f.sub(l1, d0, 2), l1-l0), (f.sub(l0, d0, -1), d1-d0), (f.sub(l1, d1, 1), d1-d0), (f.sub(l0, d1, 0), l1-l0)): n = max(2, int(L_/6)); [g.cell('s9', L_*i/n+.3, L_*(i+1)/n-.3, .3, h*.7, .05, 0, .70, .1, .45) for i in range(n)]
    # ferris wheel, facing the boulevard
    c = np.array([x+24, Y0-PL_[0]-34]); w = np.array([-.80, .60]); t = np.array([-w[1], w[0]]); g = Fr(c, t, Z0); R_ = 19.; hz = 23.; n = 20; C6 = ['red', 'yellow', 'blue', 'green', 'orange', 'white']; A = [2*math.pi*i/n for i in range(n)]; q = lambda a, rr, d: (rr*math.cos(a), d, hz+rr*math.sin(a))
    for sd_ in (-1.3, 1.3):
        for i, a in enumerate(A): g.bar('white', q(a, R_, sd_), q(A[(i+1) % n], R_, sd_), .30); g.bar(['neonp', 'neonb', 'neony', 'neong'][i//5] if sd_ > 0 else 'white', q(a, 1, sd_), q(a, R_, sd_), .16); g.bar('white', q(a, R_*.62, sd_), q(A[(i+1) % n], R_*.62, sd_), .14)
        [g.bar('white', (0, sd_*1.6, hz), (k*9, sd_*2.6, 0), .8) for k in (-1, 1)]
    for i, a in enumerate(A): l, d, h = q(a, R_, 0); g.bar('steel', (l, -1.3, h), (l, 1.3, h), .15); g.cyl(C6[i % 6], l, 0, .5, 1.05, h-2.3, h-1.1, 8); g.cyl(C6[i % 6], l, 0, 1.15, .1, h-.6, h+.1, 8, 0, False)
    g.cyl('red', 0, 0, .1, .1, hz-1, hz+1, 6); INFO['wheel'] = [*c.tolist(), Z0+hz]
    # coaster around the deck
    pts = []
    for k in range(72): a = 2*math.pi*k/72; pts.append((17+34*math.cos(a)*(1+.10*math.cos(3*a)), PL_[0]+46+30*math.sin(a), 7+4.5*math.sin(2*a+1)+2.5*math.sin(3*a)))
    for k in range(72):
        a, b = pts[k], pts[(k+1) % 72]; f.bar('yellow', a, b, .55)
        if k % 3 == 0: f.bar('white', (a[0], a[1], 0), a, .22)
def marina(TZ):
    ys = lambda x: float(np.interp(0, *(lambda q: (q[1], q[0]))((lambda yy: (yy, inland(np.full(200, float(x)), yy)))(np.linspace(-240, -40, 200))))); xs = np.linspace(BAY-70, BAY+70, 15); ed = [(x, ys(x)-1.) for x in xs]; f0 = Fr((0, 0), (1, 0), 0)
    for (xa, ya), (xb, yb) in zip(ed, ed[1:]): f0.poly('concrete', [(xa, -ya, -3), (xb, -yb, -3), (xb, -yb, 2.75), (xa, -ya, 2.75)]); f0.poly('sand', [(xa, -ya, 2.75), (xb, -yb, 2.75), (xb, -yb-13, 2.78), (xa, -ya-13, 2.78)]); f0.poly('concrete', [(xb, -yb-13, 2.78), (xb, -yb-13, 0), (xa, -ya-13, 0), (xa, -ya-13, 2.78)])
    piers = []
    for x in (BAY-38, BAY, BAY+38): y0_ = np.interp(x, xs, [q[1] for q in ed]); f = Fr((x-1.2, y0_), (1, 0), 0); f.box('deck', 0, 2.4, 0, 48, .55, .85, 'b'); piers.append((x, y0_)); [f.box('wood', l, l+.3, k, k+.3, -3, 1.9, 'u') for k in range(4, 48, 8) for l in (-.2, 2.3)]
    for x, n, fl, up in ((BAY-56, 2, 3, 'hotel'), (BAY-34, 2, 2, 'hotel'), (BAY+20, 3, 2, 'hotel'), (BAY+48, 2, 3, 'hotel')):
        y = np.interp(x+3*n, xs, [q[1] for q in ed]); f = Fr((x, y+17), (1, 0), 2.75); W = n*6.4
        for i in range(n): [f.cell(up, W*i/n, W*(i+1)/n, k*3.2, k*3.2+3.2, 0, 0, 1, k % 2*.5, k % 2*.5+.5) for k in range(fl)]
        h = fl*3.2; [g.cell('s11', 0, 11, 0, h) for g in (f.sub(W, 0, 1), f.sub(0, -11, -1))]; f.box(('white', 'teal', 'cream', 'orange')[int(x) % 4], -.4, W+.4, -11.4, 1.2, h, h+.4, 'u', top='roof'); keep(f, 0, W, -11, 6)
    INFO['quay'] = [(float(a), float(b)+9.5) for a, b in ed]; INFO['piers'] = piers
def stack(add, cx, cy, h, rx, ry, seed, M):               # sea stack: ledged, tapering column
    nu, nv = 26, 16; a = np.linspace(0, 2*np.pi, nu, endpoint=False); V = []
    for j in range(nv):
        v = j/(nv-1); z = -7+(h+7)*v; led = .10*((v*7+seed) % 1 > .55); rad = (1.08-.55*v**1.6+led)*(1 if v < .90 else 1-(v-.90)*4.5); x_ = np.cos(a); y_ = np.sin(a)
        n = 1+.38*fbm(x_*1.4+seed*9, y_*1.4+v*1.1, 1., 4, 5+seed)+.14*fbm(x_*5+seed, y_*5+v*7, 1., 3, 9); V.append(np.c_[cx+rx*rad*n*x_+v*h*.10*math.cos(seed), cy+ry*rad*n*y_, z+1.6*fbm(x_*2+seed*3, y_*2+v, 1., 3, 77)*(1+v)])
    V = np.concatenate(V+[[[V[-1][:, 0].mean(), V[-1][:, 1].mean(), h+1.2]]]); F = [(j*nu+i, j*nu+(i+1) % nu, (j+1)*nu+(i+1) % nu, (j+1)*nu+i) for j in range(nv-1) for i in range(nu)]+[((nv-1)*nu+i, (nv-1)*nu+(i+1) % nu, nv*nu) for i in range(nu)]
    sv = sunvis(V[:, 0], V[:, 1], V[:, 2]+3); hz = np.clip((V[:, 2]+7)/(h+7), 0, 1); add('T_stack', V, F, M['Terrain'], np.c_[sv, .55+.45*hz, 0*sv], None, True)
# ------------------------------------------------------------------ downtown and freeway
def tbox(cx, cy, w, d, z0, z1, q, rot=.3, top='roof', taper=1.):
    c, s = math.cos(rot), math.sin(rot); C = [(cx+(a*w*c-b*d*s)/2, cy+(a*w*s+b*d*c)/2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; C1 = [((x-cx)*taper+cx, (y-cy)*taper+cy) for x, y in C]
    for i in range(4):
        a, b = C[i], C[(i+1) % 4]; a1, b1 = C1[i], C1[(i+1) % 4]; L = math.dist(a, b); n = min(15.9, max(2, L/3.4)); u0 = q*.25+(r.integers(0, max(1, int(16-n)+1)))/64; v0 = r.integers(0, 40)/64; k = (z1-z0)/3.9/64; BT.poly(MT['tower'], [(*a, z0), (*b, z0), (*b1, z1), (*a1, z1)], [(u0, v0), (u0+n/64, v0), (u0+n/64, v0+k), (u0, v0+k)])
    BT.poly(MT['tower'], [(*p, z1) for p in C1], [(q*.25+.001, .0)]*4)
def tcyl(cx, cy, R0, z0, z1, q, n=20):
    for i in range(n): a, b = 2*math.pi*i/n, 2*math.pi*(i+1)/n; p, s = [(cx+R0*math.cos(k), cy+R0*math.sin(k)) for k in (a, b)]; u = q*.25+(i % 8)*2/64; k = (z1-z0)/3.9/64; BT.poly(MT['tower'], [(*p, z0), (*s, z0), (*s, z1), (*p, z1)], [(u, 0), (u+2/64, 0), (u+2/64, k), (u, k)])
    BT.poly(MT['tower'], [(cx+R0*math.cos(2*math.pi*i/n), cy+R0*math.sin(2*math.pi*i/n), z1) for i in range(n)], [(q*.25+.001, .0)]*n)
def downtown(TZ):
    X, Y = DOWNTOWN; g = lambda x, y: float(natural(np.array([x]), np.array([y]))[0])-4
    x, y = X+20, Y+20; z = g(x, y); [tcyl(x, y, R0, z+a, z+b, 2) for R0, a, b in ((27, 0, 150), (24.5, 150, 215), (21.5, 215, 268), (18, 268, 296))]; tcyl(x, y, 16.5, z+296, z+311, 1)                                                            # stepped cylindrical tower with a glass crown
    x, y = X-130, Y-70; z = g(x, y); tbox(x, y, 44, 34, z, z+260, 1, .5); f = Fr((x, y), (math.cos(.5), math.sin(.5)), z+260); m = MT['tower']                          # sail-shaped top with a spire
    for a, b in ((-1, 1),): pts = [(-22, 0), (22, 0), (20, 14), (10, 27), (-4, 36), (-22, 40)]; [BT.poly(m, [f.p(p, d, h) for p, h in (pts if sg > 0 else pts[::-1])], [(.27+p/400, .1+h/300) for p, h in (pts if sg > 0 else pts[::-1])]) for sg, d in ((1, 17), (-1, -17))]; [BT.poly(m, [f.p(p0, 17, h0), f.p(p1, 17, h1), f.p(p1, -17, h1), f.p(p0, -17, h0)], [(.27, .1), (.33, .1), (.33, .15), (.27, .15)]) for (p0, h0), (p1, h1) in zip(pts[1:]+pts[:1], pts[2:]+pts[:2])]
    for h, w in ((40, 2.6), (62, 1.2)): tbox(*f.p(-19, 0, 0)[:2], w*1.6, w*1.6, z+260+h-4, z+260+h+(22 if h < 60 else 16), 2, .5, taper=.5)
    for dx, dy, w, d, h, q, ro in ((95, -30, 46, 38, 262, 3, .3), (170, 60, 44, 44, 224, 0, 1.08), (-60, 90, 40, 40, 229, 1, .3), (110, 105, 42, 34, 176, 2, .3), (-215, 40, 48, 40, 213, 3, .3), (-265, -60, 46, 40, 205, 3, .3), (230, -80, 38, 30, 150, 1, .3), (-20, -120, 50, 36, 190, 2, .3), (55, -130, 36, 36, 165, 0, .8), (290, 40, 40, 28, 118, 0, .3), (-330, 90, 44, 36, 160, 1, .3), (-90, -190, 40, 30, 128, 2, .3)): x, y = X+dx, Y+dy; z = g(x, y); tbox(x, y, w, d, z, z+h, q, ro)
    x, y = X+400, Y+150; z = g(x, y); tbox(x, y, 60, 40, z, z+42, 2); tbox(x, y, 24, 24, z+42, z+112, 2); tbox(x, y, 20, 20, z+112, z+126, 0); tbox(x, y, 18, 18, z+126, z+140, 0, taper=.15)                                                                   # city hall
    for k in range(330):                                  # the basin: blocks getting lower with distance from the core
        x = r.uniform(X-900, -1330); y = r.normal(-150, 270); 
        if inland(np.array([x]), np.array([y]))[0] < 30 or tree.query([x, y])[0] < 330 or y > 330: continue
        dd = math.hypot(x-X, y-Y); h = r.uniform(7, 16)+max(0, 70*math.exp(-(dd/260)**2)*r.random()); z = g(x, y)
        if z > 60: continue
        tbox(x, y, r.uniform(18, 46), r.uniform(16, 34), z, z+4+h, int(r.choice([0, 0, 2, 2, 1])), .3+r.normal(0, .04))
    INFO['downtown'] = [X, Y]
def overpass(TZ, i=OVER):
    """freeway bridge over the western descent, green signs on its parapet"""
    c = at(i, 0, 0); n = T[i, :2]/np.linalg.norm(T[i, :2]); t = np.array([-n[1], n[0]])*-1; W = 76; f = Fr(c[:2]-t*W-n*0, t, P[i, 2]+7.2)       # front faces the oncoming cars
    la = MT['la']; MT['la'] = MT['conc']; f.n = -n; f.box('concrete', 0, 2*W, -13, 0, 0, 1.5, sky=.8); [f.box('concrete', 0, 2*W, d, d+.35, 1.5, 2.45, 'u') for d in (-13, -.35)]
    for l in (W-15.8-W_, W+15.8+W_): f.box('concrete', l-.9, l+.9, -11, -2, -9, 0, 'tu'); f.box('concrete', l-1.5, l+1.5, -12.4, -.6, -.9, 0, 'tu')
    for l0, l1 in ((0, W-26-W_), (W+26+W_, 2*W)): f.poly('concrete', [(l0, 0, -9), (l1, 0, -9), (l1, 0, 0), (l0, 0, 0)], [.6]*4)
    MT['la'] = la
    for l in np.linspace(8, 2*W-8, 7): f.box('steel', l, l+.16, -6.6, -6.4, 1.5, 10.5, 'ut'); f.box('steel', l-2, l+2.2, -6.6, -6.4, 10.4, 10.55); [f.box('warm', l+q, l+q+.7, -6.65, -6.35, 10.28, 10.4) for q in (-2, 1.5)]
    INFO['overpass'] = [int(i), float(P[i, 2]+7.2)]
def wires(M, add):
    """timber pole line: returns pole positions, adds sagging cables"""
    J = []
    for a, b, l, st in ((640, 780, 17.4, 23), (1345, 1445, 17.6, 24), (1950, 2240, -17.4, 24), (CITY[0]-76, CITY[0]-6, 17.4, 23)):
        pr = None
        for i in range(a, b, st):
            p = wide(i, l+np.sign(l)*1.2*(K[i]*l < 0), 0); z = float(MT['TZ'](p[0], p[1])[0]); J.append((float(p[0]), float(p[1]), z, float(math.atan2(T[i, 1], T[i, 0])))); q = np.array([p[0], p[1], z]); u = LN[i]
            if pr is not None:
                for o_, h in ((-1.15, 10.2), (1.15, 10.2), (0, 8.1)):
                    A, B = pr[0]+pr[1]*o_+[0, 0, h], q+u*o_+[0, 0, h]; pts = [A*(1-t)+B*t-[0, 0, 4*.8*t*(1-t)] for t in np.linspace(0, 1, 6)]
                    V = [p_+d for p_ in pts for d in ([0, 0, .035], [u[0]*.03, u[1]*.03, -.02], [-u[0]*.03, -u[1]*.03, -.02])]; F = [(k*3+e, k*3+(e+1) % 3, k*3+3+(e+1) % 3, k*3+3+e) for k in range(5) for e in range(3)]; add('Wire', V, F, M['Dark'], np.ones((18, 3)), None, True)
            pr = (q, u)
    INFO['poles'] = J
def build(add, M, TZ, keepout):
    MT.update(conc=M['Concrete'], la=tmat('WindowLA', 'la', emis='la_e', estr=1.6, nrm='la_n', mr='la_mr', nstr=1.), roof=tmat('RoofTile', 'roof'), star=tmat('Pave', 'star', nrm='star_n', mr='star_mr', nstr=.6), tower=tmat('WindowTower', 'tower', emis='tower_e', estr=1.5, mr='tower_mr'), TZ=TZ); z = lambda x, y: float(TZ(x, y)[0])
    boulevard(); BT.flush(add, 'Blvd'); t_ = np.array([.30, -.954]); diner(Fr(np.array([-318., -306.])-t_*11, t_, P[BLV[1]+14, 2]-.2)); motel(road_fr(MOT+20, -34, -.2)); BT.flush(add, 'Diner'); sign(TZ); BT.flush(add, 'Sign', .8); observatory(); BT.flush(add, 'Obs'); pier(TZ); BT.flush(add, 'Pier'); marina(TZ); BT.flush(add, 'Marina')
    overpass(TZ); BT.flush(add, 'Over'); downtown(TZ); BT.flush(add, 'F_downtown', 1.); wires(M, add)
    # western strip: shops, murals and warehouses left and right of the descent into the city
    for a, b, lat in ((CITY[0]-22, OVER-13, 20.5), (CITY[0]+8, OVER-13, -20.5), (OVER+13, CITY[1]+18, -20.5)):
        s_ = float(a)
        while s_ < b-3.5: w = r.uniform(8.5, 13); f = road_fr(int(s_)+(0 if lat > 0 else int(w/DS)), lat, -.15); k = int(r.choice([8, 4, 10, 6, 2, 9, 0, 11])); shopb(f, w, k, int(r.random() < .3), 'hotel', depth=14, sign=int(r.integers(8)) if k not in (10, 11) else None, h=6.5*r.uniform(.9, 1.15)); keep(f, 0, w, -14, 2); s_ += w/DS+.1
        strip('la', a-2, b+1, [(np.sign(lat)*13.6, -.12), (lat+np.sign(lat)*.3, -.05)], sw='stone', step=4)
    gas(road_fr(GAS+14, -30, -.2)); BT.flush(add, 'West')
    # houses: (sample, lateral, kind) for the hill homes beside the road, then random infill on suitable slopes
    nm = 0
    steep = lambda p: np.ptp([z(p[0]+a, p[1]+b) for a, b in ((0, 0), (9, 0), (-9, 0), (0, 9), (0, -9))]) > 7.5
    hid = lambda p, h: steep(p) or z(*p)+h > min(sight(*p), clear(*p))+4 or p@SIGN_D-SIGN_C@SIGN_D < 200 and abs((p-SIGN_C)@SIGN_U) < 125 and (p-SIGN_C)@SIGN_D > -150          # never in front of the sign
    for i in [*range(br[1]+10, tu[0]-14, 9), *range(tu[1]+8, GAS-16, 9), *range(GAS+30, CITY[0]-24, 9)]:
        l = r.choice([-1, 1])*r.uniform(31, 48); k = int(r.integers(6)); p = P[i, :2]+LN[i, :2]*l
        if tree.query(p)[0] < 29 or hid(p, 8) or math.hypot((p[0]-OBS[0])/66, (p[1]-OBS[1])/38) < 1 or any(math.hypot(p[0]-a, p[1]-b) < c+11 for a, b, c in H): continue
        g = np.array([z(p[0]+6, p[1])-z(p[0]-6, p[1]), z(p[0], p[1]+6)-z(p[0], p[1]-6)])/12; to = -LN[i, :2]*np.sign(l); v = to*.9-g*1.2; modern(TZ, *p, math.atan2(v[1], v[0]), r.uniform(13, 18), r.uniform(7, 9), k); nm += 1
    print('modern houses', nm); ns = 0
    for _ in range(6000):
        i = r.integers(0, N); l = r.choice([-1, 1])*r.uniform(32, 210); p = P[i, :2]+LN[i, :2]*l; d = tree.query(p)[0]
        if ns >= 95 or d < 32 or z(*p) < 6 or beachy(*p) > .05 or p[1] > 420 or hid(p, 9) or math.hypot((p[0]-OBS[0])/66, (p[1]-OBS[1])/38) < 1: continue
        g = np.array([z(p[0]+6, p[1])-z(p[0]-6, p[1]), z(p[0], p[1]+6)-z(p[0], p[1]-6)])/12; sl = np.hypot(*g); u, v = (p-SIGN_C)@SIGN_D, (p-SIGN_C)@SIGN_U
        if sl > .42 or (abs(v) < 125 and -150 < u < 190) or any(math.hypot(p[0]-a, p[1]-b) < c+9 for a, b, c in H): continue
        v = (P[tree.query(p)[1], :2]-p); v = v/np.linalg.norm(v)-g*1.5; yaw = math.atan2(v[1], v[0])
        if r.random() < .30 and sl > .12: modern(TZ, *p, yaw, r.uniform(12, 16), 7.5, int(r.integers(6)))
        else: spanish(TZ, *p, yaw, int(r.integers(3, 6)), int(r.integers(2, 4)), int(r.choice([1, 1, 2])))
        ns += 1
    print('infill houses', ns); BT.flush(add, 'House')
    for k, (cx, cy, h, a, b_) in enumerate(((470, float(coast(470))-46, 20, 12, 11), (505, float(coast(505))-60, 11, 9, 9), (905, float(coast(905))-42, 22, 13, 12))): stack(add, cx, cy, h, a, b_, k, M)
    keepout += H; print('landmarks', {k: v for k, v in INFO.items() if k not in ('piers', 'poles', 'quay')})
