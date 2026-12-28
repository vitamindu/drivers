"""Landmarks: Tokyo Tower, sky tower, twin-tower city hall, scramble corner buildings, rail viaduct with train, neon start arch, temple quarter, Ferris wheel, cranes, sign gantries."""
from geo import *
V2 = lambda a: np.asarray(a, float)[:2]
ring_ = lambda n, r, z=0., a0=0.: np.c_[r*np.cos(a0+np.arange(n)*2*math.pi/n), r*np.sin(a0+np.arange(n)*2*math.pi/n), np.full(n, z)]
def shell(G, col, c, prof, n=16, tag=None, lit=None, m='NeonPaint', a0=0.):
    """surface of revolution (or n-gon) from [(r, z)]; col = name or list per band"""
    for k, ((r0, z0), (r1, z1)) in enumerate(zip(prof[:-1], prof[1:])):
        A, B = ring_(n, r0, z0, a0)+c, ring_(n, r1, z1, a0)+c; q = np.stack([A, np.roll(A, -1, 0), np.roll(B, -1, 0), B], 1); nr = None
        if n > 9: sl = math.atan2(r0-r1, z1-z0+1e-9); d = lambda P_: np.c_[(P_-c)[:, :2]/np.maximum(np.linalg.norm((P_-c)[:, :2], axis=1, keepdims=True), 1e-6)*math.cos(sl), np.full(n, math.sin(sl))]; A_ = d(ring_(n, 1, 0, a0)+c); nr = np.stack([A_, np.roll(A_, -1, 0), np.roll(A_, -1, 0), A_], 1)
        G.quads(m, q, None, col if isinstance(col, str) else col[k % len(col)], tag, nr, None, lit)
def tokyo_tower(G, C):
    c = np.array([*TTOWER, level(*TTOWER)-.2]); hz = np.array([0, 12, 26, 42, 60, 80, 102, 124, 145, 165, 188, 212, 236, 254.]); w = np.interp(hz, [0, 12, 26, 42, 60, 80, 102, 124, 145, 165, 200, 236, 254], [41, 34.5, 28.5, 23.4, 19, 15.4, 12.4, 10.2, 8.6, 7.1, 5.2, 3.7, 3.1]); lv = [0]
    while hz[-1]-lv[-1] > 3: lv.append(lv[-1]+max(3.4, .62*np.interp(lv[-1], hz, w)))      # panel heights follow the width
    lv = np.array(lv); lv *= hz[-1]/lv[-1]; W = np.interp(lv, hz, w); q = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)]); X = c+np.concatenate([q[None]*W[:, None, None], np.broadcast_to(lv[:, None, None], (len(lv), 4, 1))], 2)
    band = np.searchsorted([24, 52, 84, 118, 152, 178, 206, 232], lv+1); cn = np.array(['tto', 'ttw'])
    for k in range(len(lv)-1):
        col = 'tto' if band[k] % 2 == 0 else 'ttw'; A, B = X[k], X[k+1]; r = np.interp(lv[k], [0, 60, 150, 254], [1.5, 1.0, .62, .34]); G.beam(col, A, B, r); A1, B1 = np.roll(A, -1, 0), np.roll(B, -1, 0); b_ = r*.42
        if k: G.beam(col, A, A1, b_*1.25)
        if k == 0:                                         # arches between the feet
            for a, b, t0, t1 in zip(A, A1, B, B1): u = np.linspace(0, 1, 13)[:, None]; arc = a*(1-u)+b*u; arc[:, 2] = c[2]+lv[1]*.86*np.sqrt(np.clip(1-(2*u[:, 0]-1)**2, 0, 1)); G.poly(col, arc, .6); m = (t0+t1)/2; G.beam(col, [t0, t1, t0*.75+t1*.25, t0*.25+t1*.75], [arc[2], arc[10], arc[4], arc[8]], .45)
        elif lv[k] < 100:                                  # K-bracing with a mid joint: dense enough to glow, still 12 beams a panel
            M, M1 = (A+A1)/2, (B+B1)/2; G.beam(col, A, M1, b_, sides=3); G.beam(col, A1, M1, b_, sides=3); H0, H1 = (A+B)/2, (A1+B1)/2; G.beam(col, H0, H1, b_*.8, sides=3); G.beam(col, M, (A+M1)/2, b_*.7, sides=3); G.beam(col, M, (A1+M1)/2, b_*.7, sides=3)
        else: G.beam(col, A, B1, b_, sides=3); G.beam(col, A1, B, b_, sides=3)
    G.beam('ttd', [c+[0, 0, 14]], [c+[0, 0, 145]], 3.6, 2.6); G.beam('ttd', [c+[0, 0, 145]], [c+[0, 0, 250]], 2.2, 1.2)
    box = lambda col, z0, z1, h, **k: G.box(col, [[c[0], c[1], c[2]+(z0+z1)/2]], [[h, h, (z1-z0)/2]], 0, **k)
    box('ttw', 143, 145.2, 12.5); box('ttg', 145.2, 149.2, 13.2, faces='xXyY'); box('white', 149.2, 150.2, 13.4, faces='xXyYZz', lit=.9); box('ttg', 150.2, 153.4, 12.6, faces='xXyY'); box('white', 153.4, 156, 10.5, taper=.8, lit=.9); [G.box('white', [[c[0]+sx*13.25, c[1]+sy*13.25, c[2]+149.3]], [[.25, .25, 4.2]], 0, faces='xXyY', lit=.8) for sx in (-1, 0, 1) for sy in (-1, 0, 1) if sx or sy]
    shell(G, ['ttw', 'ttg', 'white', 'ttd'], c, [(3.4, 247), (5.6, 250), (5.6, 253), (4.6, 254.6), (2.0, 257)], 12, lit=.9)
    zz = [254, 268, 282, 296, 308, 320, 333]; rr = [1.9, 1.7, 1.35, 1.1, .8, .5, .25]
    for a, b, r0, r1, k in zip(zz[:-1], zz[1:], rr[:-1], rr[1:], range(6)): G.beam('ttw' if k % 2 else 'tto', [c+[0, 0, a]], [c+[0, 0, b]], r0, r1, sides=6)
    G.box('lred', [c+[0, 0, 334]], [[.8, .8, .8]], 0); f = [c[:2]+np.array(v)*17. for v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(f, f[1:]+f[:1]): C.fac(a, b, c[2]+4.5, 4, 2, 1); C.shop(a, b, c[2])
    G.quads('NeonPaint', [[[*p, c[2]+4.5+13.33] for p in f]], None, 'roof'); G.blocker(c, (17, 17), 0, c[2]+18); G.lamp([[c[0]+a*48, c[1]+b*48, c[2]+9] for a in (-1, 0, 1) for b in (-1, 0, 1)], .85, 15); G.box('conc', X[0]*[1, 1, 0]+[0, 0, c[2]+1], [[4, 4, 2]], 0, faces='xXyYZ', lit=.8)
    g = c[2]+.12; G.quads('Pave', [[[c[0]-50, c[1]-50, g], [c[0]+50, c[1]-50, g], [c[0]+50, c[1]+50, g], [c[0]-50, c[1]+50, g]]], [[[.5, 0], [.98, 0], [.98, 24], [.5, 24]]])
def sky_tower(G):
    c = np.array([*SKYTREE, 0.]); t = 'Fsky'; n = 12; z = np.r_[np.linspace(0, 340, 18), 375, 420, 450]; r = np.interp(z, [0, 60, 200, 340, 460], [36, 26, 18, 13, 10]); shell(G, 'skyd', c, list(zip(r*.8, z)), n, t)
    for k in range(len(z)-1): A, B = ring_(n, r[k], z[k], k*.26)+c, ring_(n, r[k+1], z[k+1], (k+1)*.26)+c; col = 'sky1' if z[k] < 170 else 'sky2'; w = .9; G.beam(col, A, B, w, sides=3, tag=t); G.beam(col, A, np.roll(B, 1, 0), w*.75, sides=3, tag=t)
    shell(G, ['sky2', 'sky3', 'sky3', 'skyd'], c, [(13, 336), (22, 345), (24, 353), (21, 360), (12, 366)], 20, t); shell(G, ['sky2', 'sky3', 'sky2'], c, [(10, 440), (17, 446), (16.5, 454), (7, 462)], 20, t); shell(G, ['sky1', 'sky3', 'sky1'], c, [(5, 460), (4, 540), (2.6, 590), (1, 634)], 8, t); G.box('lred', [c+[0, 0, 636]], [[3, 3, 3]], 0, tag=t)
def city_hall(G, C):
    """twin-tower metropolitan government silhouette, up-lit granite"""
    c = np.array(TWIN); a = .22; d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); z0 = level(*c)-.3; zt = C.tower(c, 104, 36, a, 32, 5, z0, seg=1)
    for sg in (-1, 1):
        q = c+d*sg*33; z1 = C.tower(q, 34, 34, a, 14, 5, zt-.1, seg=0); u = C.tower(q, 24, 24, a+math.pi/4, 8, 4, z1-.1, seg=1); G.box('lgrey', [[*q, u+4]], [[13.5, 13.5, 4]], a, lit=.9, taper=.85); G.box('lgrey', [[*q, u+11]], [[7, 7, 3.5]], a+math.pi/4, lit=.9); G.box('lred', [[*(q+d*6*f), u+15.4] for f in (-1, 1)], [[.7, .7, .9]], a)
        for e in (-1, 1): G.box('lwarm', [[*(q+d*e*17.2+n*f*17.2), (zt+z1)/2] for f in (-1, 1)], [[.5, .5, (z1-zt)/2]], a, faces='xXyY')
    [G.box('lwarm', [[*(c+d*e*52.2+n*f*18.2), z0+64] for f in (-1, 1)], [[.6, .6, 64]], a, faces='xXyY') for e in (-1, -.32, .32, 1)]
