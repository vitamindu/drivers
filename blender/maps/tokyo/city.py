"""Buildings, signs and street level. Every facade is one segment of the city atlas (segments = the single buildings modelled in tex.py), one quad per 4 (street) or 8 (tower) floors."""
from geo import *
import marks
SEG = json.load(open(TEX+'/seg.json')); FL = (10/3,)*4+(4.,)*2; NF = (4,)*4+(8,)*2; TOP = (0, 320, 640, 960, 1280, 1664); PXH = (320,)*4+(384,)*2; GARAGE = I_T4+44; FR = 17.8+W0      # FR = building line
V2 = lambda a: np.asarray(a, float)[:2]
class City:
    def __init__(s, G, place, TZ, rng): s.G, s.place, s.TZ, s.r = G, place, TZ, rng; s.n = 0; s.occ = np.zeros((1200, 960), bool); s.sk = 0; s.sv = 0; s.sh = 0
    # ---- occupancy raster (2 m cells): nothing may stand in anything else
    def cells(s, c, hx, hy, yaw):
        r_ = math.hypot(hx, hy)+2; n = max(2, int(r_)); u, v = np.meshgrid(np.linspace(-hx, hx, max(2, int(hx)+1)), np.linspace(-hy, hy, max(2, int(hy)+1))); ca, sa = math.cos(yaw), math.sin(yaw); x = c[0]+u*ca-v*sa; y = c[1]+u*sa+v*ca
        return np.clip(((x+1200)/2).astype(int), 0, 1199).ravel(), np.clip(((y+760)/2).astype(int), 0, 959).ravel()
    def mark(s, c, hx, hy, yaw=0.): s.occ[s.cells(c, hx, hy, yaw)] = True
    def clear(s, c, hx, hy, yaw=0.): return not s.occ[s.cells(c, max(hx-1.6, 1), max(hy-1.6, 1), yaw)].any()
    def off(s, c, hx, hy, yaw, d):
        """footprint at least d from every centre line and on dry land"""
        ca, sa = math.cos(yaw), math.sin(yaw); q = np.array([[c[0]+a*hx*ca-b*hy*sa, c[1]+a*hx*sa+b*hy*ca] for a in (-1, 0, 1) for b in (-1, 0, 1)]); return tree.query(q)[0].min() > d and shore(q[:, 0], q[:, 1]).min() > 3
    def mid(s, c, w, dp, yaw, floors, k, d=FR+2, **kw):
        """tower where there is room for it"""
        if c[0] < -175 and c[1] < 322: return False                 # no towers on the temple hill
        if s.clear(c, w/2, dp/2, yaw) and s.off(c, w/2, dp/2, yaw, d): s.tower(c, w, dp, yaw, floors, k, **kw); s.n += 1; return True
        return False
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
        if not (tag or '').startswith('F'): s.mark(c, L/2, depth/2, yw)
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
        if r.random() < .7: k = int(r.integers(2, 6)); q = p0+d*np.linspace(.3, .7, k)[:, None]*L+n*.35; G.box('lgrey', np.c_[q, np.full(k, z0+4.62)], [[.42, .32, .30]], yw, faces='xXy')      # condensers on the canopy
        G.box('dark', [[*((p0+p1)/2+n*.5), z0+3.12]], [[L/2-.1, .5, .06]], yw, faces='yZz'); G.box('lwarm', [[*((p0+p1)/2+n*.9), z0+3.04]], [[L/2-.6, .05, .03]], yw, faces='yz')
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
            a, b = f(x, lat), f(e, lat); p0, p1 = (a, b) if sg > 0 else (b, a); mid = near(*((a+b)/2)[:2]); z0 = (P[mid, 2]-.12 if GRADE[mid] and F < 34 or RISE[mid] < 1.5 and not GRADE[mid] else level(*((a+b)/2)[:2])) if zf is None else zf; fl = int(r.integers(*floors))
            c = (V2(p0)+V2(p1))/2; dn = V2(p1)-V2(p0); dn /= np.hypot(*dn); back = c-np.array([dn[1], -dn[0]])*depth; ok = shore(*back) > 3 and shore(*c) > 3 and tree.query([back, V2(p0)-np.array([dn[1], -dn[0]])*depth, V2(p1)-np.array([dn[1], -dn[0]])*depth])[0].min() > F-1. and s.clear(back+(c-back)/2, np.hypot(*(V2(p1)-V2(p0)))/2, depth/2, math.atan2(dn[1], dn[0]))
            if ok:
                zt, c_, d, n, yw = s.bld(p0, p1, depth, z0, fl if k > 3 else (fl//2*2 if r.random() < .5 else fl), k, shop and k < 4, g, detail=detail)
                if dress and k < 4: s.dress(V2(p0), V2(p1), z0, zt, d, n, yw, rich)
                elif detail: s.crown(c_, zt, yw, np.hypot(*(V2(p1)-V2(p0))), depth)
                s.n += 1
            x = e
    def crown(s, c, zt, yw, w, depth, tag=None): 
        s.G.box('lred', [[c[0]+math.cos(yw)*w*.45*q, c[1]+math.sin(yw)*w*.45*q, zt+.8] for q in ((-1, 1) if tag is None else (1,))], [[.45, .45, .5]], yw, tag=tag, faces='xXyY' if tag is None else 'xXy')
        if s.r.random() < .3: s.G.box(str(s.r.choice(['lcool', 'lwarm', 'cyan', 'purp', 'lcool', 'orng'])), [[*c, zt-.7]], [[w/2+.12, depth/2+.12, .32]], yw, tag=tag, faces='xXyY')
        if s.r.random() < .35: s.G.box('grey', [[*c, zt+3]], [[w*.3, depth*.3, 3]], yw, tag=tag, faces='xXyYZ')
    def line(s, a, b, kinds, floors, depth=13., rich=1., z0=None, detail=2):
        """street front along a straight line a -> b (left to right seen from the front)"""
        r = s.r; a, b = V2(a), V2(b); L = np.hypot(*(b-a)); d = (b-a)/L; x = 0.
        while x < L-5:
            k = int(r.choice(kinds)); g = int(r.integers(len(SEG[k]))); w = SEG[k][g][2]; w = L-x if L-x-w < 6 else w; p0, p1 = a+d*x, a+d*(x+w); zz = level(*p0)+.05 if z0 is None else z0; nn = np.array([d[1], -d[0]])
            if not s.clear((p0+p1)/2-nn*depth/2, w/2, depth/2, math.atan2(d[1], d[0])): x += w; continue
            zt, c, dd, n, yw = s.bld(p0, p1, depth, zz, int(r.integers(*floors)), k, True, g, detail=detail); s.dress(p0, p1, zz, zt, dd, n, yw, rich); x += w; s.n += 1
    def tower(s, c, w, dp, yaw, floors, k, z0=None, tag=None, back=True, seg=None):
        c = V2(c); d = np.array([math.cos(yaw), math.sin(yaw)]); n = np.array([d[1], -d[0]]); p0, p1 = c-d*w/2+n*dp/2, c+d*w/2+n*dp/2; z0 = level(*c)-.3 if z0 is None else z0; zt, c_, *_ = s.bld(p0, p1, dp, z0, floors, k, False, seg, back=back, detail=0, tag=tag); s.crown(c, zt, yaw, w, dp, tag); return zt
def pave(G, i, l0, l1, dz=-.10, col=None, nq=1):
    """pavement strip between laterals l0 < l1 on the side of their sign"""
    sg = 1 if l0 > 0 else -1; L = [(l0, dz), (l1, dz)]; G.strip('Pave', i, L[::-1] if sg > 0 else L, uvw=[abs(l)/16-EDGE/16 for l, _ in (L[::-1] if sg > 0 else L)], uvs=.25)
def build(G, place, TZ, rng):
    C = City(G, place, TZ, rng); S2 = lambda a, b, s=2: np.unique(np.r_[np.arange(a, b, s), b]); F = FR; rl = (I_RAIL-3.5, I_RAIL+3.5)
    for c, hx, hy in ((TTOWER, 50, 50), (TWIN, 58, 24), (WHEEL, 20, 30), (PAGODA, 14, 14), (HALL, 22, 18), ((P[I_RAIL, 0], P[I_RAIL, 1]), 7, 200), ((-160, 440), 236, 15), ((95, 360), 14.5, 68), ((150, 492), 17, 17)): C.mark(c, hx, hy)      # landmarks, the open view down the pedestrian street, rail line
    # ---- pavements along every at-grade stretch
    for a, b in runs(GRADE & ~((idx > I_T8+70) & (idx < tu[1]+2))):
        for sg in (-1, 1): pave(G, S2(a, min(b, N)), sg*(EDGE-.05), sg*(EDGE+(8. if a < I_T6 or a > I_NEON-200 else 5.)))
    # ---- 1. scramble corner, then the neon streets
    marks.scramble(G, C)
    i1, i2, i4 = 100, I_T2-26, I_T4
    for sg in (1, -1): C.row(I_NEON-44 if sg < 0 else I_NEON+8, N, sg, F, [0, 1, 2, 0, 1], (5, 10), rich=1.); C.row(0, i1 if sg < 0 else 128, sg, F, [0, 0, 1, 1, 2], (5, 11), rich=1., skip=[rl])
    C.row(166, I_T4+94, -1, F, [0, 0, 1, 1, 2], (5, 10), rich=1.); C.row(176, i2, 1, F, [0, 1, 2], (5, 9), rich=1.); C.row(I_T2+30, I_T4+74, 1, F, [0, 1, 0, 2], (4, 9), rich=1.)
    C.row(I_T4+96, I_TOWER+95, -1, F+7, [3, 0, 3, 1], (4, 10), rich=.35, jitter=4); C.row(I_T6-88, I_T6+34, 1, F+3, [3, 0, 1], (3, 7), rich=.4, jitter=3)
    p = P[I_T2]+LN[I_T2]*(F+9.); yw = YAWT[I_T2]; C.mid(p, 20, 15, yw, 9, 2, d=F-1)                                     # inside of the second corner
    # second line above the streets: slabs and towers seen over the roofs
    for a, b, sides in ((I_NEON-60, N, (1, -1)), (0, 118, (1, -1)), (168, I_T4+96, (1, -1)), (I_T4+96, I_T6+40, (-1,))):
        for i in range(a, b, 17):
            for sg in sides if b != I_T6+40 or i < I_TOWER+80 else (1,): k = int(rng.choice([3, 4, 5, 4])); C.mid(at(i+int(rng.integers(-4, 5)), sg*rng.uniform(54, 68)), rng.uniform(20, 34), 18, YAWT[i]+(math.pi if sg < 0 else 0), int(rng.integers(12, 25)) if k > 3 else int(rng.integers(11, 18)), k, d=42, back=True)
    # ---- 2. blocks inside the lap and around it: the city seen across the corners
    for x0, x1, y0, y1, fl, n in ((-120, 520, 110, 400, (7, 24), 46), (-740, -560, 330, 640, (5, 15), 12), (-560, 80, 670, 800, (10, 26), 18), (180, 760, 480, 640, (8, 26), 30), (760, 900, -200, 480, (12, 34), 24), (-120, 85, 20, 110, (4, 9), 4), (600, 780, -300, 420, (8, 20), 8)):
        for _ in range(n*5):
            if n <= 0: break
            c = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)]); d_ = tree.query(c)[0]; k = int(rng.choice([4, 5, 4, 3])); n -= C.mid(c, rng.uniform(24, 42), rng.uniform(18, 26), YAWT[near(*c)]+(0 if latof(c[0], c[1], near(*c)) > 0 else math.pi), int(rng.integers(*fl)), k, d=40, back=True)
    # ---- 3. waterfront: brick warehouses inland, containers and cranes on the quay (marks)
    for i in range(tu[1]+22, I_RAMP+34, 25): marks.warehouse(G, C, at(i, 27.+W0), YAWT[i], TZ)
    for i in range(I_RAMP-90, I_RAMP+60, 19): C.mid(at(i, rng.uniform(80, 130)), rng.uniform(26, 40), 20, YAWT[i], int(rng.integers(6, 15)), int(rng.choice([3, 4, 5, 3])), d=60, back=True)
    # ---- 4. expressway: towers on the outside of the harbour sweeper, the bay stays open on the inside; canyon around the ramp hairpin
    C.row(br[1]+14, I_T17+30, -1, 25.+W0, [4, 4, 5, 5, 1, 3], (8, 20), depth=22, jitter=7, detail=1, shop=False, dress=False, minw=16); C.row(I_T17-62, I_T17+26, 1, 25.+W0, [4, 5, 3, 1], (7, 15), depth=20, jitter=5, detail=1, shop=False, dress=False, minw=14); C.row(I_T17+34, I_NEON-50, 1, 25.+W0, [4, 5, 1, 3], (6, 14), depth=20, jitter=5, detail=1, shop=False, dress=False, minw=14); C.row(I_T17+36, I_NEON-46, -1, 25.+W0, [4, 5, 3, 1], (8, 18), depth=20, jitter=5, detail=1, shop=False, dress=False, minw=14)
    for i in range(br[1]+10, I_NEON-40, 15): sg = -1 if i < I_T17+20 else 1; C.mid(at(i, sg*rng.uniform(80, 112)), rng.uniform(28, 44), 26, YAWT[i], int(rng.integers(20, 42)), int(rng.integers(4, 6)), d=62, back=True)
    ks = ['s0', 'h2', 's2', 'h7', 's3', 'h9', 's1', 'h4']; n = 0      # advertising on steel frames, turned towards the traffic
    for i, sg in [(q, -1) for q in range(br[1]+22, I_T17-60, 34)]+[(I_T17-24, 1), (I_T17+10, 1), (I_T17+46, -1), (I_T17+84, -1), (I_NEON-96, -1)]+[(I_RAMP-150, 1), (I_RAMP-64, 1)]:
        k = ks[n % 8]; n += 1; hw = 4.7 if k[0] == 's' else 5.6; h = hw*(1.25 if k[0] == 's' else .5); q = at(i, sg*(EDGE+.9+hw*.93)); ang = YAWT[i]-math.pi/2+sg*.42; t = np.array([math.cos(ang), math.sin(ang)]); z = P[i, 2]+5.2
        if tree.query([q[:2]-t*hw, q[:2]+t*hw])[0].min() < EDGE or shore(*q[:2]) < 4 or not C.clear(q, hw, 2.5, ang): continue
        G.sign(k, q[:2], t, hw, z, z+h, .5, 'dark'); g = min(level(*q[:2]), TZ(*q[:2]))-.4; G.box('dark', [[*(q[:2]+t*f*hw*.55-np.array([t[1], -t[0]])*.5), (g+z+h*.8)/2] for f in (-1, 1)], [[.32, .32, (z+h*.8-g)/2]], ang, faces='xXyY'); G.lamp([[*at(i-8, sg*(10.+W0))[:2], z+1]], .75, 8.5)
    # ---- 5. far skyline, a few meshes
    n = 0
    for _ in range(3200):
        a = rng.uniform(0, 2*math.pi); rr = rng.uniform(420, 2700); p = np.array([100+rr*math.cos(a), 150+rr*math.sin(a)]); d_ = tree.query(p)[0]
        if n > 280: break
        if d_ < 170 or shore(*p) < 20 or np.hypot(p[0]-SKYTREE[0], p[1]-SKYTREE[1]) < 130 or (-1000 < p[0] < -100 and p[1] < 335) or (p[1] < -300 and abs(p[0]+250) > 420) or not C.clear(p, 24, 24): continue
        k = int(rng.choice([4, 5, 4, 3])); clus = .5+.8*fbm(p[:1]/400, p[1:]/400, 1., 2, 9)[0]; h = int((rng.uniform(7, 22)+26*max(0, clus-.35)*rng.random())*(1.2 if d_ > 700 else 1)); C.tower(p, rng.uniform(26, 58), rng.uniform(20, 34), math.atan2(p[1]-150, p[0]-100)-math.pi/2+rng.uniform(-.5, .5), h, k, tag='F'+str(int((a % (2*math.pi))//(math.pi/3))), back=False); n += 1
    print('buildings', C.n, 'far', n)
    street(G, C, place, rng); [G.lamp(np.array([at(i, sg*(15.2+W0), 3.4) for sg in (-1, 1)]), .7, 7.5) for i in list(range(I_NEON-40, N, 7))+list(range(0, 112, 7))+list(range(170, I_T4+94, 7)) if ok_(i)]; marks.build(G, C, place, TZ, rng)
ok_ = lambda i: abs(i-I_RAIL) > 5 and not 112 < i < 176
def street(G, C, place, rng):
    """vending machines, poles with cables, taxis, small clutter"""
    ok = ok_; ZL = {1: [(I_NEON-10, N), (0, 112), (178, I_T2-24), (I_T2+30, I_T4+74)], -1: [(I_NEON-40, N), (0, 100), (176, I_T4+94)]}; inz = lambda i, sg: any(a <= i < b for a, b in ZL[sg]); every = lambda st: [i for a, b in ((I_NEON-40, N), (0, I_T4+94)) for i in range(a+3, b, st)]
    for i in every(12):
        for sg in (1, -1):
            if not ok(i) or rng.random() > .62 or not inz(i, sg): continue
            q = int(rng.integers(1, 4)); yw = YAWT[i]+(math.pi if sg < 0 else 0)
            for j in range(q):
                c = at(i, sg*(16.95+W0), 0)+T[i]*(j*1.06); m = int(rng.integers(8)); d = np.array([math.cos(yw), math.sin(yw)]); f = V2(c)-np.array([-d[1], d[0]])*.36; z = c[2]-.1; G.wall('WindowShop', f-d*.5, f+d*.5, z+.02, z+1.88, (m*128/2048+.001, 1-(584+214)/1024, (m*128+116)/2048, 1-586/1024)); G.box('dark' if m == 3 else ['red', 'c2', 'lgrey', 'dark', 'c3', 'lgrey', 'c4', 'purp'][m], [[c[0], c[1], z+.95]], [[.5, .36, .93]], yw, faces='xXZ')
            G.lamp([[*V2(at(i, sg*(15.6+W0))), P[i, 2]+1.4]], .30, 2.6)
    pol = [i for i in every(14) if ok(i) and inz(i, 1)]
    for a, b in zip(pol, pol[1:]+[None]):                    # utility poles, left side
        p = at(a, 13.75+W0, 0.); t = T[a]; L_ = LN[a]; place('pole', *p, YAWT[a])
        if b is None or not 0 < b-a < 30: continue
        q = at(b, 13.75+W0, 0.); n = 5; u = np.linspace(0, 1, n)[:, None]
        for dl, h, sag in ((-.9, 10.1, .5), (0, 10.25, .45), (.9, 10.1, .55), (.15, 8.6, .8), (-.1, 8.1, .9), (.05, 7.6, .7)): A_ = p+L_*dl+[0, 0, h]; B_ = q+LN[b]*dl+[0, 0, h]; z = A_*(1-u)+B_*u-np.array([0, 0, 1])*sag*4*u*(1-u); G.poly('black', z, .032 if h > 9 else .05, sides=3)
        if rng.random() < .7: e = at(a, 18.+W0, rng.uniform(6.5, 9)); A_ = p+[0, 0, 8.4]; z = A_*(1-u)+e*u-np.array([0, 0, 1])*1.4*u*(1-u); G.poly('black', z, .035, sides=3)
    for i in every(9):
        for sg in (1, -1):
            if ok(i) and rng.random() < .24 and inz(i, sg): p = at(i, sg*(14.85+W0), -.1); place('taxi' if rng.random() < .72 else 'van', *p, YAWT[i]-math.pi/2+(math.pi if sg > 0 else 0)+rng.uniform(-.02, .02))
