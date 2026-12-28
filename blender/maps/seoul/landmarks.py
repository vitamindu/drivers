"""Seoul landmarks: palace gate, wall and halls, hanok village, N Seoul Tower, tapering supertall, rainbow-jet bridge, white arch bridge, road signs, start gantry."""
from batch import *
from city import wall, shops, foot, rect, lerp, KEEPOUT, FOOT, fits, base, FA, NS, HN, FR, CO, DK, WH, STL
r = np.random.default_rng(33); u = r.uniform; RD = M('Red')
def kroof(c, t, w, d, z, h, ov=1.2, lift=.55, ridge=.55, nu=8, nv=4, under='wall', thick=.22, wh=True):
    """Korean hipped roof: concave slopes, corners swept up and out, white-mortared ridges. w x d = walls, ridge = ridge length / w"""
    t = np.asarray(t[:2], float)/np.linalg.norm(t[:2]); n = np.array([-t[1], t[0]]); c = np.asarray(c[:2], float); a, b = w/2+ov, d/2+ov; rl = w/2*ridge
    def pt(e, s, v):                                       # e side 0..3, s -1..1 along the eave, v 0 eave .. 1 ridge
        k = abs(s)**3*lift; sw = 1+.05*abs(s)**4*(1-v)
        E_ = {0: (s*a*sw, -b-k*.35), 1: (a+k*.35, s*b*sw), 2: (-s*a*sw, b+k*.35), 3: (-a-k*.35, -s*b*sw)}[e]; R = {0: (s*rl, 0), 1: (rl, 0), 2: (-s*rl, 0), 3: (-rl, 0)}[e]
        x, y = E_[0]*(1-v)+R[0]*v, E_[1]*(1-v)+R[1]*v; return np.r_[c+t*x+n*y, z+h*(.52*v+.48*v*v)+k*(1-v)**2]
    for e in range(4):
        L = 2*(a if e % 2 == 0 else b); m = nu if e % 2 == 0 else max(4, nu//2); sl = math.hypot(b if e % 2 == 0 else a-rl, h); S_ = np.linspace(-1, 1, m+1); Vv = np.linspace(0, 1, nv+1); V = np.array([pt(e, s, v) for v in Vv for s in S_]); rep = max(1, round(sl/4)); U = np.array([(s*L/2/16*(1-.35*v), v*rep*.25*.98+.002) for v in Vv for s in S_])
        if rep > 1:                                        # the tile strip is 4 m: split the slope at its borders
            V2, U2, F = [], [], []; vv = sorted(set(np.r_[Vv, np.arange(1, rep)/rep].round(4)))
            for v0, v1 in zip(vv, vv[1:]):
                q = min(int((v0+1e-4)*rep), rep-1); k = len(V2); V2 += [pt(e, s, v) for v in (v0, v1) for s in S_]; U2 += [(s*L/2/16*(1-.35*v), .001+.248*np.clip(v*rep-q, 0, 1)) for v in (v0, v1) for s in S_]; F += [(k+i, k+i+1, k+i+m+2, k+i+m+1) for i in range(m)]
            V, U = np.array(V2), np.array(U2)
        else: F = [(j*(m+1)+i, j*(m+1)+i+1, (j+1)*(m+1)+i+1, (j+1)*(m+1)+i) for j in range(nv) for i in range(m)]; U[:, 1] = np.array([.001+.248*v for v in Vv for s in S_])
        nz = np.full(len(V), 1.); mesh('Giwa', V, F, HN, nz*.6, nz, U, True)
        edge = [pt(e, s, 0) for s in S_]; wl = {0: lambda s: (s*w/2, -d/2), 1: lambda s: (w/2, s*d/2), 2: lambda s: (-s*w/2, d/2), 3: lambda s: (-w/2, -s*d/2)}[e]; yb, hh = HAN['dan'] if under == 'dan' else (7+2.72, .26); v0_, v1_ = ((yb+1.68)/16, (yb+1.98)/16) if under == 'dan' else ((yb+.02)/16, (yb+.24)/16)
        for i in range(m):                                 # tile edge, then the soffit back to the wall head
            p, q = edge[i], edge[i+1]; p2, q2 = [np.r_[c+t*wl(s)[0]+n*wl(s)[1], z-.05] for s in (S_[i], S_[i+1])]; dn = [0, 0, thick]; x0_, x1_ = i*.4, i*.4+L/m; quad(HN, [p-dn, q-dn, q, p], [(x0_/16, .02), (x1_/16, .02), (x1_/16, .035), (x0_/16, .035)], sky=.8); quad(HN, [p2-dn, q2-dn, q-dn, p-dn], [(x0_/16, v0_), (x1_/16, v0_), (x1_/16, v1_), (x0_/16, v1_)], sky=[.4, .4, .7, .7])
    if wh:                                                 # ridge and hips
        A, B = np.r_[c-t*rl, z+h], np.r_[c+t*rl, z+h]; hw = .16+.012*w; boxm(WH, c, t, rl+.15, hw, z+h-.15, z+h+.25+.012*w); boxm(DK, c, t, rl+.25, hw*1.15, z+h+.25+.012*w, z+h+.36+.012*w); [boxm(DK, c+t*rl*q, t, .22, hw*1.5, z+h-.2, z+h+.6+.02*w) for q in (-1, 1)]
        for e, s in ((0, -1), (0, 1), (2, -1), (2, 1)):
            q = [pt(e, s, v) for v in (0, .33, .66, 1)]
            for p0, p1 in zip(q, q[1:]):
                dr = tri(p1-p0); sd_ = np.array([-dr[1], dr[0], 0])*hw*.7; up_ = np.array([0, 0, .24]); quad(WH, [p0-sd_, p1-sd_, p1-sd_+up_, p0-sd_+up_]); quad(WH, [p1+sd_, p0+sd_, p0+sd_+up_, p1+sd_+up_]); quad(DK, [p0-sd_+up_, p1-sd_+up_, p1+sd_+up_, p0+sd_+up_])
            quad(WH, [q[0]+sd_, q[0]-sd_, q[0]-sd_+up_, q[0]+sd_+up_])
def hwall(q, z0, z1, row='wall', bays=None, x0=None, sky=(.5, .5, .75, .75)):
    for i in range(4):
        a, b = q[i], q[(i+1) % 4]; L = math.dist(a, b); s = 3.2 if row == 'wall' else 4.; n = max(1, round(L/s)); k = float(r.integers(0, 5 if row == 'wall' else 4)) if x0 is None else x0; w = HAN[row][1]
        rect(HN, a, b, z0, z1, han(row, k*s, (k+n)*s), sky=sky)
def hanok(c, t, w, d, z, zb=None, h=None, far=False):
    q = foot(c, t, w, d); boxm(HN, c, t, w/2+.5, d/2+.5, (z-2.5) if zb is None else zb, z+.35, uv=han('stone', 0, w, 0, 1.2), sky=.7); hwall(q, z+.35, z+3.05); kroof(c, t, w, d, z+2.95, h or d*.42, ov=1.15, lift=.5, ridge=.72, nu=4 if far else 6, nv=2 if far else 3, thick=.18, wh=not far); KEEPOUT.append((float(c[0]), float(c[1]), max(w, d)/2+1)); add_light(*(np.asarray(c[:2])+(q[0]-q[3])*.65), z+2.2, .4, 5.)
def lathe(m, c, prof, seg=20, uvf=None, sky=1., lampk=1., layer=''):
    """prof [(radius, z)], optional uvf(k, t) -> uv for ring k"""
    R = np.array(prof, float); a = np.linspace(0, 2*np.pi, seg+1)
    for k in range(len(R)-1):
        for i in range(seg):
            p = [(c[0]+R[j, 0]*math.cos(a[q]), c[1]+R[j, 0]*math.sin(a[q]), R[j, 1]) for j, q in ((k, i), (k, i+1), (k+1, i+1), (k+1, i))]; quad(m, p, None if uvf is None else uvf(k, i), sky=sky, lampk=lampk, layer=layer)
def patch(name, k=0, i=0): a, b, c, d = st(name); return [(a, b), (c, b), (c, d), (a, d)]
def tower(c, gz):
    """N Seoul Tower: plaza building, shaft with fins, observation pod, lattice mast"""
    boxm(CO, c, (1, 0), 17, 15, gz-6, gz+.4); shops(np.array(c)+(17, 13)-(34, 0), np.array(c)+(17, 13), gz+.4, (1, 5), 5) if False else None
    q = foot(c, (1, 0), 26, 22); [rect(NS, q[i], q[(i+1) % 4], gz+.4, gz+6.4, st(f'shop{6+i % 2}')) for i in range(4)]; boxm(WH, c, (1, 0), 14.2, 12.2, gz+6.4, gz+7.2)
    z0 = gz+7; H = 118; prof = [(7.4, z0), (6.2, z0+25), (5.5, z0+60), (5.3, z0+H-14)]; lathe(WH, c, prof, 16)
    for k in range(3):                                     # blue light bars up the shaft
        a = k*2*np.pi/3+.5; d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]])
        for (r0, za), (r1, zb) in zip(prof, prof[1:]): p, q_ = np.array(c)+d*(r0+.5), np.array(c)+d*(r1+.5); quad(NS, [(*(p-n*1.1), za), (*(p+n*1.1), za), (*(q_+n*.9), zb), (*(q_-n*.9), zb)], [(x, st('tower')[1]+(st('tower')[3]-st('tower')[1])*((zz-z0)/H)) for x, zz in ((st('tower')[0], za), (st('tower')[2], za), (st('tower')[2], zb), (st('tower')[0], zb))])
    zp = z0+H-14; lathe(WH, c, [(5.3, zp), (11.5, zp+5), (12.4, zp+6)], 24); band = lambda n: (lambda k, i: patch(n if (i*7+3) % 5 else 'white')); lathe(NS, c, [(12.0, zp+6), (12.0, zp+9)], 24, band('warm')); lathe(WH, c, [(13.2, zp+9), (13.2, zp+10.2), (12.2, zp+10.2)], 24); lathe(NS, c, [(12.2, zp+10.2), (12.2, zp+13)], 24, band('warm')); lathe(WH, c, [(14.0, zp+13), (14.4, zp+14.6), (13.0, zp+14.6)], 24); lathe(NS, c, [(13.0, zp+14.6), (13.0, zp+17.6)], 24, band('warm')); lathe(NS, c, [(14.42, zp+13.5), (14.6, zp+14.3)], 24, lambda k, i: patch('cyan')); lathe(WH, c, [(14.2, zp+17.6), (13.6, zp+19.4), (6.5, zp+21), (6.2, zp+27), (4.2, zp+28)], 24)
    zm = zp+28; seg = [(3.0, 0), (2.6, 16), (1.9, 34), (1.3, 52), (.8, 70), (.35, 92)]
    for k, ((r0, za), (r1, zb)) in enumerate(zip(seg, seg[1:])): m = WH if k % 2 else RD; lathe(m, c, [(r0, zm+za), (r1, zm+zb)], 6); lathe(NS, c, [(r1+.5, zm+zb-1.), (r1+.5, zm+zb)], 6, lambda k, i: patch('red' if zb > 30 else 'white')); boxm(STL, c, (1, 0), r1+1.3, r1+1.3, zm+zb-1.4, zm+zb-1.1)
    for a in np.linspace(0, 2*np.pi, 6, endpoint=False): add_light(c[0]+20*math.cos(a), c[1]+20*math.sin(a), gz+18, 1.2, 24); add_light(c[0]+20*math.cos(a), c[1]+20*math.sin(a), gz+66, 1.2, 24); add_light(c[0]+24*math.cos(a), c[1]+24*math.sin(a), zp+4, 1.1, 18)