def scramble(G, C):
    """scramble corner: the race turns north, the shopping street goes on west (view to the tower) and south as pedestrian streets; screens on every corner"""
    X = I_CROSS; za = P[X, 2]-.085; hw = 13.5; yc = P[60, 1]; xc = 95.; F = 17.8+W0
    ex = lambda y: next(x for x in np.arange(60., 140, .5) if tree.query([x, y])[0] < EDGE-.2)
    ys = np.linspace(yc-14, yc+14, 8); G.quads('Pave', [[[-80, a, za], [ex(a), a, za], [ex(b), b, za], [-80, b, za]] for a, b in zip(ys[:-1], ys[1:])], [[[(a-ys[0])/29*.48+.5, 0], [(a-ys[0])/29*.48+.5, 40], [(b-ys[0])/29*.48+.5, 40], [(b-ys[0])/29*.48+.5, 0]] for a, b in zip(ys[:-1], ys[1:])]); G.quads('Pave', [[[xc-14, 290, za], [xc+14, 290, za], [xc+14, yc-14, za], [xc-14, yc-14, za]]], [[[.5, 0], [.98, 0], [.98, 32], [.5, 32]]])
    d = np.array([-1., 1.])/2**.5; n = np.array([1., 1.])/2**.5; c = np.array([xc-23., yc-22.]); zt, *_ = C.bld(c-d*13, c+d*13, 18, za, 10, 2, True); f = c+n*.35      # corner tower at 45 degrees, straight ahead of everybody who brakes for the corner
    G.sign('s0', f, d, 11.4, za+9.5, za+23.75, .5, 'black'); G.sign('h5', f, d, 9., za+4.9, za+9.2, .4); G.sign('s3', f, d, 9.6, za+25.2, za+37.2, .5, 'black'); [G.sign(k, c+d*e*12.4+n*2., n*(-e), 1.7, za+7, za+20.6, .5, both=True) for k, e in (('v0', 1), ('v13', -1))]; G.lamp([[*(c+n*6), za+17]], 1.2, 15)
    x0, x1, y0, y1 = 48., 71., yc+15.5, yc+40.; q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]      # north-west corner: department store
    for a_, b_ in zip(q, q[1:]+q[:1]): zt = C.fac(a_, b_, za+4.5, 9, 2, 0); C.shop(a_, b_, za)
    C.mark(((x0+x1)/2, (y0+y1)/2), 11.5, 12); G.quads('NeonPaint', [[[*v, zt] for v in q]], None, 'roof'); G.blocker(((x0+x1)/2, (y0+y1)/2), (11.5, 12), 0, zt); G.sign('s2', (x1+.35, (y0+y1)/2), (0, 1), 10.4, za+10, za+23, .5, 'black'); G.sign('h3', (x1+.35, (y0+y1)/2), (0, 1), 8, za+5.2, za+9.2, .4); G.sign('s1', ((x0+x1)/2, y0-.35), (1, 0), 9.6, za+10, za+22, .5, 'black'); G.sign('v4', (x1+1.9, y0-.2), (1, 0), 1.7, za+7, za+20.6, .5, both=True); G.lamp([[x1+5, y0+8, za+16]], 1.2, 15)
    zt, *_ = C.bld((133, yc-F-.2), (110.5, yc-F-.2), 15, za, 9, 2, True); G.sign('s2', (121.7, yc-F+.2), (-1, 0), 9.2, za+13, za+24.5, .5, 'black'); G.sign('h7', (121.7, yc-F+.2), (-1, 0), 8, za+6.5, za+10.5, .4); G.lamp([[121, yc-F+5, za+16]], 1.1, 14)
    k = 28; c = np.array([150., 492., za]); a = np.arange(k+1)*2*math.pi/k; R = 13.; p = c[:2]+R*np.c_[np.cos(a), np.sin(a)]; u = np.linspace(0, 1, k+1)     # inside of the corner: the cylinder with its curved screen
    for r_ in range(3): v0 = 1-(960-1)/2048; z0, z1 = za+4.5+r_*13.333, za+4.5+(r_+1)*13.333; o = np.ones(k); G.quads('WindowCity', np.stack([np.c_[p[:-1], o*z0], np.c_[p[1:], o*z0], np.c_[p[1:], o*z1], np.c_[p[:-1], o*z1]], 1), np.stack([np.c_[u[:-1]*.88, o*v0], np.c_[u[1:]*.88, o*v0], np.c_[u[1:]*.88, o*(v0+318/2048)], np.c_[u[:-1]*.88, o*(v0+318/2048)]], 1), nrm=(lambda n: np.stack([n[:-1], n[1:], n[1:], n[:-1]], 1))(np.c_[np.cos(a), np.sin(a), 0*a]))
    shell(G, ['grey', 'pink', 'grey'], c, [(R+1.4, 3.2), (R+1.4, 3.35), (R+1.4, 4.7), (R+.1, 4.7)], 28); shell(G, ['white', 'pink', 'white', 'roof'], c, [(R+.3, 44.4), (R+.5, 45.6), (R+.5, 46.4), (R+.3, 50), (0, 50)], 28, lit=.6)
    U_ = UVS['s1']
    for m0 in (-.95, -2.95): ph = np.linspace(m0-.95, m0+.95, 11); V = c[:2]+(R+.7)*np.c_[np.cos(ph), np.sin(ph)]; uu = np.linspace(U_[0], U_[2], 11); G.wall('NeonSign', V[:-1], V[1:], za+19, za+34.5, (uu[:-1], U_[1], uu[1:], U_[3]))
    [C.shop(p[i], p[i+4], za) for i in range(0, 28, 4)]; G.blocker(c, (R, R), 0, za+48); G.lamp([[c[0]-14, c[1]-14, za+20], [c[0]+4, c[1]-20, za+18]], 1.1, 14)
    C.line((47, yc-14.5), (-80, yc-14.5), [0, 1, 2, 1], (4, 8), rich=1., z0=za) if False else None
    C.line((-80, yc+14.5), (46, yc+14.5), [0, 1, 1, 2], (4, 7), rich=1., z0=za); C.line((44, yc-14.5), (-80, yc-14.5), [0, 1, 2, 1], (4, 7), rich=1., z0=za); C.line((xc-14.5, 300), (xc-14.5, 392), [0, 1, 2], (5, 9), rich=1., z0=za); C.line((xc+14.5, 400), (xc+14.5, 300), [0, 1, 1], (5, 9), rich=1., z0=za); C.bld((xc+17, 288), (xc-17, 288), 14, za, 11, 1, True) if False else C.bld((xc-17, 288) if False else (xc+17, 288), (xc-17, 288), 14, za, 11, 1, True)
    G.lamp([[x, yc, za+7] for x in (40, 10, -20, -50)]+[[xc, y, za+7] for y in (400, 370, 340, 310)], .8, 7.5)
    def stripes(s0, lat, ln_=4.4, wd=.55, z=.012):          # zebra paint: across both arms and diagonally through the bend
        s0 = np.broadcast_to(np.asarray(s0, float), np.shape(lat)); f = lambda s_, l: np.stack([at(int(math.floor(a)), b)*(1-(a-math.floor(a)))+at(int(math.floor(a))+1, b)*(a-math.floor(a)) for a, b in zip(s_, l)])+[0, 0, z]; h = ln_/2/DS; G.quads('NeonPaint', np.stack([f(s0-h, lat+wd/2), f(s0-h, lat-wd/2), f(s0+h, lat-wd/2), f(s0+h, lat+wd/2)], 1), None, 'paint')
    lt = np.arange(-HALF+.5, HALF-.3, 1.12); stripes(114, lt); stripes(174, lt); m = np.linspace(-HALF+2.2, HALF-2.2, 24); [stripes(np.linspace(122, 166, 24)[::g], m, 3.2) for g in (1, -1)]
