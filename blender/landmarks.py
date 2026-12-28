"""Landmarks merged into world.glb: hillside village + church, harbour, lighthouse, stone terraces, rock stacks, pit building and grandstand.
build(add) is called by world.py; add(name, V, F, material, col(sun, sky, 1), uv, smooth) creates the mesh."""
from layout import *
TEX = os.path.join(RAW, 'tex'); r = np.random.default_rng(11); UP = np.array([0, 0, 1.])
def tmat(name, tex, tint=None, rough=.85, emis=None, estr=1.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, rough=rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .3
    def img(f): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{TEX}/{f}.png', check_existing=True); return t.outputs[0]
    c = img(tex)
    if tint: x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; nt.links.new(c, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); c = x.outputs[2]
    nt.links.new(c, b.inputs['Base Color'])
    if emis: nt.links.new(img(emis), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = estr
    return m
TINTS = [(1, .97, .90), (1, .80, .52), (.98, .66, .48), (.97, .88, .70), (.88, .52, .36), (.80, .84, .82)]
class Batch:
    """collects quads/tris per material, flat shaded"""
    def __init__(s): s.d = {}
    def poly(s, m, pts, uv, sky=None):
        V, F, U, C = s.d.setdefault(m, ([], [], [], [])); k = len(V); V += [np.asarray(p, float) for p in pts]; U += list(uv); C += [1.]*len(pts) if sky is None else sky; F.append(tuple(range(k, k+len(pts))))
    def flush(s, add, name, sun=None, maxv=60000):
        for m, (V, F, U, C) in s.d.items():
            V = np.array(V); sv = sunvis(V[:, 0], V[:, 1], V[:, 2]) if sun is None else np.full(len(V), sun); add(f'{name}_{m.name}', V, F, m, np.c_[sv, C, np.ones(len(V))], U, False)
        s.d = {}
BT = Batch()
def wallquad(m, a, b, z0, z1, cell=None, sky=(.6, 1.), scale=3.):
    """vertical quad from a to b (xy), outward = right of a->b; cell = atlas cell or None for metric uv"""
    L = math.hypot(b[0]-a[0], b[1]-a[1])
    if cell is None: uv = [(0, z0/scale), (L/scale, z0/scale), (L/scale, z1/scale), (0, z1/scale)]
    else: x, y = (cell % 4)/4, 1-(cell//4+1)/4; e = .003; uv = [(x+e, y+e), (x+.25-e, y+e), (x+.25-e, y+.25-e), (x+e, y+.25-e)]
    BT.poly(m, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], uv, [sky[0]]*2+[sky[1]]*2)
def boxm(m, c, t, hx, hy, z0, z1, scale=3., sky=(.7, 1.), top=True):
    u = np.array([-t[1], t[0]]); q = [np.array(c[:2])+t*sx*hx+u*sy*hy for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for i in range(4): wallquad(m, q[i], q[(i+1) % 4], z0, z1, None, sky, scale)
    if top: BT.poly(m, [(*p, z1) for p in q], [(p@t/scale, p@u/scale) for p in q])
WIN = [0, 1, 2, 3, 4, 5, 6, 7, 12]; WP = {'w': [.17, .14, .12, .10, .12, .05, .14, .08, .08]}
def roof(q, z, ov, pitch, mr, mw, hip=False, thick=.16):
    """q: footprint corners ccw (front-left first), ridge along the longer side"""
    q = np.array(q); c = q.mean(0); a = q[1]-q[0]; b = q[3]-q[0]; la, lb = np.linalg.norm(a), np.linalg.norm(b)
    if lb > la: q = np.roll(q, -1, 0); a, b = q[1]-q[0], q[3]-q[0]; la, lb = lb, la
    a /= la; b /= lb; h = lb/2*pitch; o = ov; E = [q[0]-a*o-b*o, q[1]+a*o-b*o, q[2]+a*o+b*o, q[3]-a*o+b*o]; ze = z-o*pitch; hp = lb/2*.95 if hip else -o; R0 = (q[0]+q[3])/2+a*hp; R1 = (q[1]+q[2])/2-a*hp; zr = z+h; sl = math.hypot(lb/2+o, h+o*pitch)/3; w = (la+2*o)/3; k = (hp+o)/3
    for A, B, r0, r1 in ((E[0], E[1], R0, R1), (E[2], E[3], R1, R0)): BT.poly(mr, [(*A, ze), (*B, ze), (*r1, zr), (*r0, zr)], [(0, 0), (w, 0), (w-k, sl), (k, sl)]); BT.poly(mr, [(*A, ze-thick), (*B, ze-thick), (*B, ze), (*A, ze)], [(0, .02), (w, .02), (w, .06), (0, .06)], [.6]*4)
    if hip:
        for A, B, R in ((E[1], E[2], R1), (E[3], E[0], R0)): BT.poly(mr, [(*A, ze), (*B, ze), (*R, zr)], [(0, 0), ((lb+2*o)/3, 0), ((lb/2+o)/3, sl)])
    else:
        for A, B, R in ((q[1], q[2], (q[1]+q[2])/2), (q[3], q[0], (q[3]+q[0])/2)): x, y = .5, .25; BT.poly(mw, [(*A, z), (*B, z), (*R, zr)], [(.51, .26), (.74, .26), (.625, .26+.24*min(1, h/3))])
        for s_, R in ((-1, R0), (1, R1)):                 # barge boards
            for e in (E[0] if s_ < 0 else E[1], E[3] if s_ < 0 else E[2]): p = [(*e, ze-thick), (*R, zr-thick), (*R, zr), (*e, ze)]; p = p if np.dot(np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))[:2], a*s_) > 0 else p[::-1]; BT.poly(mr, p, [(0, .02), (sl, .02), (sl, .06), (0, .06)], [.7]*4)
    q2 = [E[0], E[3], E[2], E[1]]; BT.poly(mr, [(*p, ze-thick) for p in q2], [(0, .02)]*4, [.35]*4)
def house(TZ, x, y, yaw, nx, ny, fl, MW, MR, MS, shop=False, terrace=True, hip=None):
    f = np.array([math.cos(yaw), math.sin(yaw)]); u = np.array([-f[1], f[0]]); hw, hd = nx*1.5, ny*1.5; c = np.array([x, y]); q = [c+f*hd-u*hw*1, c+f*hd+u*hw, c-f*hd+u*hw, c-f*hd-u*hw]   # front faces f, ccw
    g = np.array([TZ(*p)[0] for p in q]+[TZ(x, y)[0]]); lo, hi = np.nanmin(g), np.nanmax(g); z0 = min(hi, lo+3.2)+.05; zb = lo-1.5; fh = 3.; m = MW[r.integers(len(MW))]
    for e in range(4):
        A, B = q[e], q[(e+1) % 4]; n = nx if e % 2 == 0 else ny; wallquad(MS, A, B, zb, z0, None, (.4, .7)); front = e == 0; door = r.integers(n)
        for j in range(n):
            a, b = A+(B-A)*j/n, A+(B-A)*(j+1)/n
            for k in range(fl):
                if front and k == 0: cell = 9 if shop and r.random() < .7 else 8 if j == door else r.choice([7, 3, 0, 1])
                elif e == 2 or r.random() < (.12 if front else .45): cell = 10 if r.random() < .7 else 7
                elif front and k > 0 and r.random() < .3: cell = 4
                else: cell = r.choice(WIN, p=WP['w'])
                wallquad(m, a, b, z0+k*fh, z0+(k+1)*fh, cell, (.6 if k == 0 else .9, 1.))
                if cell == 4 and front: boxm(MS, (a+b)/2+f*.5, u, 1.2, .55, z0+k*fh+.12, z0+k*fh+.26); 
        if front and shop and r.random() < .7:            # awning
            w_ = [A+(B-A)*.08, A+(B-A)*.92]; m2 = mat('Awning%d' % r.integers(3), [(.55,.05,.03), (.62,.58,.50), (.05,.16,.28)][r.integers(3)], rough=.9); BT.poly(m2, [(*(w_[0]+f*1.9), z0+2.25), (*(w_[1]+f*1.9), z0+2.25), (*w_[1], z0+2.85), (*w_[0], z0+2.85)], [(0, 0)]*4)
    zt = z0+fl*fh; roof(q, zt, .45, r.uniform(.36, .46), MR, m, r.random() < .35 if hip is None else hip)
    if r.random() < .75: p = c+u*r.uniform(-.6, .6)*hw+f*r.choice([-1, 1])*hd*.45; boxm(MS, p, f, .32, .42, zt+.3, zt+hd*.45+1.3); boxm(MR, p, f, .42, .52, zt+hd*.45+1.3, zt+hd*.45+1.42)
    if terrace and hi-lo > 1.0: tz = max(z0-2.4 if hi-lo > 3 else z0-.15, lo-.2); d = r.uniform(2.5, 4.5); p = c+f*(hd+d/2); boxm(MS, p, f, d/2, hw+r.uniform(.5, 2.5), min(zb, tz-4.5), tz)
    return zt
def church(TZ, x, y, yaw, MW, MR, MS):
    f = np.array([math.cos(yaw), math.sin(yaw)]); u = np.array([-f[1], f[0]]); c = np.array([x, y]); lo = min(TZ(*(c+f*a+u*b))[0] for a in (-12, 0, 12) for b in (-5, 5)); hi = max(TZ(*(c+f*a+u*b))[0] for a in (-12, 0, 12) for b in (-5, 5)); z0 = hi+.1; m = MW[0]; m2 = MW[3]
    boxm(MS, c+f*2, f, 17, 9, lo-2, z0-.05); q = [c+f*10.5-u*4.5, c+f*10.5+u*4.5, c-f*10.5+u*4.5, c-f*10.5-u*4.5]; H_ = 9.
    for e in range(4):
        A, B = q[e], q[(e+1) % 4]; n = 3 if e % 2 == 0 else 7
        for j in range(n):
            for k in range(3): wallquad(m, A+(B-A)*j/n, A+(B-A)*(j+1)/n, z0+k*3, z0+k*3+3, 15 if e == 0 and j == 1 and k == 0 else 5 if (e % 2 and k == 1 and j % 2) or (e == 0 and k == 2 and j == 1) else 10)
    roof(q, z0+H_, .5, .55, MR, m)
    t = c+f*7.5+u*7.1; W = 2.55; S_ = [t+f*W-u*W, t+f*W+u*W, t-f*W+u*W, t-f*W-u*W]; hs = [(4.5, 10), (4.5, 5), (4.5, 10), (4.5, 13), (5.2, 14)]; z = z0-1.5; wallquad
    for i, (h, cell) in enumerate(hs):
        for e in range(4): wallquad(m2, S_[e], S_[(e+1) % 4], z, z+h, cell)
        z += h; boxm(MS, t, f, W+.28, W+.28, z-.02, z+.28, top=True)
    for i in range(8):                                   # octagonal lantern + dome
        a, b = [t+2.0*np.array([math.cos(k), math.sin(k)]) for k in (i*math.pi/4, (i+1)*math.pi/4)]; wallquad(m2, a, b, z+.28, z+2.6, 10)
        for j in range(4): p = lambda k, an: (t[0]+2.2*math.cos(k)*math.cos(an), t[1]+2.2*math.cos(k)*math.sin(an), z+2.6+2.5*math.sin(k)); k0, k1 = j*math.pi/8, min((j+1)*math.pi/8, 1.56); BT.poly(MR, [p(k0, i*math.pi/4), p(k0, (i+1)*math.pi/4), p(k1, (i+1)*math.pi/4), p(k1, i*math.pi/4)], [(i*.55, j*.32), (i*.55+.55, j*.32), (i*.55+.5, j*.32+.32), (i*.55+.05, j*.32+.32)])
    boxm(mat('Dark', (.03,.03,.03)), t, f, .06, .06, z+5, z+7.2); boxm(mat('Dark', (.03,.03,.03)), t, f, .06, .5, z+6.3, z+6.42)
def stack(add, cx, cy, h, rx, ry, seed, M):               # sea stack: ledged, tapering column
    nu, nv = 30, 20; a = np.linspace(0, 2*np.pi, nu, endpoint=False); V = []
    for j in range(nv):
        v = j/(nv-1); z = -7+(h+7)*v; led = .10*((v*7+seed) % 1 > .55); rad = (1.08-.55*v**1.6+led)*(1 if v < .90 else 1-(v-.90)*4.5); x_ = np.cos(a); y_ = np.sin(a)
        n = 1+.38*fbm(x_*1.4+seed*9, y_*1.4+v*1.1, 1., 4, 5+seed)+.14*fbm(x_*5+seed, y_*5+v*7, 1., 3, 9); V.append(np.c_[cx+rx*rad*n*x_+v*h*.10*math.cos(seed), cy+ry*rad*n*y_, z+1.6*fbm(x_*2+seed*3, y_*2+v, 1., 3, 77)*(1+v)])
    V = np.concatenate(V+[[[V[-1][:, 0].mean(), V[-1][:, 1].mean(), h+1.2]]]); F = [(j*nu+i, j*nu+(i+1) % nu, (j+1)*nu+(i+1) % nu, (j+1)*nu+i) for j in range(nv-1) for i in range(nu)]+[((nv-1)*nu+i, (nv-1)*nu+(i+1) % nu, nv*nu) for i in range(nu)]
    sv = sunvis(V[:, 0], V[:, 1], V[:, 2]+3); hz = np.clip((V[:, 2]+7)/(h+7), 0, 1); add('T_stack', V, F, M['Terrain'], np.c_[sv, .55+.45*hz, 0*sv], None, True)
def lathe(add, M, x, y, prof, m, seg=20, sun=None):
    V = [(x+q*math.cos(a), y+q*math.sin(a), z) for q, z in prof for a in np.linspace(0, 2*np.pi, seg+1)]; n = seg+1; F = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(len(prof)-1) for i in range(seg)]; U = [(q*a, z) for q, z in prof for a in np.linspace(0, 2*np.pi, n)]; V = np.array(V); sv = sunvis(V[:, 0], V[:, 1], V[:, 2]+1); add('LH', V, F, M[m], np.c_[sv, np.ones((len(V), 2))], U, True)