def supertall(c, yaw, z0=10., H=555., layer='F_super'):
    t = np.array([math.cos(yaw), math.sin(yaw)]); lev = np.linspace(0, 1, 15); half = lambda v: 35*(1-.10*v-.42*v**2.6)
    for v0, v1 in zip(lev, lev[1:]):
        a, b = foot(c, t, 2*half(v0), 2*half(v0)), foot(c, t, 2*half(v1), 2*half(v1)); za, zb = z0+H*v0, z0+H*v1
        for i in range(4):
            j = (i+1) % 4; o = u(0, 1, 2).round(1); n = (b[j]-b[i])*.0; uv = [(o[0], za*.0083), (o[0]+.5, za*.0083), (o[0]+.5, zb*.0083), (o[0], zb*.0083)]
            if i in (1, 3) and v0 > .0:                   # notched seam faces
                m0, m1 = (a[i]+a[j])/2, (b[i]+b[j])/2; e = .06; [quad(FR, [(*p0, za), (*p1, za), (*q1, zb), (*q0, zb)], uv, layer=layer) for p0, p1, q0, q1 in ((a[i], lerp(a[i], a[j], .5-e), b[i], lerp(b[i], b[j], .5-e)), (lerp(a[i], a[j], .5+e), a[j], lerp(b[i], b[j], .5+e), b[j]))]; quad(NS, [(*lerp(a[i], a[j], .5-e), za), (*lerp(a[i], a[j], .5+e), za), (*lerp(b[i], b[j], .5+e), zb), (*lerp(b[i], b[j], .5-e), zb)], patch('grey' if v1 < .84 else 'cyan'), layer=layer+'n')
            else: quad(FR, [(*a[i], za), (*a[j], za), (*b[j], zb), (*b[i], zb)], uv, layer=layer)
            if v1 > .86: k = half(v1)*.03; quad(NS, [(*a[i], za), (*lerp(a[i], a[j], .05), za), (*lerp(b[i], b[j], .05), zb), (*b[i], zb)], patch('white'), layer=layer+'n')
    q = foot(c, t, 2*half(1), 2*half(1)); quad(DK, [(*p, z0+H*.985) for p in q], layer=layer+'d'); boxm(NS, c, t, 1.2, 1.2, z0+H-6, z0+H+3, uv=st('red'), layer=layer+'n')