def warehouse(G, C, p, yw, TZ):
    p = np.asarray(p); d = np.array([math.cos(yw), math.sin(yw)]); n = np.array([-d[1], d[0]]); c = p[:2]+n*7; z = level(*c)-.1
    if shore(*c) < 12 or shore(*(c+d*24)) < 8: return
    w = 20.
    if not C.clear(c, w, 7, yw) or not C.off(c, w, 7, yw, 22+W0): return
    C.mark(c, w, 7, yw); q = [c-d*w-n*7, c+d*w-n*7, c+d*w+n*7, c-d*w+n*7]
    for i, (a, b) in enumerate(zip(q, q[1:]+q[:1])):
        if i == 2: continue
        bw = lambda z0, u0: G.wall('WindowShop', a, b, z0, z0+4.95, (u0+.0005, .0015, u0+(36. if i == 0 else 14.)/48-.001, 224/1024-.0015)); C.shop(a, b, z) if i == 0 else bw(z-.4, .125); bw(z+4.5, 0)
        if i == 0: G.box('stone', [[*(c-n*7.1), z+4.55], [*(c-n*7.1), z+9.4]], [[w, .16, .10], [w, .22, .14]], yw, faces='yzZ')
    h = z+9.5; r0, r1 = c-d*w, c+d*w; G.quads('NeonPaint', [[[*(q[0]-n*.6), h], [*(q[1]-n*.6), h], [*r1, h+3.6], [*r0, h+3.6]], [[*q[2], h], [*q[3], h], [*r0, h+3.6], [*r1, h+3.6]]], None, 'kawara'); [G.quads('NeonPaint', [[[*a, h], [*b, h], [*r_, h+3.6], [*a, h]]], None, 'c1') for a, b, r_ in ((q[1], q[2], r1), (q[3], q[0], r0))]; G.blocker(c, (w, 7), yw, h+2)