INFO = {}
def build(add, M, TZ, keepout):
    """keepout: list that receives (x, y, radius) discs where no vegetation may stand"""
    z = lambda x, y: float(TZ(x, y)[0]); MW = [tmat(f'WindowVillage{i}', 'village', t_, .9, 'village_e', 2.2) for i, t_ in enumerate(TINTS)]; MR = tmat('RoofTile', 'roof'); MS = tmat('StoneWall', 'stone'); H = []
    church(TZ, 566, -112, math.radians(222), MW, MR, MS); H.append((566, -112, 16)); H.append((566+8, -112-6, 12)); INFO['church'] = (566, -112)
    e = .5; got = 0
    cand = np.c_[r.uniform(440, 745, 5000), r.uniform(-235, 60, 5000)]; score = np.hypot((cand[:, 0]-555)/1.25, cand[:, 1]+125)+r.uniform(0, 34, 5000); d = tree.query(cand)[0]
    for k in np.argsort(score):
        x, y = cand[k]
        if got >= 52: break
        g = np.array([z(x+4, y)-z(x-4, y), z(x, y+4)-z(x, y-4)])/8; sl = np.hypot(*g)
        if d[k] < 21 or z(x, y) < 9 or sl > .95: continue
        nx, ny, fl = r.integers(2, 5), r.integers(2, 4), r.choice([1, 2, 2, 3, 3]); R = math.hypot(nx, ny)*1.5
        if any(math.hypot(x-a, y-b) < R+c_*.72+.5 for a, b, c_ in H): continue
        yaw = math.atan2(-g[1], -g[0]) if sl > .08 else math.radians(225); yaw = .7*yaw+.3*math.radians(225) if abs(yaw-math.radians(-135)) > 2.6 else yaw; yaw = round(yaw/math.radians(15))*math.radians(15)+r.normal(0, .05); house(TZ, x, y, yaw, nx, ny, fl, MW, MR, MS); H.append((x, y, R)); got += 1
    BT.flush(add, 'Village')
    # harbour: quay, front row, second row, jetty, pontoons
    ys = lambda x: float(np.interp(0, *(lambda q: (q[1], q[0]))((lambda yy: (yy, inland(np.full(200, float(x)), yy)))(np.linspace(-240, -40, 200)))))
    xs = np.linspace(222, 362, 15); edge = [(x, ys(x)-1.0) for x in xs]
    for (xa, ya), (xb, yb) in zip(edge, edge[1:]):       # stone quay wall + paved apron
        wallquad(MS, (xa, ya), (xb, yb), -3, 2.75, None, (.5, 1)); BT.poly(MS, [(xa, ya, 2.75), (xb, yb, 2.75), (xb, yb+13, 2.78), (xa, ya+13, 2.78)], [(xa/5, 0), (xb/5, 0), (xb/5, 2.6), (xa/5, 2.6)]); BT.poly(MS, [(xb, yb+13, 2.78), (xa, ya+13, 2.78), (xa, ya+13, 0), (xb, yb+13, 0)], [(0, 0), (3, 0), (3, .9), (0, .9)])
    for j, x in enumerate(np.linspace(228, 356, 10)):
        i = np.interp(x, xs, [q[1] for q in edge]); nx = 3 if j % 3 else 4; sx = (np.interp(x+3, xs, [q[1] for q in edge])-np.interp(x-3, xs, [q[1] for q in edge]))/6; yaw = math.atan2(-1, sx); house(TZ, x, i+17.5, yaw, nx, 3, int(r.choice([2, 3, 3, 4])), MW, MR, MS, shop=True, terrace=False, hip=False); H.append((x, i+17.5, 9))
    for j, x in enumerate(np.linspace(238, 350, 7)):
        i = np.interp(x, xs, [q[1] for q in edge]); house(TZ, x+r.uniform(-3, 3), i+38+r.uniform(-2, 4), math.radians(-90+r.uniform(-12, 12)), 3, 2, int(r.choice([2, 2, 3])), MW, MR, MS); H.append((x, i+38, 8))
    INFO['quay'] = [(float(a), float(b)+9.5) for a, b in edge]; INFO['harbour'] = (292, -100); BT.flush(add, 'Harbour'); wood = mat('Wood', (.20,.145,.095), rough=.9); piers = []
    for x in (254, 292, 330):
        y0_ = np.interp(x, xs, [q[1] for q in edge]); boxm(wood, (x, y0_-24), np.array([0, 1.]), 24, 1.2, .55, .85); piers.append((x, y0_)); [boxm(wood, (x+sg*1.25, y0_-k), np.array([0, 1.]), .14, .14, -3, 1.9) for k in range(4, 48, 8) for sg in (-1, 1)]
    INFO['piers'] = piers; BT.flush(add, 'Pier')
    # scattered farmhouses with cypress avenues: above the start straight, on the climb, along the western descent
    for x, y, yaw, nx, ny, fl in ((-470, -205, -90, 4, 3, 2), (-215, -215, -100, 5, 3, 2), (-60, -235, -80, 3, 3, 2), (-800, -60, 180, 5, 3, 2), (-800, 95, 200, 4, 3, 2), (300, 235, -140, 4, 3, 2), (660, 95, -100, 4, 3, 2), (-1040, -120, -20, 4, 3, 2), (-520, 60, -120, 4, 3, 2)):
        if tree.query([x, y])[0] > 20 and z(x, y) > 6: house(TZ, x, y, math.radians(yaw), nx, ny, fl, MW, MR, MS); H.append((x, y, 13)); INFO.setdefault('farms', []).append((x, y))
    # dry stone terrace walls (track-parallel)
    for lo, hi, sg, lats in ((20, 190, 1, (24, 35, 47)), (1885, 2010, 1, (22, 31, 41, 52)), (1905, 2010, -1, (20, 30)), (610, 690, 1, (21, 30)), (1140, 1225, -1, (22,))):
        for l in lats:
            for a in range(lo, hi, 4):
                if any(math.hypot(P[a, 0]+LN[a, 0]*sg*l-h[0], P[a, 1]+LN[a, 1]*sg*l-h[1]) < h[2]+4 for h in H) or (a//24+int(l)) % 5 == 0: continue
                pa, pb = [(P[k % N]+LN[k % N]*sg*(l+1.6*math.sin(k*.11+l)))[:2] for k in (a, a+4)]; za, zb = z(*pa), z(*pb)
                if min(tree.query(pa)[0], tree.query(pb)[0]) < 14 or abs(za-zb) > 4: continue
                t_ = (pb-pa)/np.linalg.norm(pb-pa); n_ = np.array([-t_[1], t_[0]])*.28; Q = [pa-n_, pb-n_, pb+n_, pa+n_]; L_ = np.linalg.norm(pb-pa); zz = [za, zb, zb, za]
                for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)): ww = np.linalg.norm(Q[i]-Q[j]); BT.poly(MS, [(*Q[i], zz[i]-1.2), (*Q[j], zz[j]-1.2), (*Q[j], zz[j]+.95), (*Q[i], zz[i]+.95)], [(a*.66, 0), (a*.66+ww/3, 0), (a*.66+ww/3, .72), (a*.66, .72)], [.5, .5, 1, 1])
                BT.poly(MS, [(*Q[i], zz[i]+.95) for i in range(4)], [(a*.66, 0), (a*.66+L_/3, 0), (a*.66+L_/3, .18), (a*.66, .18)])
    BT.flush(add, 'Terrace')
    # lighthouse
    x, y = 838, -354; b = z(x, y); INFO['lighthouse'] = (x, y); H.append((x, y, 16))
    boxm(M['Concrete'], (x, y), np.array([1., 0]), 5.5, 5.5, b-4, b+.5, 1.); BT.flush(add, 'LH')
    pr = lambda t: 3.0-1.15*t; HT = 25; lev = np.linspace(0, 1, 6)
    for k in range(5): a, c_ = lev[k], lev[k+1]; lathe(add, M, x, y, [(pr(a), b+.5+a*HT), (pr(c_), b+.5+c_*HT)], 'Red' if k in (1, 3) else 'White')
    zt = b+.5+HT; lathe(add, M, x, y, [(1.85, zt-.6), (2.9, zt), (2.9, zt+.25), (1.5, zt+.25)], 'White'); lathe(add, M, x, y, [(1.25, zt+.25), (1.25, zt+2.9)], 'Lamp', 12); lathe(add, M, x, y, [(1.75, zt+2.8), (1.7, zt+3.0), (1.1, zt+3.9), (.2, zt+4.4), (.12, zt+5.6), (0, zt+5.7)], 'Red', 14)
    for k in np.linspace(0, 2*np.pi, 12, endpoint=False): c_ = (x+2.75*math.cos(k), y+2.75*math.sin(k)); boxm(M['Dark'], c_, np.array([1., 0]), .035, .035, zt+.25, zt+1.35)
    for k in np.linspace(0, 2*np.pi, 6, endpoint=False): c_ = (x+1.3*math.cos(k), y+1.3*math.sin(k)); boxm(M['Dark'], c_, np.array([1., 0]), .05, .05, zt+.25, zt+2.9)
    lathe(add, M, x, y, [(2.78, zt+1.3), (2.78, zt+1.38)], 'Dark', 24); house(TZ, x-14, y+9, math.radians(200), 3, 2, 1, MW[:1], MR, MS); H.append((x-14, y+9, 8)); BT.flush(add, 'LHx')
    # sea stacks (framed at the tunnel exit / western descent, the cape and the start straight)
    for k, (cx, cy, h, a, b_) in enumerate(((-1085, -505, 44, 19, 15), (-1135, -560, 27, 15, 13), (-1050, -585, 15, 11, 9), (-1190, -470, 19, 12, 14), (925, -420, 30, 14, 12), (955, -365, 17, 10, 11), (980, -60, 26, 13, 15), (120, -505, 21, 15, 11), (165, -535, 10, 9, 8), (560, -455, 13, 10, 9))): stack(add, cx, cy, h, a, b_, k, M)
    INFO['stacks'] = [(-1085, -505), (925, -420), (980, -60), (120, -505)]
    # pit building and grandstand on the pad left of the start line
    c = lambda i, l: (P[i % N]+LN[i % N]*l)[:2]; gz = P[0, 2]; t_ = T[0, :2]/np.linalg.norm(T[0, :2]); glass = mat('PitGlass', (.03,.045,.06), metal=.2, rough=.08); wh = M['White']; con = M['Concrete']; dk = M['Dark']; red = M['Red']; lit = mat('WindowPit', (.2,.15,.1), emit=(1, .72, .42), estr=2.5)
    p = c(2, 22.); boxm(con, p, t_, 33, 5, gz-1.5, gz+.05, 1.); f = p-LN[0, :2]*4.6
    boxm(wh, p+LN[0, :2]*.6, t_, 32, 4.2, gz, gz+3.7, 1.); boxm(con, p-LN[0, :2]*.3, t_, 33, 5.4, gz+3.7, gz+4.1, 1.); boxm(glass, p+LN[0, :2]*.8, t_, 30, 3.8, gz+4.1, gz+6.9, 1.); boxm(wh, p-LN[0, :2]*.8, t_, 33.5, 6.2, gz+6.9, gz+7.35, 1.); boxm(red, p-LN[0, :2]*7.05, t_, 33.5, .05, gz+6.88, gz+7.37, 1., top=False)
    for k in range(9): q_ = p-LN[0, :2]*3.62+t_*(-28+k*7); boxm(dk, q_, t_, 2.7, .06, gz+.05, gz+3.1, 1.); boxm(lit, q_-LN[0, :2]*.05, t_, 2.4, .03, gz+2.55, gz+2.85, 1.); boxm(red if k % 2 else wh, q_+t_*3.5-LN[0, :2]*.3, t_, .22, .3, gz, gz+3.7, 1.); boxm(wh, p-LN[0, :2]*3.1+t_*(-28+k*7), t_, .06, .06, gz+4.1, gz+6.9, 1.)
    H += [(*(p+t_*k), 13) for k in (-28, -14, 0, 14, 28)]; s_ = c(38, 24.); u_ = LN[0, :2]
    for k in range(9): boxm(con, s_+u_*(-5+k*1.05), t_, 24, .53, gz-1.4, gz+.5+k*.52, 1.); boxm(M['Dark'] if k % 2 else red, s_+u_*(-5+k*1.05+.12), t_, 23.5, .22, gz+.5+k*.52, gz+.62+k*.52, 1.)
    boxm(con, s_+u_*5.0, t_, 24, .2, gz-1.4, gz+9.6, 1.)
    for k in range(7): boxm(wh, s_+u_*4.6+t_*(-23+k*7.67), t_, .13, .18, gz+4, gz+9.7, 1.)
    rf = [(-24.5, -5.8, 10.5), (24.5, -5.8, 10.5), (24.5, 5.6, 9.5), (-24.5, 5.6, 9.5)]; W3 = lambda a, b, h: (*(s_+t_*a+u_*b), gz+h); BT.poly(wh, [W3(*q) for q in rf], [(q[0], q[1]) for q in rf]); BT.poly(wh, [W3(a, b, h-.35) for a, b, h in rf[::-1]], [(q[0], q[1]) for q in rf[::-1]], [.5]*4)
    for i in range(4): a, b = rf[i], rf[(i+1) % 4]; BT.poly(red if i == 0 else wh, [W3(a[0], a[1], a[2]-.35), W3(b[0], b[1], b[2]-.35), W3(*b), W3(*a)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    H += [(*(s_+t_*k), 13) for k in (-20, -7, 7, 20)]; INFO['stand'] = (s_.tolist(), t_.tolist(), u_.tolist(), float(gz)); INFO['pit'] = p.tolist(); BT.flush(add, 'Pit')
    keepout += H; print('houses', got+17, 'landmarks', {k: v for k, v in INFO.items() if k != 'piers'})
