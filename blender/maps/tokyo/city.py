"""Buildings, signs and street level. Every facade is one segment of the city atlas (segments = the single buildings modelled in tex.py), one quad per 4 (street) or 8 (tower) floors."""
from geo import *
import marks
SEG = json.load(open(TEX+'/seg.json')); FL = (10/3,)*4+(4.,)*2; NF = (4,)*4+(8,)*2; TOP = (0, 320, 640, 960, 1280, 1664); PXH = (320,)*4+(384,)*2; GARAGE = 262
V2 = lambda a: np.asarray(a, float)[:2]
class City:
    def __init__(s, G, place, TZ, rng): s.G, s.place, s.TZ, s.r = G, place, TZ, rng; s.used = []; s.n = 0; s.sv = 0; s.sh = 0
    def fac(s, p0, p1, z0, floors, k, seg, off=0., tag=None):
        """facade quads for one face; crops the segment horizontally, whole floors vertically"""
        a, b, w = SEG[k][seg]; L = np.hypot(*(V2(p1)-V2(p0))); q = min(1., L/w) if L < w*.86 else 1.; o = off*(1-q); u0, u1 = a+(b-a)*o, a+(b-a)*(o+q); m = NF[k]; n = int(math.ceil(floors/m)); f = np.minimum(floors-np.arange(n)*m, m); y0 = 1-(TOP[k]+PXH[k]-1.0)/2048; h = (PXH[k]-2.)/2048; z = z0+np.arange(n)*m*FL[k]
        s.G.wall('WindowCity', [V2(p0)]*n, [V2(p1)]*n, z, z+f*FL[k], (u0, y0, u1, y0+h*f/m), tag); return z0+floors*FL[k]
    def shop(s, p0, p1, z0, row=None):
        """4.5 m shop front out of the 48 m strips (8 units of 6 m)"""
        L = np.hypot(*(V2(p1)-V2(p0))); n = max(1, round(L/6)); t = np.linspace(0, 1, n+1)[:, None]; q = V2(p0)*(1-t)+V2(p1)*t; j = (s.sh+np.arange(n)) % 24; s.sh += n+(s.sh % 3 == 0); y = 1-(j//8*192+191)/1024; e = .0006
        s.G.wall('WindowShop', q[:-1], q[1:], z0, z0+4.5, (j % 8/8+e, y, (j % 8+1)/8-e, y+190/1024)); c = (q[:-1]+q[1:])/2; d = (V2(p1)-V2(p0))/L; nn = np.array([d[1], -d[0]]); bright = np.where(np.isin(j, (10, 19)), 0, 1.); s.G.lamp(np.c_[c+nn*1.6, np.full(n, z0+2.6)], .75*bright+.01, 3.6); return z0+4.5
    def bld(s, p0, p1, depth, z0, floors, k, shop=True, seg=None, back=False, detail=2, tag=None, roof=True):
        """box building, front p0->p1 (left to right seen from the front)"""
        r = s.r; p0, p1 = V2(p0), V2(p1); L = np.hypot(*(p1-p0)); d = (p1-p0)/L; n = np.array([d[1], -d[0]]); q0, q1 = p0-n*depth, p1-n*depth; seg = int(np.argmin([abs(g[2]-L)+r.uniform(0, 5) for g in SEG[k]])) if seg is None else seg; z = z0
        yw = math.atan2(d[1], d[0]); c = (p0+p1)/2-n*depth/2
        if shop: s.shop(p0, p1, z0); z = z0+4.5; s.G.box('grey', [[*(p0-n*depth/2), z0+2.25], [*(p1-n*depth/2), z0+2.25]], [[.05, depth/2, 2.25]], yw, faces='x' if detail < 0 else 'xX', tag=tag)
        zt = s.fac(p0, p1, z, floors, k, seg, 0, tag); s.fac(p1, q1, z, floors, k, seg, r.random(), tag); s.fac(q0, p0, z, floors, k, seg, r.random(), tag)
        if back: s.fac(q1, q0, z, floors, k, seg, 0, tag)
        if roof: s.G.quads('NeonPaint', [[[*p0, zt], [*p1, zt], [*q1, zt], [*q0, zt]]], None, 'roof', tag)
        if tag is None: s.G.blocker(c, (L/2, depth/2), yw, zt)
        if detail > 0 and roof:
            s.G.box('grey', [[*((p0+p1)/2+n*.06), zt+.35]], [[L/2+.12, .16, .4]], yw, faces='xXyYZ', tag=tag); w = r.uniform(.18, .3)*L; s.G.box('conc', [[*(c+d*r.uniform(-.2, .2)*L), zt+1.7]], [[w, depth*.2, 1.7]], yw, faces='xXyYZ', tag=tag)
        return zt, c, d, n, yw
    # -------------------------------------------------------- signs and clutter on a street building
    def dress(s, p0, p1, z0, zt, d, n, yw, rich=1.):
        r = s.r; L = np.hypot(*(p1-p0)); G = s.G
        for e, sg in ((p0+d*.55, 1), (p1-d*.55, -1)):        # projecting vertical signs at the lot edges
            if r.random() > .42+.4*rich: continue
            z = z0+5.0+r.uniform(0, 1.2); m = r.integers(1, 3+int(rich > .7))
            for _ in range(m):
                hw = r.choice([.6, .72, .85, 1.05], p=[.35, .3, .2, .15]); h = hw*8*r.uniform(.92, 1.0)
                if z+h > zt+1.5: break
                s.sv = (s.sv+r.integers(1, 6)) % 32; c = e+n*(hw+.22); G.sign(f'v{s.sv}', c, n*(1 if sg > 0 else -1), hw, z, z+h, .34, r.choice(['dark', 'grey', 'black']), both=True); G.box('steel', [[*(e+n*.15), z+h*.2], [*(e+n*.15), z+h*.8]], [[.05, .2, .05]], yw, faces='xXZz'); z += h+r.uniform(.25, .9)
        if r.random() < .55*rich: hw = min(L*.42, r.uniform(2.6, 4.6)); z = z0+4.7+r.choice([0, 3.33, 6.66]); G.sign(f'h{r.integers(12)}', (p0+p1)/2+n*.22, d, hw, z, z+hw*.5, .3, 'dark')
        if r.random() < .30*rich and zt-z0 < 42:             # roof billboard on a frame
            hw = min(L*.47, 6.4); k = f's{r.integers(4)}' if r.random() < .5 else f'h{r.integers(12)}'; h = hw*(1.25 if k[0] == 's' else .5); z = zt+1.4; c = (p0+p1)/2-n*1.; G.sign(k, c, d, hw, z, z+h, .5, 'dark'); q = c+d*np.array([[-.7*hw], [0], [.7*hw]]); G.box('dark', np.c_[q, np.full(3, zt+.7)], [[.12, .12, .8]], yw, faces='xXyY')
        if r.random() < .5: G.beam('lred', [[*(p0+d*L*.5-n*3), zt]], [[*(p0+d*L*.5-n*3), zt+4.5]], .05, sides=3)
        if r.random() < .7: k = int(r.integers(2, 6)); q = p0+d*np.linspace(.3, .7, k)[:, None]*L+n*.35; G.box('lgrey', np.c_[q, np.full(k, z0+4.62)], [[.42, .32, .30]], yw, faces='xXyYZ')      # condensers on the canopy
        G.box('dark', [[*((p0+p1)/2+n*.5), z0+3.12]], [[L/2-.1, .5, .06]], yw, faces='xXyYZz'); G.box('lwarm', [[*((p0+p1)/2+n*.9), z0+3.04]], [[L/2-.6, .05, .03]], yw, faces='yYz')
    def row(s, i0, i1, sg, F, kinds, floors, depth=14., rich=1., jitter=1.2, skip=(), detail=2, zf=None, shop=True, minw=9, dress=True):
        """street front along the track, samples i0..i1 on side sg; skip = [(a,b)] sample gaps"""
        r = s.r; x = float(i0)
        while x < i1-4:
            k = int(r.choice(kinds)); g = int(r.integers(len(SEG[k]))); w = SEG[k][g][2]*r.uniform(.94, 1.06)
            if w < minw or k > 3 and w > 45: g = int(np.argmax([(minw < q[2] < 45)*r.random() for q in SEG[k]])); w = min(SEG[k][g][2], 45.)
            e = x+w/DS; hit = next(((a, b) for a, b in skip if x < b and e > a), None)
            if hit: 
                if hit[0]-x > 5: e = hit[0]
                else: x = hit[1]; continue
            if e > i1: e = i1
            if (e-x)*DS < 5: x = e; continue
            lat = F+r.uniform(0, jitter); f = lambda q, l: (lambda a, t: at(a, sg*l)*(1-t)+at(a+1, sg*l)*t)(int(math.floor(q)), q-math.floor(q))
            a, b = f(x, lat), f(e, lat); p0, p1 = (a, b) if sg > 0 else (b, a); mid = near(*((a+b)/2)[:2]); z0 = (P[mid, 2]-.12 if GRADE[mid] or RISE[mid] < 1.5 else level(*((a+b)/2)[:2])) if zf is None else zf; fl = int(r.integers(*floors))
            c = (V2(p0)+V2(p1))/2; dn = V2(p1)-V2(p0); dn /= np.hypot(*dn); back = c-np.array([dn[1], -dn[0]])*depth; ok = shore(*back) > 3 and shore(*c) > 3 and tree.query([back, V2(p0)-np.array([dn[1], -dn[0]])*depth, V2(p1)-np.array([dn[1], -dn[0]])*depth])[0].min() > F-1.
            if ok:
                zt, c_, d, n, yw = s.bld(p0, p1, depth, z0, fl if k > 3 else (fl//2*2 if r.random() < .5 else fl), k, shop and k < 4, g, detail=detail)
                if dress and k < 4: s.dress(V2(p0), V2(p1), z0, zt, d, n, yw, rich)
                elif detail: s.crown(c_, zt, yw, np.hypot(*(V2(p1)-V2(p0))), depth)
                s.n += 1
            x = e
    def crown(s, c, zt, yw, w, depth, tag=None): 
        s.G.box('lred', [[c[0]+math.cos(yw)*w*.45*q, c[1]+math.sin(yw)*w*.45*q, zt+.8] for q in (-1, 1)], [[.45, .45, .5]], yw, tag=tag, faces='xXyYZ')
        if s.r.random() < .3: s.G.box(str(s.r.choice(['lcool', 'lwarm', 'cyan', 'purp', 'lcool', 'orng'])), [[*c, zt-.7]], [[w/2+.12, depth/2+.12, .32]], yw, tag=tag, faces='xXyY')
        if s.r.random() < .35: s.G.box('grey', [[*c, zt+3]], [[w*.3, depth*.3, 3]], yw, tag=tag, faces='xXyYZ')
    def line(s, a, b, kinds, floors, depth=13., rich=1., z0=None, detail=2):
        """street front along a straight line a -> b (left to right seen from the front)"""
        r = s.r; a, b = V2(a), V2(b); L = np.hypot(*(b-a)); d = (b-a)/L; x = 0.
        while x < L-5:
            k = int(r.choice(kinds)); g = int(r.integers(len(SEG[k]))); w = SEG[k][g][2]; w = L-x if L-x-w < 6 else w; p0, p1 = a+d*x, a+d*(x+w); zz = level(*p0)+.05 if z0 is None else z0; zt, c, dd, n, yw = s.bld(p0, p1, depth, zz, int(r.integers(*floors)), k, True, g, detail=detail); s.dress(p0, p1, zz, zt, dd, n, yw, rich); x += w; s.n += 1
    def tower(s, c, w, dp, yaw, floors, k, z0=None, tag=None, back=True, seg=None):
        c = V2(c); d = np.array([math.cos(yaw), math.sin(yaw)]); n = np.array([d[1], -d[0]]); p0, p1 = c-d*w/2+n*dp/2, c+d*w/2+n*dp/2; z0 = level(*c)-.3 if z0 is None else z0; zt, c_, *_ = s.bld(p0, p1, dp, z0, floors, k, False, seg, back=back, detail=0, tag=tag); s.crown(c, zt, yaw, w, dp, tag); return zt
def pave(G, i, l0, l1, dz=-.10, col=None, nq=1):
    """pavement strip between laterals l0 < l1 on the side of their sign"""
    sg = 1 if l0 > 0 else -1; L = [(l0, dz), (l1, dz)]; G.strip('Pave', i, L[::-1] if sg > 0 else L, uvw=[abs(l)/16-13.6/16 for l, _ in (L[::-1] if sg > 0 else L)], uvs=.25)
def build(G, place, TZ, rng):
    C = City(G, place, TZ, rng); X, R = I_CROSS, I_RAIL; gaps = [(X-7, X+7), (R-3.5, R+3.5)]; S2 = lambda a, b, s=2: np.unique(np.r_[np.arange(a, b, s), b])
    # ---- pavements along every at-grade stretch
    for a, b in runs(GRADE):
        for sg in (-1, 1): w = 8. if (a+b)/2 < 700 or a > 1500 else 10.; pave(G, S2(a, min(b, N)), sg*13.55, sg*(13.55+w))
    # ---- 1. neon street
    F = 17.8
    for sg in (1, -1):
        C.row(1866, N, sg, F, [0, 1, 2], (5, 9), rich=.8); C.row(0, 432, sg, F, [0, 0, 1, 1, 2], (5, 11), rich=1., skip=[(X-17.8, X+(17.8 if sg > 0 else 20.5)), gaps[1]])
    C.row(432, 538, 1, F, [0, 1, 3, 3], (4, 8), rich=.45, jitter=2.5); C.row(432, 462, -1, F+1, [0, 3], (4, 6), rich=.5)
    # second line above the street: slabs and towers seen over the roofs
    for i in list(range(1870, N, 24))+list(range(6, 420, 23)):
        for sg in (1, -1):
            if abs(i-X) < 14 or abs(i-R) < 9: continue
            k = int(rng.choice([3, 4, 5, 4])); w = rng.uniform(20, 38); C.tower(at(i+int(rng.integers(-4, 5)), sg*rng.uniform(47, 60)), w, 18, yawT[i]+(math.pi if sg < 0 else 0), int(rng.integers(13, 26)) if k > 3 else int(rng.integers(12, 19)), k, back=False)
    # ---- 2. scramble crossing: side streets north and south, corner screens
    xc = P[X, 0]; yc = P[X, 1]; za = P[X, 2]-.10; hw = 13.5
    for sg in (1, -1):                                       # sg=1: south side (left of a westbound car), sg=-1 north
        y = lambda l: yc-sg*l; G.quads('Pave', np.array([[[xc-hw-1, y(13.6), za], [xc+hw+1, y(13.6), za], [xc+hw+1, y(135), za], [xc-hw-1, y(135), za]]])[:, ::-sg], np.array([[[.5, 0], [.98, 0], [.98, 30], [.5, 30]]])[:, ::-sg])
        for e, a, b in ((1, 33.5, 132), (-1, 33.5, 132)): a = 46 if e < 0 and sg < 0 else a; p, q = (xc+e*hw, y(a)), (xc+e*hw, y(b)); fl = (e*sg > 0); C.line(q if fl else p, p if fl else q, [0, 1, 2, 1], (5, 9), rich=1.)
        a, b = (xc-22, y(134)), (xc+22, y(134)); zt, *_ = C.bld(b if sg < 0 else a, a if sg < 0 else b, 14, za, 11, 2, True); G.sign('s0' if sg > 0 else 's2', (xc, y(133.6)), (sg, 0), 11, za+9, za+9+13.75, .5); G.lamp([[xc, y(l), za+7] for l in (30, 55, 80, 105)], .8, 7.5)
    corner = [((xc+hw, yc-17.6), 'S'), ((xc-hw, yc+17.6), 'N')]
    # zebra stripes, painted over the road and the plaza
    def stripes(sl, lat, ln_=4.4, wd=.45, z=.012): 
        s0 = X+np.asarray(sl)/DS; lat = np.broadcast_to(lat, s0.shape); f = lambda s_, l: np.stack([at(int(math.floor(a)), b)*(1-(a-math.floor(a)))+at(int(math.floor(a))+1, b)*(a-math.floor(a)) for a, b in zip(s_, l)])+[0, 0, z]
        h = ln_/2/DS; G.quads('NeonPaint', np.stack([f(s0-h, lat+wd/2), f(s0-h, lat-wd/2), f(s0+h, lat-wd/2), f(s0+h, lat+wd/2)], 1), None, 'paint')
    lt = np.arange(-11.2, 11.3, .95); [stripes(np.full(len(lt), q), lt) for q in (-11.2, 11.2)]; [stripes(np.linspace(-6.6, 6.6, len(lt))*q, lt, 3.0) for q in (1, -1)]
    for sg in (1, -1): yy = yc-sg*np.arange(17.2, 31, 1.0); G.quads('NeonPaint', np.stack([np.stack([np.full(len(yy), xc+a), yy+b, np.full(len(yy), za+.015)], 1) for a, b in ((-hw+1.5, -.25), (hw-1.5, -.25), (hw-1.5, .25), (-hw+1.5, .25))], 1)[::1][:6], None, 'paint')
    marks.crossing(G, C, xc, yc, za, hw)
    # ---- 3. park quarter: low town houses on the inside, the big city behind
    C.row(552, 640, 1, 24., [3, 0], (2, 5), rich=.25, jitter=5, shop=False, dress=False)
    for i in range(470, 760, 15):
        for sg, l0 in ((1, 88), (1, 150)):
            p = at(i, sg*rng.uniform(l0, l0+30)); C.tower(p, rng.uniform(26, 40), 20, yawT[i]+rng.choice([0, .4]), int(rng.integers(10, 24)), int(rng.choice([3, 4, 5])), back=True)
    # ---- 4. waterfront: brick warehouses inland, containers and cranes on the quay (marks)
    for i in range(912, 1140, 24): p = at(i, 27.); marks.warehouse(G, C, p, yawT[i], TZ)
    for i in range(905, 1150, 21): C.tower(at(i, rng.uniform(95, 135)), rng.uniform(28, 42), 20, yawT[i], int(rng.integers(7, 17)), int(rng.choice([3, 4, 5, 3])), back=False) if not 975 < i < 1035 else 0
    # ---- 5. expressway canyon: office towers close to the parapet, lower blocks between
    for sg, F_, sk in ((-1, 25., ()), (1, 25., ((1407, 1432),))): C.row(1425, 1862, sg, F_, [4, 4, 5, 5, 1, 3], (7, 17), depth=22, jitter=7, skip=sk+((1800, 1806),), detail=1, shop=False, dress=False, minw=16)
    for i in range(1430, 1860, 17):
        for sg in (-1, 1):
            p = at(i, sg*rng.uniform(75, 105)); 
            if tree.query(p[:2])[0] > 60 and np.hypot(p[0]-TWIN[0], p[1]-TWIN[1]) > 105 and shore(*p[:2]) > 25: C.tower(p, rng.uniform(28, 46), 26, yawT[i], int(rng.integers(20, 44)), int(rng.integers(4, 6)), back=True)
    ks = ['s0', 'h2', 's2', 'h7', 's3', 'h9', 's1', 'h4']; n = 0      # expressway level advertising on steel frames, turned towards the traffic
    for i in range(1424, 1850, 30):
        sg = 1 if n % 2 else -1; k = ks[n % 8]; hw = 4.7 if k[0] == 's' else 5.6; h = hw*(1.25 if k[0] == 's' else .5); q = at(i, sg*(14.3+hw*.93)); n += 1; ang = yawT[i]-math.pi/2+sg*.42; t = np.array([math.cos(ang), math.sin(ang)]); z = P[i, 2]+5.2
        if tree.query([q[:2]-t*hw, q[:2]+t*hw])[0].min() < 13.8 or shore(*q[:2]) < 4: continue
        G.sign(k, q[:2], t, hw, z, z+h, .5, 'dark'); g = level(*q[:2])-.4; G.box('dark', [[*(q[:2]+t*f*hw*.55-np.array([t[1], -t[0]])*.5), (g+z+h*.8)/2] for f in (-1, 1)], [[.32, .32, (z+h*.8-g)/2]], ang, faces='xXyY'); G.lamp([[*at(i-8, sg*10.)[:2], z+1]], .75, 8.5)
    # ---- 6. far skyline, one mesh
    n = 0
    for _ in range(2600):
        a = rng.uniform(0, 2*math.pi); rr = rng.uniform(420, 2700); p = np.array([120+rr*math.cos(a), 120+rr*math.sin(a)]); d_ = tree.query(p)[0]
        if n > 330: break
        if d_ < 190 or shore(*p) < 20 or np.hypot(p[0]-SKYTREE[0], p[1]-SKYTREE[1]) < 130 or np.hypot(p[0]-TTOWER[0], p[1]-TTOWER[1]) < 130 or (np.hypot(p[0]+640, p[1]) < 240) or (p[1] < -300 and abs(p[0]+250) > 420): continue
        k = int(rng.choice([4, 5, 4, 3])); clus = .5+.8*fbm(p[:1]/400, p[1:]/400, 1., 2, 9)[0]; h = int((rng.uniform(7, 22)+26*max(0, clus-.35)*rng.random())*(1.2 if d_ > 700 else 1)); C.tower(p, rng.uniform(26, 58), rng.uniform(20, 34), math.atan2(p[1]-150, p[0]-100)-math.pi/2+rng.uniform(-.5, .5), h, k, tag='F'+str(int((a % (2*math.pi))//(math.pi/3))), back=False); n += 1
    print('buildings', C.n, 'far', n)
    street(G, C, place, rng, gaps); [G.lamp(np.array([at(i, sg*15.2, 3.4) for sg in (-1, 1)]), .6, 6.5) for i in list(range(1868, N, 7))+list(range(0, 530, 7)) if ok_(i)]; marks.build(G, C, place, TZ, rng)
ok_ = lambda i: abs(i-I_RAIL) > 3
def street(G, C, place, rng, gaps):
    """vending machines, poles with cables, taxis, small clutter"""
    ok = lambda i: not any(a-2 < i < b+2 for a, b in gaps); sg_ = lambda i: (1, -1)
    for i in list(range(1868, N, 13))+list(range(4, 530, 11)):
        for sg in (1, -1):
            if not ok(i) or rng.random() > .62 or (sg < 0 and i > 458): continue
            q = int(rng.integers(1, 4)); yw = yawT[i]+(math.pi if sg < 0 else 0)
            for j in range(q):
                c = at(i, sg*16.95, 0)+T[i]*(j*1.06); m = int(rng.integers(8)); d = np.array([math.cos(yw), math.sin(yw)]); f = V2(c)-np.array([-d[1], d[0]])*.36; z = c[2]-.1; G.wall('WindowShop', f-d*.5, f+d*.5, z+.02, z+1.88, (m*128/2048+.001, 1-(584+214)/1024, (m*128+116)/2048, 1-586/1024)); G.box('dark' if m == 3 else ['red', 'c2', 'lgrey', 'dark', 'c3', 'lgrey', 'c4', 'purp'][m], [[c[0], c[1], z+.95]], [[.5, .36, .93]], yw, faces='xXZ')
            G.lamp([[*V2(at(i, sg*15.6)), P[i, 2]+1.4]], .30, 2.6)
    pol = [i for i in list(range(1870, N, 14))+list(range(6, 534, 14)) if ok(i)]
    for a, b in zip(pol, pol[1:]+[None]):                    # utility poles, left side
        p = at(a, 13.75, 0.); t = T[a]; L_ = LN[a]; place('pole', *p, yawT[a])
        if b is None or not 0 < b-a < 30: continue
        q = at(b, 13.75, 0.); n = 5; u = np.linspace(0, 1, n)[:, None]
        for dl, h, sag in ((-.9, 10.1, .5), (0, 10.25, .45), (.9, 10.1, .55), (.15, 8.6, .8), (-.1, 8.1, .9), (.05, 7.6, .7)): A_ = p+L_*dl+[0, 0, h]; B_ = q+LN[b]*dl+[0, 0, h]; z = A_*(1-u)+B_*u-np.array([0, 0, 1])*sag*4*u*(1-u); G.poly('black', z, .032 if h > 9 else .05, sides=3)
        if rng.random() < .7: e = at(a, 18., rng.uniform(6.5, 9)); A_ = p+[0, 0, 8.4]; z = A_*(1-u)+e*u-np.array([0, 0, 1])*1.4*u*(1-u); G.poly('black', z, .035, sides=3)
    for i in list(range(1874, N, 9))+list(range(0, 535, 9)):
        for sg in (1, -1):
            if ok(i) and rng.random() < .33 and not (sg < 0 and i > 470): p = at(i, sg*14.85, -.1); place('taxi' if rng.random() < .72 else 'van', *p, yawT[i]-math.pi/2+(math.pi if sg > 0 else 0)+rng.uniform(-.02, .02))