def rail(G, C):
    """elevated loop line across the neon street, with a lit train; side texture 20 m x 3.3 m at (1024,584) of the shop atlas"""
    i = I_RAIL; c = P[i]; z = c[2]+9.3; x = c[0]; y0, y1 = c[1]-190, c[1]+190; G.box('jr', [[x, c[1], z-.7]], [[4.9, 190, .75]], 0, faces='xXyYz'); [G.box('jr', [[x+s*4.95, c[1], z+.55]], [[.12, 190, .75]], 0, faces='xXZ') for s in (-1, 1)]; G.box('stone', [[x, c[1], z+.1]], [[4.8, 190, .06]], 0, faces='Z')
    for y in (*np.arange(-180, -30, 18), -15.4-W0, 15.4+W0, *np.arange(44, 181, 18)): G.box('conc', [[x+s*3.4, c[1]+y, c[2]+3.6] for s in (-1, 1)], [[.7, .9, 4.6]], 0, faces='xXyY'); G.box('conc', [[x, c[1]+y, z-2.1]], [[4.6, 1.0, .75]], 0, faces='xXyYz')
    for s in (-1, 1): G.box('jr', [[x+s*4.2, c[1], z-2.2]], [[.35, 15.2+W0, 1.0]], 0, faces='xXz'); G.box('yell', [[x+s*4.58, c[1], z-1.5]], [[.03, 13.2+W0, .10]], 0, faces='xX'); G.sign('h6' if s > 0 else 'h3', (x+s*5.12, c[1]), (0, s), 5.2, z-1.35, z+1.25, .1)
    yy = np.arange(-7, 7)*20.4+4; e = .001; u0, u1, v0, v1 = .5+e, 1-e, 1-(584+212)/1024, 1-586/1024
    for y in yy:
        for s in (-1, 1): a, b = (x+s*1.5, c[1]+y-s*10), (x+s*1.5, c[1]+y+s*10); G.wall('WindowShop', a, b, z+.45, z+3.95, (u0, v0, u1, v1))
        G.box('lgrey', [[x, c[1]+y, z+2.2]], [[1.48, 10, 1.75]], 0, faces='yYZ'); G.box('grey', [[x, c[1]+y, z+4.15]], [[1.0, 3, .2]], 0, faces='xXyYZ')
    for y in np.arange(-180, 181, 30): G.box('dark', [[x+s*4.6, c[1]+y, z+3.6] for s in (-1, 1)], [[.12, .12, 3]], 0, faces='xXyY'); G.box('dark', [[x, c[1]+y, z+6.6]], [[4.6, .1, .12]], 0)
    G.blocker(c, (4.9, 190), 0, z); G.lamp([[x, c[1]+y, c[2]+5.6] for y in (-8, 0, 8)], .7, 5.5)
def frame_at(i): return np.r_[T[i, :2], 0], LN[i], yawT_(i)
yawT_ = lambda i: math.atan2(T[i, 1], T[i, 0])
def start_arch(G):
    """neon shopping-street gate over the start line"""
    i = 1; t, L_, yw = frame_at(i); p = P[i]; z = p[2]
    for sg in (-1, 1):
        q = p+L_*sg*(14.0+W0); G.box('red', [[q[0], q[1], z+4.4]], [[.55, .55, 4.6]], yw, lit=.8); G.box('yell', [[q[0]+f*t[0]*.58, q[1]+f*t[1]*.58, z+4.4] for f in (-1, 1)], [[.04, .18, 4.0]], yw); G.sign(f'v{1 if sg > 0 else 3}', q-t*.75, -LN[i]*1., .45, z+3.6, z+7.2, .1)
    for h, w in ((8.4, .28), (11.6, .28)): G.box('red', [[p[0], p[1], z+h]], [[.5, 14.6+W0, w]], yw, lit=.8)
    G.sign('arch', p-t*.55, -LN[i], 12.8, z+8.75, z+11.25, .1); G.sign('arch', p+t*.55, LN[i], 12.8, z+8.75, z+11.25, .1); a = np.linspace(-1, 1, 15); q = p+L_*(a*(14.2+W0))[:, None]; zz = z+11.9+2.4*np.sqrt(np.clip(1-a**2, 0, 1)); q[:, 2] = zz; G.poly('orng', q, .14); q2 = q+[0, 0, .5]; G.poly('yell', q2, .09); G.beam('red', q[1:-1]*[1, 1, 0]+[0, 0, z+11.8], q[1:-1], .07, lit=.8)
    G.box('lwarm', p+L_*(np.linspace(-.93, .93, 32)*(13.6+W0))[:, None]+[0, 0, 8.05]-t*.3, [[.13, .13, .10]], yw); G.lamp(at(i, np.linspace(-14, 14, 7), 8.), .5, 8)