def signgantry(i, items):
    """overhead direction signs; items [(atlas name, lateral)] face the driver"""
    t = tri(T[i % N]); b = at(i, 0, 0); z = b[2]
    for sg in (1, -1): p = at(i, sg*(HALF+1.6), 0); boxm(STL, p, t[:2], .24, .24, z-.9, z+10.2)
    [boxm(STL, b, t[:2], .14, HALF+1.7, z+h, z+h+.26, bottom=True) for h in (7.4, 9.9)]
    [boxm(STL, at(i, l, 0), t[:2], .06, .06, z+7.5, z+10., top=False) for l in np.arange(-HALF, HALF+.1, 3.4)]
    for n, l in items:
        a, b_ = at(i, l+4.4, 0)-t*.32, at(i, l-4.4, 0)-t*.32; rect(NS, a[:2], b_[:2], z+6.3, z+10.7, st(n)); rect(DK, b_[:2], a[:2], z+6.3, z+10.7, (0, 0, 0, 0)); add_light(*(at(i, l, 0)-t*1.6)[:2], z+5.6, .5, 6)
def build(TZ, keepout, INFO, extrude):
    z = lambda x, y: float(TZ(x, y)[0])
    # ---------------- palace: gate, wall, halls
    ap = np.r_[GDIR, 0.]; g = GATE; t = np.array([ap[1], -ap[0]]); f = -ap[:2]; n = ap[:2]; gz = base(TZ, foot(g-n*20, t, 80, 50))+1.5; boxm(CO, g-n*20, t, 40, 27, gz-4, gz+.09); INFO['gate'] = g.tolist()
    for a in range(-2, 2): quad(M('Paving'), [(*(g+t*(a*20)-n*46), gz+.10), (*(g+t*(a*20+20)-n*46), gz+.10), (*(g+t*(a*20+20)+n*2), gz+.13), (*(g+t*(a*20)+n*2), gz+.13)], [(a*5, 0), (a*5+5, 0), (a*5+5, 12), (a*5, 12)])
    W, D, Hb = 44., 13., 8.6; xs = [-W/2, -11.4, -6.6, -2.9, 2.9, 6.6, 11.4, W/2]; hs = [None, 5.0, None, 6.2, None, 5.0, None]
    for q0, q1, sgn in ((-D/2, D/2, 1),):                  # battered granite base with three arches
        for face, s in ((-D/2, 1), (D/2, -1)):
            for a, b, h in zip(xs, xs[1:], hs):
                p0, p1 = g+t*a+n*face, g+t*b+n*face; p0, p1 = (p0, p1) if s > 0 else (p1, p0); L = b-a
                if h is None: rect(HN, p0, p1, gz-.5, gz+Hb, han('stone', 0, L, 0, 3.), sky=[.7, .7, 1, 1]) if False else [rect(HN, p0, p1, gz-.5+k*3.04, gz-.5+(k+1)*3.04, han('stone', k*3., k*3+L)) for k in range(3)]
                else:                                      # arch: spandrel strips + dark reveal
                    m = 8; th = np.linspace(0, math.pi, m+1); rad = L/2; cx = (a+b)/2; sp = h-rad
                    for i in range(m):
                        A_, B_ = [(cx-rad*math.cos(k), sp+rad*math.sin(k)) for k in (th[i], th[i+1])]; w3 = lambda x, zz, o=0: (*(g+t*x+n*(face+o*s)), gz+zz); p = [w3(*A_), w3(*B_), w3(B_[0], Hb+.1), w3(A_[0], Hb+.1)]; uv = [(q[0]/16+.5, (4.2+min(2.7, q[1]*.33))/16) for q in (A_, B_, (B_[0], Hb), (A_[0], Hb))]; quad(HN, p if s > 0 else [p[1], p[0], p[3], p[2]], uv if s > 0 else [uv[1], uv[0], uv[3], uv[2]])
                        q = [w3(*A_), w3(*A_, 2.5), w3(*B_, 2.5), w3(*B_)]; quad(HN, q[::-1] if s > 0 else q, [(0, .30), (.1, .30), (.1, .36), (0, .36)], sky=.5)
                    for xx, d_ in ((a, 1), (b, -1)): q = [w3(xx, -.5), w3(xx, -.5, 2.5), w3(xx, sp, 2.5), w3(xx, sp)]; quad(HN, q if (d_ > 0) == (s < 0) else q[::-1], [(0, .27), (.15, .27), (.15, .42), (0, .42)], sky=.5)
                    q0_, q1_ = g+t*a+n*(face+2.5*s), g+t*b+n*(face+2.5*s); q0_, q1_ = (q0_, q1_) if s > 0 else (q1_, q0_); rect(HN, q0_, q1_, gz-.5, gz+h, han('gate', .3, .3+L*.5, .05, .5), sky=.45)
    for s in (-1, 1): a, b = g+t*s*W/2-n*D/2, g+t*s*W/2+n*D/2; a, b = (a, b) if s > 0 else (b, a); [rect(HN, a, b, gz-.5+k*3.04, gz-.5+(k+1)*3.04, han('stone', 0, D)) for k in range(3)]
    zt = gz+Hb; quad(CO, [(*(g+t*a*W/2+n*b*D/2), zt) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))])
    for a, b, tt in ((g-t*W/2-n*D/2, g+t*W/2-n*D/2, t), (g+t*W/2+n*D/2, g-t*W/2+n*D/2, -t)): boxm(HN, (a+b)/2, tt, W/2, .3, zt, zt+1.1, uv=han('stone', 0, 16, 0, 1.2))
    hwall(foot(g, t, 28, 8.5), zt, zt+4., 'gate', x0=0); hwall(foot(g, t, 29, 9.2), zt+3.6, zt+5.6, 'dan', x0=0); kroof(g, t, 29, 9.2, zt+5.5, 2.6, ov=3.0, lift=1.5, ridge=.9, nu=14, nv=3, under='dan', thick=.35)
    hwall(foot(g, t, 24, 6.2), zt+7.0, zt+9.6, 'gate', x0=0); hwall(foot(g, t, 24.6, 6.8), zt+9.3, zt+11.1, 'dan', x0=0); kroof(g, t, 24.6, 6.8, zt+11., 5.0, ov=3.0, lift=1.6, ridge=.62, nu=14, nv=4, under='dan', thick=.35)
    rect(NS, g-t*3-n*4.95, g+t*3-n*4.95, zt+9.0, zt+10.8, st('dark')); keepout.append((*g, 28))
    for a in np.arange(-20, 21, 8.): add_light(*(g+t*a-n*(D/2+5)), gz+2.0, 1.1, 8.); add_light(*(g+t*a-n*9.5), zt+3.5, .8, 7.)
    def pwall(pts, h=4.4, zf=None, coping=True):           # granite wall with a tiled coping
        s = 0
        for a, b in zip(pts, pts[1:]):
            a, b = np.array(a, float), np.array(b, float); L = math.dist(a, b); tt = (b-a)/L; o = np.array([tt[1], -tt[0]]); za = [zf(a), zf(b)] if zf else [z(*a), z(*b)]
            for sd_, (p, q, zp, zq) in ((1, (a, b, *za)), (-1, (b, a, *za[::-1]))):
                e = o*sd_*.45; k = h/3.; quad(HN, [(*(p+e), zp-1), (*(q+e), zq-1), (*(q+e), zq+h), (*(p+e), zp+h)], [(s/16, 4.02/16), ((s+L)/16, 4.02/16), ((s+L)/16, 6.98/16), (s/16, 6.98/16)], sky=[.6, .6, 1, 1])
                if coping: e2 = o*sd_*1.0; quad(HN, [(*(p+e2), zp+h-.15), (*(q+e2), zq+h-.15), (*q, zq+h+.75), (*p, zp+h+.75)], [(s/16, .01), ((s+L)/16, .01), ((s+L)/16, .075), (s/16, .075)]); quad(HN, [(*(p+e), zp+h-.2), (*(q+e), zq+h-.2), (*(q+e2), zq+h-.15), (*(p+e2), zp+h-.15)], [(s/16, .02)]*4, sky=.5)
            s += L
    for sd_ in (1, -1):                                    # wings of the gate wall, with a corner turret where they end
        w_ = next(a for a in np.arange(46, 24, -1.) if tree.query(g+t*sd_*a)[0] > WALK+3); a, b = g+t*sd_*W/2, g+t*sd_*w_; pwall([a, b] if sd_ > 0 else [b, a], 5., lambda p: gz)
        c = g+t*sd_*(w_+1); boxm(HN, c, t, 3.2, 3.2, gz-1, gz+5.6, uv=han('stone', 0, 6.4)); hwall(foot(c, t, 5, 5), gz+5.6, gz+8., 'gate', x0=0); kroof(c, t, 5, 5, gz+7.9, 2.6, ov=1.6, lift=.9, ridge=.3, nu=6, nv=3, under='dan', thick=.25); keepout.append((*c, 4)); add_light(*(c-n*7), gz+2, .9, 7)
    # palace wall round the outside of the long right-left hairpin, halls behind it
    lat = WALK+5; iw = list(range(IX['kwa']+62, IX['gat2']+52, 5)); west = [side_(i, -1, lat) for i in iw if tree.query(side_(i, -1, lat))[0] > lat-1]; pwall(west, zf=lambda p: P[sec(*p), 2]-.02)
    for i in iw[::3]: add_light(*side_(i, -1, lat-3.), P[i, 2]+1.2, .55, 5.5)
    ht = np.array([-.97, -.25]); hn = np.array([.25, -.97])
    for (e, q), w, d, h2, two in (((-8, 4), 34, 21, 4.6, True), ((-24, 48), 28, 13, 3.8, False), ((22, -40), 26, 12, 3.6, False), ((-8, -52), 30, 14, 4., False), ((34, 22), 22, 10, 3.2, False), ((36, 58), 24, 11, 3.4, False)):      # e towards the road, q along it
        c = HALLP+ht*e+hn*q; x, y = c; zz = z(x, y); w, d, dr = (w, d, hn); boxm(HN, c, dr, w/2+4, d/2+4, zz-3, zz+2.2, uv=han('stone', 0, 16)); hwall(foot(c, dr, w, d), zz+2.2, zz+6.4, 'gate'); hwall(foot(c, dr, w+.6, d+.6), zz+6.2, zz+8, 'dan'); kroof(c, dr, w+.6, d+.6, zz+7.9, 3.4 if two else h2*1.5, ov=3., lift=1.5, ridge=.86 if two else .6, nu=12, under='dan', thick=.3); keepout.append((*c, w/2+6)); add_light(*(c+ht*(d/2+6)), zz+4, 1., 10)
        if two: hwall(foot(c, dr, w-7, d-7), zz+10.4, zz+14, 'gate'); hwall(foot(c, dr, w-6.4, d-6.4), zz+13.8, zz+15.8, 'dan'); kroof(c, dr, w-6.4, d-6.4, zz+15.7, 6.2, ov=3., lift=1.6, ridge=.58, nu=12, under='dan', thick=.3)
    # ---------------- hanok village: left of the palace road and on the Bukchon slope
    cnt = 0; f0 = len(FOOT)
    def tryhanok(c, tt, w, d, sg, i, l):
        q = foot(c, tt, w+1, d+1)
        if not fits(q, min(l, 60)-5.6, .8): return False
        zz = max(z(*p) for p in [*q, c]) if l > WALK+9 or not URB[sg][i] else P[i, 2]+.05
        hanok(c, tt, w, d, zz+.1, zb=min(z(*p) for p in q)-1., far=l > WALK+9); FOOT.append((np.array(q), 1)); return True
    for i0, i1, sg in ((IX['kwa']+62, IX['nam1']-24, 1), (IX['buk1']-22, IX['nam1']-10, -1)):
        for k, l in enumerate((WALK+4.6, WALK+16.5, WALK+29, WALK+42)):
            s = i0*DS+u(0, 6)
            while s < i1*DS:
                w = float(r.choice([9.6, 12.8, 12.8, 16.])); i = int((s+w/2)/DS); ln = r.random() < .24 and k > 0; c = side_(i, sg, l+u(-.8, .8)); ok = tryhanok(c, T[i, :2]*sg if not ln else LN[i, :2], w if not ln else 9.6, 5.4+u(-.3, .4), sg, i, l); cnt += ok; s += w+u(2.6, 4.2) if ok else 4
        pl = [side_(i, sg, WALK+.75) for i in range(i0, i1, 5)]; ok = [tree.query(p)[0] > WALK+.3 for p in pl]; [pwall([pl[j], pl[j+1]], 1.7, lambda p: P[sec(*p), 2]+bank[sec(*p)]*sg*EDGE) for j in range(len(pl)-1) if ok[j] and ok[j+1] and j % 6 != 5]
    for k in range(400):                                   # lanes of Bukchon further off the road
        c = np.array([u(-150, 290), u(560, 760)]); d_ = tree.query(c)[0]
        if 34 < d_ < 130 and c[1] > 640-.0*c[0] or 34 < d_ < 60 and c[0] > -90: cnt += tryhanok(c, (1, u(-.12, .12)), 12.8, 5.4, 1, sec(*c), 60 if d_ > 66 else d_)
        if cnt > 185: break
    print('hanok', cnt)
    # ---------------- N Seoul Tower, supertall
    tower(TOWER, z(*TOWER)); INFO['tower'] = TOWER; keepout.append((*TOWER, 27)); supertall((1230, -270), .12)
    # ---------------- rainbow fountain bridge
    b0, b1 = br; R = np.array([i for i in range(b0, b1+1, 2) if river(*[np.array([v]) for v in P[i, :2]])[0] < -4]); tt = np.linspace(0, 1, 12)
    for sg in (1, -1):
        V = []; U = []
        for i in R: a = 25.; h = P[i, 2]+.2; V += [at(i, sg*(EDGE+.25+17*q), 0)*[1, 1, 0]+[0, 0, P[i, 2]+.2+a*q-(a+h)*q*q] for q in tt]; U += [(i*DS/118, q**.9*.98+.01) for q in tt]
        k = (np.arange(1, len(R))[:, None]*12+np.arange(11)).ravel(); mesh('Jet', V, np.stack([k-12, k-11, k+1, k], 1), M('NeonJet'), np.ones(len(V)), np.ones(len(V)), np.array(U), True, lampk=0)
        for i in range(b0, b1, 4): p, q = at(i, sg*(EDGE+.12), 0), at(i+4, sg*(EDGE+.12), 0); p, q = (p, q) if sg < 0 else (q, p); x = (i*DS/118) % 1; a = st('rain', x*.5, x*.5+.03); quad(NS, [p-[0, 0, .75], q-[0, 0, .75], q-[0, 0, .3], p-[0, 0, .3]], [(a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])])
    # ---------------- white tied-arch bridge
    c0, c1 = br2; cuts = np.linspace(c0+4, c1-4, 4); m = 12
    for i0, i1 in zip(cuts, cuts[1:]):                     # three spans in a row, each arch bent along the curve of the road
        ii = np.linspace(i0+.6, i1-.6, m+1); s_ = (ii-ii[0])/(ii[-1]-ii[0]); q_ = 1-(2*s_-1)**2; zr = .6+21*q_; lt = EDGE+1.2-1.6*q_; rib = {}
        fp = lambda v, A: np.array([np.interp(v, np.arange(N), A[:, c]) for c in range(3)])
        for sg in (1, -1):
            sd_ = np.array([fp(v, LN)*[1, 1, 0] for v in ii]); C = np.array([fp(v, P)+n_*sg*l+[0, 0, h-1.2] for v, n_, l, h in zip(ii, sd_, lt, zr)]); rib[sg] = C; dr = np.gradient(C, axis=0); dr /= np.linalg.norm(dr, axis=1, keepdims=True); up_ = np.cross(dr, sd_); up_ *= np.sign(up_[:, 2:]); a, b = .75, .95; ring = np.stack([C+sd_*x*a+up_*y*b for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))], 1)
            for k in range(m):
                for j in range(4): q = [ring[k, j], ring[k, (j+1) % 4], ring[k+1, (j+1) % 4], ring[k+1, j]]; nr = np.cross(q[1]-q[0], q[2]-q[0]); q = q if nr@(np.mean(q, 0)-(C[k]+C[k+1])/2) > 0 else q[::-1]; quad(WH, q)
                q = [C[k]-up_[k]*1.+sd_[k]*.3, C[k]-up_[k]*1.-sd_[k]*.3, C[k+1]-up_[k+1]*1.-sd_[k+1]*.3, C[k+1]-up_[k+1]*1.+sd_[k+1]*.3]; quad(NS, q if np.cross(q[1]-q[0], q[2]-q[0])[2] < 0 else q[::-1], patch('white'))
            for k in range(2, m-1): i = int(round(ii[k])); p = at(i, sg*(EDGE+.35), 0); q = C[k]; e, e1 = sd_[k]*.06, T[i]*[.06, .06, 0]; [quad(STL, [p+a_, p+b_, q+b_, q+a_]) for a_, b_ in ((e, e1), (e1, -e), (-e, -e1), (-e1, e))]      # hangers
            for k in range(0, m+1, 2): add_light(*(at(int(ii[k]), sg*(EDGE+2.5), 0)[:2]), C[k, 2]-2, .85, 8.5)
            for k in (0, m): boxm(CO, C[k], T[int(ii[k])], 1.6, 1.3, C[k, 2]-5.5, C[k, 2]+.5)
        for k in range(4, m-3, 2): a, b = rib[1][k], rib[-1][k]; dr = (b-a)[:2]/np.linalg.norm((b-a)[:2]); boxm(WH, (a+b)/2, dr, np.linalg.norm(a-b)/2-.6, .40, a[2]-.35, a[2]+.35, bottom=True)
    # ---------------- signs over the road, chevrons, start gantry
    for i, it in ((86, [('road0', 6.)]), (br[0]-22, [('road1', 6.)]), (br[1]+24, [('road2', 6.)]), (IX['nam2']+58, [('road3', -6.)]), (IX['riv1']-30, [('road4', 6.)])): signgantry(i, it)
    for sg in (1, -1):
        for a, b in runs((sg*K > 1/190) & ~TUN):
            for i in range(a+4, b, 7 if 1/np.abs(K[a:b]).max() < 110 else 12): p = at(i, -sg*(HALF+1.75), 0); d = -T[i, :2]*.8+LN[i, :2]*sg*.5; d /= np.linalg.norm(d); tx = np.array([-d[1], d[0]]); zz = p[2]; rect(NS, p[:2]-tx*1.05, p[:2]+tx*1.05, zz+1.2, zz+3.3, st('chev_l' if sg > 0 else 'chev_r')); rect(DK, p[:2]+tx*1.05, p[:2]-tx*1.05, zz+1.2, zz+3.3, (0, 0, 0, 0)); [boxm(STL, p[:2]+tx*o-d*.06, tx, .04, .04, zz-.6, zz+3.2, top=False) for o in (-.7, .7)]
    i = 2; t = tri(T[i]); b = at(i, 0, 0); zz = b[2]
    for sg in (1, -1): p = at(i, sg*(HALF+2.1), 0); boxm(DK, p, t[:2], .7, .7, zz-.5, zz+10.6); boxm(NS, p-t*.75, t[:2], .02, .32, zz+.6, zz+10.2, uv=st('cyan'))
    w_ = HALF+1.3; boxm(DK, b, t[:2], .6, HALF+2.1, zz+7., zz+10.4, bottom=True)
    for sd_ in (1, -1):
        a_, b_ = at(i, sd_*w_, 0)-t*.66*sd_, at(i, -sd_*w_, 0)-t*.66*sd_; [rect(NS, lerp(a_, b_, k/5)[:2], lerp(a_, b_, (k+1)/5)[:2], zz+7.65, zz+10.2, st('gantry', k/5, (k+1)/5)) for k in range(5)]; rect(NS, a_[:2], b_[:2], zz+7.05, zz+7.55, st('check', y0=.0, y1=.5))
    for l in (-12, -4, 4, 12): add_light(*at(i-2, l, 0)[:2], zz+6, .9, 7)
    keepout += KEEPOUT[INFO['buildings']:]
def side_(i, sg, lat): return (P[int(i) % N]+LN[int(i) % N]*sg*lat)[:2]