def torii(G, p, yw, w, h, r, col='torii', lit=.85, tag=None, plaque=True):
    """myojin torii: p centre on the ground, yw = direction through the gate, w half distance of the pillars"""
    d = np.array([math.cos(yw), math.sin(yw), 0]); s = np.array([-d[1], d[0], 0]); p = np.asarray(p, float); k = h/14
    for sg in (-1, 1): a = p+s*sg*w; G.beam(col, [a+s*sg*.35*k], [a-s*sg*.15*k+[0, 0, h*.86]], r, r*.88, sides=12, lit=lit); shell(G, 'toriiK', a+s*sg*.35*k, [(r*1.25, -.8), (r*1.25, 1.1*k), (r, 1.25*k)], 12)
    G.box(col, [p+[0, 0, h*.70]], [[r*.55, w+2.4*k, .55*k]], yw, lit=lit); a = np.linspace(-1, 1, 9)
    for z0, th, dp, ex, c_ in ((h*.865, .55*k, r*.85, 3.2*k, col), (h*.865+1.1*k, .42*k, r*1.15, 4.0*k, 'toriiK')):
        q = p+s*(a*(w+ex))[:, None]+[0, 0, z0]; q[:, 2] += np.abs(a)**3*1.0*k
        for A, B in zip(q[:-1], q[1:]): V = np.array([[A+d*f*dp+[0, 0, g*th] for g in (-1, 1)]+[B+d*f*dp+[0, 0, g*th] for g in (-1, 1)] for f in (-1, 1)]); m, l = V[0], V[1]; G.quads('NeonPaint', [[m[2], m[0], m[1], m[3]], [l[0], l[2], l[3], l[1]], [m[1], l[1], l[3], m[3]], [m[2], l[2], l[0], m[0]]], None, c_, lit=lit)
        for e, f in ((0, 1), (-1, -1)): A = q[e]; G.quads('NeonPaint', np.array([[A-d*dp-[0, 0, th], A+d*dp-[0, 0, th], A+d*dp+[0, 0, th], A-d*dp+[0, 0, th]]])[:, ::-f], None, c_, lit=lit)
    if plaque: [G.sign('shrine', p-d*f*(r*.6+.05), -s*f, .95*k, p[2]+h*.755, p[2]+h*.755+1.9*k, .08) for f in (1, -1)]
def roof(G, c, yw, hw, hd, h, z, k=.62, lift=.9, col='kawara', under='woodL', lit=.55):
    """curved hipped roof with raised corners: eaves half size hw x hd, ridge plate k of the size"""
    ca, sa = math.cos(yw), math.sin(yw); W_ = lambda P_: np.c_[c[0]+P_[:, 0]*ca-P_[:, 1]*sa, c[1]+P_[:, 0]*sa+P_[:, 1]*ca, z+P_[:, 2]]; t = np.linspace(-1, 1, 7)
    for sx, sy, a, b in ((0, -1, hw, hd), (1, 0, hd, hw), (0, 1, hw, hd), (-1, 0, hd, hw)):
        L = []
        for f, zz in ((1., 0.), (.86, .22), (k+(1-k)*.35, .55), (k, 1.)): u = t*a*f; e = np.abs(t)**3*lift*(f > .8)*(1 if f == 1 else .45); o = np.full(7, b*f); xy = (np.c_[u, -o] if sy < 0 else np.c_[o, u] if sx > 0 else np.c_[-u, o] if sy > 0 else np.c_[-o, -u]); L.append(W_(np.c_[xy, zz*h+e]))
        for A, B in zip(L[:-1], L[1:]): G.quads('NeonPaint', np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1), None, col, lit=.25)
        I_ = np.c_[t*a*.62, np.full(7, -b*.62)]; xy = I_ if sy < 0 else np.c_[-I_[:, 1], I_[:, 0]] if sx > 0 else -I_ if sy > 0 else np.c_[I_[:, 1], -I_[:, 0]]; B = W_(np.c_[xy, np.full(7, .1)]); G.quads('NeonPaint', np.stack([L[0][:-1], B[:-1], B[1:], L[0][1:]], 1), None, under, lit=lit); lo = L[0]-[0, 0, .28]; G.quads('NeonPaint', np.stack([lo[:-1], lo[1:], L[0][1:], L[0][:-1]], 1), None, 'torii', lit=lit)
def temple(G, C, place, TZ, rng):
    p = np.array(PAGODA); z = TZ(*p); yw = yawT_(near(*p)); G.box('stone', [[*p, z+.2]], [[8.5, 8.5, 1.3]], yw, taper=.96, lit=.7)      # five-storey pagoda
    zz = z+1.5
    for k in range(5):
        b = 5.0-k*.5; h = 4.6-k*.12; G.box('torii', [[*p, zz+h/2-.3]], [[b, b, h/2]], yw, faces='xXyY', lit=np.array([[.95, .95, .6, .6]])); ca, sa = math.cos(yw), math.sin(yw)
        for a in range(4): d = np.array([math.cos(yw+a*math.pi/2), math.sin(yw+a*math.pi/2)]); s = np.array([-d[1], d[0]]); G.box('lwarm', [[*(p+d*(b+.03)+s*f*b*.55), zz+h*.42] for f in (-1, 1)], [[.03, b*.2, h*.2]], yw+a*math.pi/2, faces='X'); G.box('woodL', [[*(p+d*(b+.05)), zz+h*.42]], [[.05, b*.22, h*.26]], yw+a*math.pi/2, faces='X', lit=.9); G.box('torii', [[*(p+d*(b+1.0)), zz+.55]], [[.06, b+1.0, .08]], yw+a*math.pi/2, lit=.8)
        roof(G, p, yw, b+3.6-k*.12, b+3.6-k*.12, 2.4, zz+h-.7, k=.5); zz += h+.55
    G.beam('ttg', [[*p, zz-.4]], [[*p, zz+9.5]], .22, .08, sides=6); [shell(G, 'ttd', np.array([*p, zz+1.6+q*.75]), [(.9-q*.07, 0), (.9-q*.07, .16)], 10, lit=.9) for q in range(8)]; G.lamp([[p[0]+14*math.cos(a), p[1]+14*math.sin(a), z+3] for a in np.arange(6)*1.047], 1.2, 14); G.blocker(p, (5, 5), yw, z+26)
    h = np.array(HALL); z = TZ(*h)+.2; y2 = yawT_(near(*h))-math.pi/2; G.box('stone', [[*h, z-.4]], [[15, 11, 2.2]], y2, lit=.6); G.box('plaster', [[*h, z+4]], [[11.5, 7.5, 2.6]], y2, faces='xXyY', lit=.9); d = np.array([math.cos(y2), math.sin(y2)]); s = np.array([-d[1], d[0]])      # main hall
    for f in (-1, 1): G.beam('torii', [[*(h+d*x*2.75+s*f*8.6), z+1.7] for x in range(-4, 5)], [[*(h+d*x*2.75+s*f*8.6), z+6.8] for x in range(-4, 5)], .3, sides=6, lit=.9); G.box('lwarm', [[*(h+d*x*2.75+s*f*7.55), z+4.0] for x in np.arange(-3.5, 4)], [[.95, .04, 1.5]], y2, faces='yY')
    roof(G, h, y2, 17, 13, 6.4, z+6.4, k=.45, lift=1.2); G.box('kawara', [[*h, z+13.3]], [[8.2, .5, .7]], y2); G.lamp([[*(h+d*x), z+3.5] for x in (-16, 0, 16)]+[[*(h-s*14), z+4], [*(h+s*14), z+4]], 1.1, 9); G.blocker(h, (13, 9), y2, z+11)
def park(G, C, place, TZ, rng):
    """temple hill: plaster walls, sakura rows, stone lanterns, lantern strings, torii"""
    leg1, leg2 = (I_T6+42, I_T7-42), (I_T7+42, I_T8-40)
    for (lo, hi), sg in ((leg1, 1), (leg1, -1), (leg2, -1)):
        for q0, q1 in ((lo, I_TORII-8), (I_TORII+8, hi)) if lo < I_TORII < hi else ((lo, hi),):
            i = np.arange(q0, q1, 2); f = lambda pr: [(sg*(l+W0), z) for l, z in pr]
            if len(i) < 3: continue
            G.strip('NeonPaint', i, f([(17.7, -.6), (17.7, .5)]), flip=sg > 0, col='stone'); G.strip('NeonPaint', i, f([(17.8, .5), (17.8, 2.1)]), flip=sg > 0, col='plaster'); G.strip('NeonPaint', i, f([(17.35, 2.0), (18.0, 2.55), (18.65, 2.0)]), flip=sg > 0, col='kawara'); G.strip('NeonPaint', i, f([(17.8, 2.06), (17.35, 2.0)]), flip=sg > 0, col='wood'); G.box('wood', at(i[::2], np.full(len(i[::2]), sg*(17.76+W0)), 1.3), [[.09, .06, .8]], [yawT_(k) for k in i[::2]], faces='xXyY')
    for i, h in ((I_TORII, 19.), (I_T8-52, 15.)): torii(G, P[i]-[0, 0, .3], yawT_(i), 14.6+W0, h, 1.05); G.lamp(np.array([at(i+f, sg*(13.2+W0), 1.) for f in (-4, 4) for sg in (-1, 1)]), 1.2, 9)
    chochin(G, I_T8-34, I_T8+44, 1); chochin(G, I_T7-30, I_T7+34, -1)
    for k, i in enumerate(range(I_T6+34, tu[0]-8, 11)):
        for sg in (1, -1):
            if min(abs(i-I_TORII), abs(i-I_T8+52)) < 6 or sg > 0 and abs(i-I_T8) < 46 or i > I_T8+60 and k % 2: continue      # the outside of the summit hairpin stays open: view over the city
            p = at(i, sg*(16.85+W0)); place(f'sakura{(k+(sg > 0)) % 3}', p[0], p[1], TZ(p[0], p[1])-.05, rng.uniform(0, 6.28), rng.uniform(.78, .85)); q = at(i+5, sg*(14.6+W0)); place('toro', q[0], q[1], TZ(q[0], q[1])-.02, yawT_(i)); G.lamp([[p[0], p[1], p[2]+2.2]], .85, 6); G.lamp([[*q[:2], q[2]+1.6]], .5, 3.5)
            if rng.random() < .55: q = at(i+int(rng.integers(0, 6)), sg*rng.uniform(31, 42)); place(f'sakura{int(rng.integers(3))}', q[0], q[1], TZ(q[0], q[1])-.05, rng.uniform(0, 6.28), rng.uniform(1., 1.35)) if tree.query(q[:2])[0] > 27 and C.clear(q, 3, 3) else 0; G.lamp([[*q[:2], q[2]+2.2]], .5, 5)
    for i in list(range(leg1[0]+3, leg1[1], 13))+list(range(leg2[0]+4, leg2[1]+2, 13)):
        if min(abs(i-I_TORII), abs(i-I_T8+52)) < 5: continue
        u = np.linspace(-1, 1, 13); q = at(i, u*(13.7+W0), 8.4)-np.array([0, 0, 1.])*(1.1*(1-u**2))[:, None]; G.poly('black', q, .025, sides=3); m = q[1:-1:1]-[0, 0, .42]; col = ['lwarm', 'pink', 'lwarm'][i % 3]
        for A in (m,): [G.quads('NeonPaint', np.stack([A+ring_(6, r0)[j]+[0, 0, z0], A+ring_(6, r0)[(j+1) % 6]+[0, 0, z0], A+ring_(6, r1)[(j+1) % 6]+[0, 0, z1], A+ring_(6, r1)[j]+[0, 0, z1]], 1), None, 'red' if (r0+r1) < .4 and z0 > 0 else 'lred' if i % 2 else 'lwarm') for r0, z0, r1, z1 in ((.16, -.34, .27, -.16), (.27, -.16, .27, .16), (.27, .16, .16, .34)) for j in range(6)]
        for sg in (-1, 1): G.beam('wood', [at(i, sg*(13.8+W0), -.3)], [at(i, sg*(13.8+W0), 8.6)], .11, .08, sides=5)
        G.lamp(at(i, np.array([-12., -4., 4., 12.]), 6.5), .42, 6)
def chochin(G, a, b, sg):
    """festival frame with two rows of paper lanterns along the outside of a bend"""
    s_ = np.arange(a, b, .75); f = lambda l, z: (lambda k, t: at(k, np.full(len(k), sg*l), z)*(1-t)[:, None]+at(k+1, np.full(len(k), sg*l), z)*t[:, None])(np.floor(s_).astype(int), s_ % 1); yw = YAWT[np.floor(s_).astype(int)]
    for z, col in ((3.2, 'lwarm'), (4.1, 'lred')): G.box(col, f(15.1+W0, z), [[.30, .27, .33]], yw, faces='xXyY', taper=.9)
    i = np.arange(a, b+1, 4); G.box('wood', at(i, np.full(len(i), sg*(15.1+W0)), 2.0), [[.08, .08, 2.7]], YAWT[i], faces='xXyY'); G.strip('NeonPaint', i, [(sg*(15.0+W0), 4.62), (sg*(15.0+W0), 4.74)], flip=sg > 0, col='wood'); G.lamp(at(i[::2], np.full(len(i[::2]), sg*(13.4+W0)), 3.4), .85, 8.)
def wheel(G, place):
    c = np.array([*WHEEL, 0.]); z = level(*WHEEL); R = 46; yw = math.radians(8); d = np.array([math.cos(yw), math.sin(yw), 0]); s = np.array([-d[1], d[0], 0]); H = np.array([c[0], c[1], z+R+9]); n = 36; a = np.arange(n+1)*2*math.pi/n; rim = lambda r, x: H+s*(r*np.cos(a))[:, None]+np.array([0, 0, 1.])*(r*np.sin(a))[:, None]+d*x
    for x in (-1.6, 1.6): G.poly('brw', rim(R, x), .28, lit=.9); G.poly('brw', rim(R-3.2, x), .2, lit=.9)
    cols = ['cyan', 'blue', 'purp', 'pink', 'orng', 'lgreen']; r0, r1 = rim(3, 0)[:-1], rim(R-3.2, 0)[:-1]
    for k in range(n): G.beam(cols[k*6//n], [r0[k]], [r1[k]], .10, .24, sides=3); G.beam(cols[k*6//n], [rim(R+.1, 0)[k]], [rim(R+.1, 0)[k+1]], .42, sides=4)
    g = rim(R+2.6, 0)[:-1]; G.box('white', g, [[1.3, 1.1, 1.25]], yw, lit=.7, taper=.85); G.box('lwarm', g, [[1.34, .8, .5]], yw, faces='xX'); G.beam('white', [H-d*3], [H+d*3], 2.6, sides=10, lit=.9); [G.box('lcool', [H+d*f*3.05], [[.05, 1.6, 1.6]], yw) for f in (-1, 1)]
    for f in (-1, 1):
        for g_ in (-1, 1): G.beam('white', [np.array([*(c+s*g_*22+d*f*9)[:2], z-1])], [H+d*f*3.2], 1.0, .7, sides=6, lit=.8)
    b = c+[0, 0, 0]; G.box('white', [[c[0], c[1], z+2.5]], [[11, 24, 3]], yw, lit=.8); G.box('cyan', [[*(b+d*f*11.05)[:2], z+4.6] for f in (-1, 1)], [[.05, 23, .25]], yw); G.lamp([[*(c+s*q+d*f*14)[:2], z+5] for q in (-16, 0, 16) for f in (-1, 1)], 1., 9)
def crane(G, x, y, yw, boom=38., col='red'):
    """ship-to-shore gantry, boom towards -Y side of its yaw"""
    ca, sa = math.cos(yw), math.sin(yw); W_ = lambda P_: (lambda q: np.c_[x+q[:, 0]*ca-q[:, 1]*sa, y+q[:, 0]*sa+q[:, 1]*ca, 3.6+q[:, 2]])(np.atleast_2d(np.asarray(P_, float))); Bm = lambda A, B, r, c_=col: G.beam(c_, W_(A), W_(B), r, lit=.6)
    L = [(sx*8, sy*7.5) for sx in (-1, 1) for sy in (-1, 1)]; Bm([(a, b, 0) for a, b in L], [(a, b, 30) for a, b in L], .7); Bm([(a, b, z) for z in (12, 30) for a, b in ((-8, -7.5), (-8, 7.5))], [(8, b, z) for z in (12, 30) for b in (-7.5, 7.5)], .55); Bm([(s, -7.5, z) for s in (-8, 8) for z in (12, 30)], [(s, 7.5, z) for s in (-8, 8) for z in (12, 30)], .5); Bm([(s, -7.5, 12) for s in (-8, 8)], [(s, 7.5, 30) for s in (-8, 8)], .35)
    Bm([(s, 16, 31) for s in (-2.2, 2.2)], [(s, -boom, 31) for s in (-2.2, 2.2)], .7, 'white'); Bm([(-3, -4, 30), (3, -4, 30)], [(0, -4, 48), (0, -4, 48)], .5); Bm([(0, -4, 48)]*3, [(0, -boom+3, 31.5), (0, -boom*.5, 31.5), (0, 15, 31.5)], .16, 'white'); q = np.arange(-boom+4, 16, 6.); Bm(np.c_[0*q-2.2, q, 0*q+31], np.c_[0*q+2.2, q, 0*q+31], .25, 'white'); G.box('white', W_([(0, 8, 33)]), [[3, 5, 1.8]], yw, lit=.6); G.box('lcool', W_([(0, k, 30.1) for k in (-boom*.8, -boom*.4, 0, 12)]), [[.5, .5, .12]], yw); G.box('lred', W_([(0, -4, 48.6), (0, -boom, 32)]), [[.4, .4, .4]], yw); G.lamp(W_([(0, k, 28) for k in (-6, 10)]), 1.4, 16)
def cont(G, k, c, yw):
    """40 ft container: sides from the shop atlas (8 cells of 128 x 112 px)"""
    d = np.array([math.cos(yw), math.sin(yw)]); n = np.array([-d[1], d[0]]); c = np.asarray(c); u, v = (1536+k % 4*128)/2048, k//4*112/1024; uv = (u+.001, v+.0015, u+.0615, v+112/1024-.0015); ue = (u+.001, v+.0015, u+.0125, uv[3]); z0, z1 = c[2]-1.29, c[2]+1.29
    for f in (-1, 1): G.wall('WindowShop', c[:2]-n*f*1.22-d*f*6.05, c[:2]-n*f*1.22+d*f*6.05, z0, z1, uv); G.wall('WindowShop', c[:2]+d*f*6.05-n*f*1.22, c[:2]+d*f*6.05+n*f*1.22, z0, z1, ue)
    G.quads('NeonPaint', [[[*(c[:2]+d*a*6.05+n*b*1.22), z1] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], None, ['c1', 'c2', 'c3', 'c4', 'c5', 'c1', 'c2', 'grey'][k])
def quay(G, C, place, TZ, rng):
    i0, i1 = tu[1]+14, I_RAMP+26; cr = ((near(-405, -190), 'red'), (near(-92, -205), 'c2')); cols = np.array(['c1', 'c2', 'c3', 'c4', 'c5', 'red', 'c2'])
    for i in range(i0, i1, 7):                               # container stacks between road and water
        
        for k, l in enumerate((18.2+W0, 21.0+W0)):
            n = int(rng.integers(0, 5 if k else 4)); p = at(i, -l); 
            if n and shore(*p[:2]) > 4 and not any(abs(i-c_) < 9 for c_, _ in cr): z = level(*p[:2])-.05+1.3+np.arange(n)*2.6; G.box('c1', np.c_[np.tile(p[:2]+rng.uniform(-.3, .3, 2), (n, 1)), z], [[6.05, 1.22, 1.29]], yawT_(i), faces='xXyYZ') if False else [cont(G, int(rng.integers(8)), [*p[:2], q], yawT_(i)+rng.uniform(-.01, .01)) for q in z]
    for i, c_ in cr: p = at(i, -34.-W0); crane(G, p[0], p[1], yawT_(i), 34, c_); G.lamp([[*at(i, -15.-W0)[:2], 9]], .7, 9)
def ship(G, x, y, yw):
    """container ship / dinner boat lights in the bay"""
    ca, sa = math.cos(yw), math.sin(yw); w = lambda a, b, z: [x+a*ca-b*sa, y+a*sa+b*ca, z]; G.box('c1', [w(0, 0, 2.5)], [[62, 9, 4]], yw, tag='Fbay'); G.box('white', [w(-44, 0, 13)], [[7, 8, 7]], yw, tag='Fbay'); [G.box('lwarm', [w(-44, 0, z)], [[7.05, 8.05, .45]], yw, faces='xXyY', tag='Fbay') for z in (9, 12, 15, 18)]; r = np.random.default_rng(4)
    for a in range(-30, 56, 13): [G.box(str(r.choice(['c1', 'c2', 'c3', 'c4', 'c5'])), [w(a, b, 8+q*2.6)], [[6, 2.6, 1.3]], yw, tag='Fbay') for b in (-5.4, 0, 5.4) for q in range(int(r.integers(1, 4)))]
def yakata(G, x, y, yw):
    """pleasure boat with rows of red lanterns"""
    ca, sa = math.cos(yw), math.sin(yw); w = lambda a, b, z: [x+a*ca-b*sa, y+a*sa+b*ca, z]; G.box('wood', [w(0, 0, .5)], [[11, 2.6, .8]], yw); G.box('lwarm', [w(-.5, 0, 2.1)], [[8.5, 2.2, .8]], yw, faces='xXyY'); G.box('kawara', [w(-.5, 0, 3.1)], [[9.2, 2.7, .22]], yw); G.box('lred', [w(a, b, 2.65) for a in np.linspace(-9, 8, 9) for b in (-2.75, 2.75)], [[.28, .28, .34]], yw)
def gantry(G, i, keys):
    """overhead direction signs on a steel frame"""
    t, L_, yw = frame_at(i); p = P[i]; z = p[2]; zc = z+bank[i]*0
    for sg in (-1, 1): q = at(i, sg*(13.3+W0), 0.); G.box('steel', [[q[0], q[1], q[2]+4.8]], [[.18, .18, 5.]], yw, faces='xXyY')
    G.box('steel', [[p[0], p[1], z+h] for h in (8.2, 9.6)], [[.12, 13.4+W0, .12]], yw); u = np.linspace(-13-W0, 13+W0, 14); G.beam('steel', p+L_*u[:-1, None]+np.stack([0*u[1:], 0*u[1:], np.where(np.arange(13) % 2, 8.2, 9.6)], 1), p+L_*u[1:, None]+np.stack([0*u[1:], 0*u[1:], np.where(np.arange(13) % 2, 9.6, 8.2)], 1), .05, sides=3)
    for k, l in zip(keys, (8., -8.)): q = p+L_*l-t*.35; G.sign(k, q, -L_, 5.2, z+6.9, z+10.8, .16, 'lgrey'); G.box('lcool', [q-t*.9+[0, 0, 6.7]], [[.06, 4.6, .05]], yw)
def build(G, C, place, TZ, rng):
    tokyo_tower(G, C); sky_tower(G); city_hall(G, C); rail(G, C); start_arch(G); temple(G, C, place, TZ, rng); park(G, C, place, TZ, rng); wheel(G, place); quay(G, C, place, TZ, rng); gantry(G, I_RAMP+44, ('road1', 'road0')); gantry(G, I_SW+58, ('road0', 'road1')); gantry(G, I_T17+58, ('road1', 'road0')); ship(G, -330, -760, .12); ship(G, 760, -900, 2.7)
    for x, y, a in ((250, -120, .4), (400, -30, 2.2), (180, -60, 1.2), (470, -70, .1), (330, 30, .2), (30, -390, .2), (505, -130, 1.4)): yakata(G, x, y, a)
    sg_ = [(sg, a, b) for sg in (1, -1) for a, b in runs((sg*K > 1/200) & ~TUN & ~BRI)]
    for sg, a, b in sg_:                                     # chevrons outside the slow corners
        for i in range(a+2, b, 8): q = at(i, -sg*(13.05+W0), 0.); t = T[i]; f = np.array([t[0], t[1]])*.8+LN[i, :2]*(-sg)*.6; f /= np.hypot(*f); G.sign('chevL' if sg > 0 else 'chevR', q, (f[1], -f[0]), .62, q[2]+1.0, q[2]+2.24, .08, 'dark')
    for q in (113, 690, 911, 1099, 2258):                    # distance boards before the slow corners
        for o, k in ((50, 'g100'), (25, 'g50')): p = at(q-o, -13.2-W0, 0.); G.sign(k, p, -LN[q-o], .6, p[2]+1.3, p[2]+2.5, .08, 'dark')
