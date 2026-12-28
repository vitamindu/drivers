"""London buildings and landmarks. build() fills the Builder and the occlusion raster, bridges() adds the two river crossings.
KEEP: (x, y, r) discs without vegetation; INFO: places for props.py."""
from kit import *
r = np.random.default_rng(12); KEEP = []; INFO = {}; I = near_i; A2 = lambda *v: np.array(v, float)
BH = lambda b: BANDS[b.split('.')[0]][b.split('.')[1]][2]
def bv(b, *f): v0, v1, _ = BANDS[b.split('.')[0]][b.split('.')[1]]; return [v0+(v1-v0)*q for q in f]
def perp(t): return np.array([-t[1], t[0]])
def rect(cx, cy, w, d, a=0.): t = A2(math.cos(a), math.sin(a)); u = perp(t); c = A2(cx, cy); return [c-t*w/2-u*d/2, c+t*w/2-u*d/2, c+t*w/2+u*d/2, c-t*w/2+u*d/2]
circ = lambda p, R, n, a0=0.: [p+R*A2(math.cos(a0+2*np.pi*k/n), math.sin(a0+2*np.pi*k/n)) for k in range(n)]
SQ = (math.pi/4, 2.25*math.pi)                             # four-sided lathe aligned with the axes
# ------------------------------------------------------------------ street rows
STY = dict(regent=(['stone.shop', 'stone.noble', 'stone.upper', 'stone.upper', 'stone.attic'], 'mansard', 'stone.plain', [16, 24]), govt=(['stone.rust', 'stone.noble', 'stone.upper', 'stone.upper', 'stone.attic'], 'flat', 'stone.plain', [16, 24]),
    stucco=(['stone.stucco0', 'stone.stucco1', 'stone.stucco1', 'brick.cornice'], 'mansard', 'stone.plain', [8]), red=(['brick.red0', 'brick.red1', 'brick.red1', 'brick.red1'], 'front', 'stone.plain', [12, 16]), stock=(['brick.stock0', 'brick.stock1', 'brick.stock1'], 'gable', 'brick.plain', [8]),
    pub=(['brick.pub', 'brick.stock1', 'brick.stock1'], 'gable', 'brick.plain', [8]), shopred=(['brick.pub', 'brick.red1', 'brick.red1', 'brick.red1'], 'mansard', 'stone.plain', [8, 16]), ware=(['brick.ware']*5, 'flat', 'brick.plain', [16, 20, 24]), flats=(['brick.flats']*7, 'flat', 'brick.plain', [24, 32]),
    office=(['stone.rust']+['brick.office']*6, 'flat', 'stone.plain', [24, 32]), glass=(['mark.glass']*8, 'flat', 'mark.glass', [24, 32]))
def porch(B, p, t, n, z):
    for q in (-.95, .95): B.lathe('street.white', p+t*q+n*1.5, [(.2, z), (.17, z+3.0)], 6)
    B.box('stone.plain', p+n*.85, t, 1.25, .95, z+3.0, z+3.55); B.box('stone.plain', p+n*.8, t, 1.2, .8, z-.2, z+.25)
def house(B, st, a, b, z, u0, up=0, zb=None, ends=(True, True), depth=12., face=(False, False), pav=False, back=False):
    rows, roof, side, _ = STY[st]; rows = list(rows)
    if up > 0: rows[2:2] = [rows[2]]*up
    elif up < 0 and len(rows) > 3: del rows[2:2-up]
    L = math.dist(a, b); t = (b-a)/L; n = A2(t[1], -t[0]); k = len(rows); col = 'stone.plain' if st in ('red', 'stucco') else side
    if pav: a, b = a+n*1.1, b+n*1.1; depth += 1.1
    led = dict(regent=[(1, .22, .35), (2, .24, .30), (k-1, .45, .62), (k, .5, .35)], govt=[(1, .22, .35), (2, .24, .30), (k-1, .45, .62), (k, .6, .40)], stucco=[(k, .6, .42), (1, .22, .3)], red=[(1, .25, .22)], ware=[(k, .35, .22)], pub=[(1, .25, .38)], shopred=[(1, .25, .38)]).get(st, [])
    zt = B.house(a, b, z, rows, depth, roof, side, ends, 1.6, u0, 1., zb, led, dict(gable=3.4, front=4.6).get(roof, 3.), {'stock': 2, 'pub': 1, 'stucco': 2, 'red': 1, 'shopred': 1, 'regent': 1, 'govt': 1}.get(st, 0), col=col, back=back, face=face, pu=8/3 if st in ('stucco', 'stock', 'pub') else 4.)
    top = zt+(2.5 if roof == 'mansard' else 0)
    if pav:                                                # pavilion: pediment over the projecting front
        m = (a+b)/2; w = min(L/2-.4, 7.); gablet(B, m-t*w+n*.25, m+t*w+n*.25, m+n*.25, zt+.05, 3.2, -n*6); [B.box('stone.plain', m+t*e-n*.4, n, .7, .55, zt-.1, zt+1.5) for e in (-L/2+.7, L/2-.7)]
    if st in ('regent', 'govt'):                           # domed corner turret where a row ends
        for e, p in ((0, a+t*2.6), (1, b-t*2.6)):
            if face[e]: p = p-n*2.6; B.lathe('stone.plain', p, [(3.5, zt), (3.5, zt+.5), (2.9, zt+.6)], 12, smooth=False); B.lathe('stone.upper', p, [(2.8, zt+.5), (2.8, zt+4.)], 8, smooth=False, k=32/(2*math.pi*2.8)); B.lathe('stone.plain', p, [(3.3, zt+4.), (3.3, zt+4.5), (2.8, zt+4.6)], 12, smooth=False); B.lathe('mark.lead', p, [(3.*math.cos(q)**.9, zt+4.6+3.6*math.sin(q)) for q in np.linspace(0, 1.45, 6)], 12); B.lathe('street.gold', p, [(.35, zt+8.1), (.12, zt+9.), (.04, zt+11.)], 5)
    if st == 'stucco': porch(B, a+t*1.6, t, n, z)
    if st == 'red':                                        # canted bays rising through the upper floors
        for q in np.arange(6., L-1.5, 8.):
            p = a+t*q; zz = z+4.; v = [p-t*1.7, p-t*.95+n*1.0, p+t*.95+n*1.0, p+t*1.7]; B.quad('stone', [(*c, zz) for c in v[::-1]], [(0, bv('stone.plain', .1)[0])]*4, .4)
            for _ in rows[1:]:
                for (c, d), (uu, uw) in zip(zip(v, v[1:]), ((.45, 1.), (1.05, 1.9), (.45, 1.))): B.wall('brick.red1', c, d, zz, None, uu, 1., None, uu+uw)
                zz += 3.4
            B.flat('mark.lead', v, zz, 1.)
    if st in ('regent', 'pub', 'shopred'):                 # striped awnings
        for c in np.arange(4, L, 8.):
            if r.random() < .5: continue
            p = a+t*c; w = 2.9; zz = z+3.0; f = lambda q, o, h: (*(p+t*q+n*o), h); u = lambda x, y: ((15+x)/16, (2.6+2.8*y)/16)
            B.quad('street', [f(-w, 1.5, zz-.75), f(w, 1.5, zz-.75), f(w, .12, zz), f(-w, .12, zz)], [u(.01, 0), u(.01, 1), u(.8, 1), u(.8, 0)], 1.); B.quad('street', [f(-w, 1.5, zz-1.), f(w, 1.5, zz-1.), f(w, 1.5, zz-.75), f(-w, 1.5, zz-.75)], [u(.01, 0), u(.01, 1), u(.2, 1), u(.2, 0)], 1.)
    return zt
def room(q, m=HALF+5.5):
    """is the footprint q clear of the road, the river and earlier buildings?"""
    q = np.asarray(q); w = np.linspace(0, 1, 5); g = np.concatenate([np.outer(1-v, (q[0]*(1-u)+q[1]*u))+np.outer(v, (q[3]*(1-u)+q[2]*u)) for u in w for v in (w,)]); c = q.mean(0); k = c+(g-c)*.86; return tree.query(g)[0].min() > m and osmp(*k.T).max() < -40 and wet(*g.T).max() < -4
def row(B, gz, i0, i1, lat, styles, up=(0, 0, 1), depth=12., back=True):
    """houses along the track from sample i0 to i1 at lateral `lat`, skipping places without room; styles is cycled"""
    if i1 < i0: i1 += N
    i = np.arange(i0, i1+1) % N; q = P[i, :2]+LN[i, :2]*lat; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; pt = lambda x: np.array([np.interp(x, s, q[:, 0]), np.interp(x, s, q[:, 1])]); x = 0.; k = 0; L = []
    while x < s[-1]-7:
        st = styles[k % len(styles)]; w = min(float(r.choice(STY[st][3])), s[-1]-x); a, b = pt(x), pt(x+w); a, b = (a, b) if lat > 0 else (b, a); l = math.dist(a, b); t = (b-a)/max(l, 1e-6); n = A2(t[1], -t[0])
        if l > w*.6 and room([a+n*1.2, b+n*1.2, b-n*depth, a-n*depth]): L.append((k, st, a, b)); x += w
        else: x += 4.
        k += 1
        if L and L[-1][0] != k-1: L.append((k, None, None, None))
    for e, (k, st, a, b) in enumerate(L):
        if st is None: continue
        za, zb = float(gz(*a)), float(gz(*b)); fe = (e == 0 or L[e-1][1] is None, e == len(L)-1 or L[e+1][1] is None)
        m = (a+b)/2; n = (b-a)/math.dist(a, b); n = A2(-n[1], n[0]); w = P[::4, :2]-(m+n*depth); seen = back and ((w@n > 6) & (np.linalg.norm(w, axis=1) < 135)).any()      # storeys on the back only where the lap passes behind
        house(B, st, a, b, max(za, zb)+.02, 8*r.integers(0, 4), int(r.choice(up)), min(za, zb), depth=depth, face=fe if lat > 0 else fe[::-1], pav=st in ('regent', 'govt') and k % 4 == 2 and math.dist(a, b) >= 15, back=True if seen else 'plain')
def block(B, gz, st, a, b, up=0, depth=12., back=False):
    a, b = A2(*a), A2(*b); n = max(1, round(math.dist(a, b)/STY[st][3][0]))
    for k in range(n): p, q = a+(b-a)*k/n, a+(b-a)*(k+1)/n; za, zb = float(gz(*p)), float(gz(*q)); house(B, st, p, q, max(za, zb)+.02, 8*(k % 4), up, min(za, zb), (k == 0, k == n-1), depth, back=back)
def pinnacle(B, p, w, z, h): B.box('mark.tracery', p, (1, 0), w/2, w/2, z-1, z+h*.35, False); B.lathe('mark.lead', p, [(w*.62, z+h*.35), (0, z+h)], 4, 1., *SQ, False)
def turret(B, band, p, r0, z0, z1, h, seg=8):
    z = z0
    while z < z1-.1: B.lathe(band, p, [(r0, z), (r0, min(z+BH(band), z1))], seg, smooth=False); z += BH(band)
    B.lathe('stone.plain', p, [(r0*1.14, z1), (r0*1.14, z1+.6)], seg, smooth=False); B.lathe('mark.lead', p, [(r0*1.18, z1+.6), (r0*.55, z1+.6+h*.42), (0, z1+.6+h)], seg, smooth=False); B.lathe('street.gold', p, [(.16, z1+h), (.05, z1+h+2.2)], 4)
def crenel(B, a, b, z, h=1.1, w=1.5, pitch=3.1, th=.9):
    L = math.dist(a, b); t = (b-a)/L; n = max(1, int(L/pitch))
    for k in range(n): B.box('mark.rag', a+t*(k+.5)*L/n, t, w/2, th/2, z, z+h, True, 1., tile=False)
def hip(B, q, ra, rb, z0, z1): [B.slope('mark.lead', *e, z0, z1) for e in ((q[0], q[1], rb, ra), (q[2], q[3], ra, rb), (q[1], q[2], rb, rb), (q[3], q[0], ra, ra))]
def gablet(B, a, b, m, z, h, back):                        # triangular front a-b with apex over m, roof running to `back`
    p, l = bv('mark.portland', 0, 1), bv('mark.lead', 0, 1); L = math.dist(a, b)/32; B.quad('mark', [(*a, z), (*b, z), (*m, z+h)], [(0, p[0]), (L, p[0]), (L/2, p[1])], 1.)
    for e in (a, b): B.quad('mark', [(*e, z), (*(e+back), z), (*(m+back), z+h), (*m, z+h)], [(0, l[0]), (.2, l[0]), (.2, l[1]), (0, l[1])], 1.)
# ------------------------------------------------------------------ landmarks
AX = (A2(1, 0), A2(-1, 0), A2(0, 1), A2(0, -1))
def clocktower(B, gz):
    c = A2(CBX-HALF-21, 124); z = float(gz(*c)); w = 7.; z1 = z+55; B.box('mark.gothic', c, (1, 0), w, w, z-2, z1, False, (.7, 1.))
    for sx in (-1, 1):
        for sy in (-1, 1): p = c+[sx*w, sy*w]; B.box('mark.gothic', p, (1, 0), .95, .95, z-2, z1+15, False); pinnacle(B, p, 2., z1+15.5, 7)
    B.box('stone.plain', c, (1, 0), w+1.2, w+1.2, z1-.8, z1+.4); B.box('mark.tracery', c, (1, 0), w+.7, w+.7, z1+.4, z1+13.4, False); B.box('stone.plain', c, (1, 0), w+1.5, w+1.5, z1+13.4, z1+14.4)
    for n in AX:                                           # dials in a gilded frame
        t = perp(n); p = c+n*(w+.78); R = 4.9; zc = z1+6.9; f = lambda a, b, o=0.: (*(p+t*a+n*o), zc+b); g = R+.7; B.quad('street', [f(-g, -g), f(g, -g), f(g, g), f(-g, g)], [SW['gold']]*4, 1.); an = np.linspace(0, 2*np.pi, 25)[:-1]; B.quad('street', [f(R*math.cos(a), R*math.sin(a), .12) for a in an], [((2+1.98*math.cos(a))/16, (7.5+1.98*math.sin(a))/16) for a in an], 1.)
    z2 = z1+14.4; B.box('mark.gothic', c, (1, 0), w-.4, w-.4, z2, z2+5, False); B.box('stone.plain', c, (1, 0), w+.5, w+.5, z2+5, z2+5.6); B.lathe('mark.lead', c, [(w*1.38, z2+5.6), (w*.80, z2+13)], 4, 1., *SQ, False); B.box('mark.tracery', c, (1, 0), w*.52, w*.52, z2+13, z2+16.5, False); B.box('stone.plain', c, (1, 0), w*.62, w*.62, z2+16.5, z2+17)
    B.lathe('mark.lead', c, [(w*.85, z2+17), (w*.34, z2+22), (.35, z2+31)], 4, 1., *SQ, False); B.lathe('street.gold', c, [(.5, z2+31), (.7, z2+31.8), (.12, z2+32.6), (.05, z2+36)], 6); [B.lathe('mark.lead', c+n*w*.86, [(1.5, z2+8.), (0, z2+12)], 4, 1., *SQ, False) for n in AX]; occ_poly(rect(*c, 16, 16), z2+12); KEEP.append((*c, 13)); INFO['clock'] = list(c)
def palace(B, gz):
    X0, X1, ya, yb = CBX-316, CBX-60, 108, 158; z = 7.; zt = z+22.5; q = [A2(X0, ya), A2(X1, ya), A2(X1, yb), A2(X0, yb)]
    for e in range(4):
        a, b = q[e], q[(e+1) % 4]; L = math.dist(a, b); t = (b-a)/L; n = -perp(t); m = round(L/(16. if e % 2 == 0 else 12.5))
        for k in range(4): B.wall('mark.gothic', a, b, z+5*k, None, 0, (.7+.07*k, .77+.07*k))
        B.wall('mark.tracery', a, b, z+20, None, 0, 1.); B.ledge('stone.plain', a, b, z+19.7, .5, .35); B.tiled('mark.granite', a, b, z-9, z, 0, .7)
        for k in range(m+1): p = a+t*L*k/m+n*.6; B.box('mark.gothic', p, t, 1.25, 1.25, z-2, zt+1.5, False); pinnacle(B, p, 2.5, zt+2, 9 if k % 2 == 0 else 7)
    ym = (ya+yb)/2; B.flat('mark.lead', q, zt-.8); hip(B, [A2(X0+3, ya+3), A2(X1-3, ya+3), A2(X1-3, yb-3), A2(X0+3, yb-3)], A2(X0+12, ym), A2(X1-12, ym), zt-.6, zt+9); occ_poly(q, zt+3); [pinnacle(B, A2(x, ym), 3., zt+8, 9) for x in np.arange(X0+24, X1-10, 24)]
    c = A2((X0+X1)/2, 133); turret(B, 'mark.gothic', c, 8.5, zt-1, zt+17, 30); [pinnacle(B, p, 1.6, zt+16, 8) for p in circ(c, 9, 8)]; occ_poly(rect(*c, 14, 14), zt+35)
    v = A2(X0-16, 146); w = 12.; B.box('mark.gothic', v, (1, 0), w, w, z-2, z+72, False); B.box('mark.tracery', v, (1, 0), w+.3, w+.3, z+72, z+77, True, tb='mark.lead'); [turret(B, 'mark.gothic', p, 2.8, z-2, z+80, 12) for p in rect(*v, 2*w, 2*w)]
    B.lathe('mark.lead', v, [(w*1.2, z+77), (w*.4, z+84)], 4, 1., *SQ, False); B.lathe('street.iron', v, [(.35, z+82), (.12, z+104)], 6); B.quad('street', [(v[0]+a, v[1], z+b) for a, b in ((0, 98), (9, 98), (9, 103), (0, 103))], [(8/16, 8/16), (11/16, 8/16), (11/16, 9.5/16), (8/16, 9.5/16)], 1.)
    occ_poly(rect(*v, 24, 24), z+78); KEEP.append(((X0+X1)/2, 133, 150)); clocktower(B, gz); B.box('mark.gothic', (X1+5, 124), (1, 0), 6, 5.5, z-1, z+15, True, tb='mark.lead')
def cathedral(B, gz):
    cx, cy = 208, 588; z = float(gz(cx-40, cy)); S_ = 'mark.portland'
    def body(xa, xb, ya, yb):
        q = [A2(xa, ya), A2(xb, ya), A2(xb, yb), A2(xa, yb)]
        for k in range(4):
            a, b = q[k], q[(k+1) % 4]; B.wall('stone.rust', a, b, z-1, z+3.5, 0, (.6, .8)); zz = z+3.5
            for bn in ('noble', 'upper', 'noble', 'upper'): zz = B.wall('stone.'+bn, a, b, zz, None, 0, 1.)
            B.ledge('stone.plain', a, b, z+11.2, .5, .6); B.ledge('stone.plain', a, b, zz-.2, .8, .9); t = (b-a)/math.dist(a, b); B.box('stone.plain', (a+b)/2+perp(t)*.3, t, math.dist(a, b)/2, .3, zz+.6, zz+1.6, True, tile=False)
        B.flat('mark.lead', q, zz-.2); occ_poly(q, zz+1); return zz
    zz = body(cx-72, cx+80, cy-18, cy+18); body(cx-15, cx+15, cy-38, cy+38); c = A2(cx, cy); L = lambda b, p, seg, **k: B.lathe(b, c, p, seg, **k)
    L(S_, [(20.5, zz), (20.5, zz+6)], 24); L('stone.plain', [(21.3, zz+6), (21.3, zz+6.8), (17.5, zz+6.8)], 24); L('stone.upper', [(15.6, zz+6.8), (15.6, zz+17.5)], 32, smooth=False, rib=1.); [B.lathe(S_, p, [(.72, zz+6.8), (.6, zz+16.8)], 6) for p in circ(c, 18.4, 32)]
    L('stone.plain', [(18.0, zz+16.8), (19.6, zz+17), (19.6, zz+18.3), (16.2, zz+18.3), (16.2, zz+19.6)], 32); L('stone.attic', [(16., zz+19.4), (16., zz+24)], 32, rib=1.); R = 16.6; zd = zz+24; L('mark.lead', [(R*math.cos(a)**.92, zd+R*1.16*math.sin(a)) for a in np.linspace(0, 1.38, 10)], 32)
    zl = zd+R*1.13; L('stone.plain', [(4.3, zl), (4.3, zl+1.2), (3., zl+1.2)], 12); L(S_, [(2.6, zl+1.2), (2.4, zl+10)], 8, smooth=False); [B.lathe(S_, p, [(.45, zl+1.2), (.4, zl+8.5)], 5) for p in circ(c, 3.4, 8)]; L('stone.plain', [(3.9, zl+8.5), (3.9, zl+9.4), (2.4, zl+10.4)], 12); L('mark.lead', [(2.4, zl+10.4), (1.9, zl+13), (.5, zl+15.5)], 10); L('street.gold', [(.3, zl+15.4), (1.2, zl+16.8), (.2, zl+18.2)], 8)
    B.pbox('gold', c, (0, 1), .18, .18, zl+18, zl+23); B.pbox('gold', c, (0, 1), 1.4, .18, zl+20.8, zl+21.2); occ_poly(circ(c, 17, 8), zd+8); xf = cx-72
    for z0_, h_, ys in ((z+1.2, 9.6, (-10.6, -8.8, -6.0, -4.2, -1.4, 1.4, 4.2, 6., 8.8, 10.6)), (z+12.6, 8.2, (-7.4, -5.8, -2.6, 2.6, 5.8, 7.4))):      # west front: two storeys of coupled columns
        [B.lathe(S_, A2(xf-4.5, cy+y), [(.75, z0_), (.62, z0_+h_)], 7) for y in ys]; B.box('stone.plain', (xf-3, cy), (0, 1), ys[-1]+1.6, 3.2, z0_+h_, z0_+h_+1.7, True)
    gablet(B, A2(xf-6.2, cy+9.4), A2(xf-6.2, cy-9.4), A2(xf-6.2, cy), z+22.5, 5.2, A2(6.4, 0)); [B.box('stone.plain', (xf-8, cy), (0, 1), 14-k*.4, 3.4-k*.5, z-1, z+.2+k*.2, True) for k in range(6)]
    for s in (-1, 1):
        p = A2(xf+1, cy+s*16.5); B.box('stone.noble', p, (0, 1), 6., 6., z-1, z+22.5, True); B.box('stone.noble', p, (0, 1), 5., 5., z+22.5, z+31.5, True); B.box('stone.plain', p, (0, 1), 5.6, 5.6, z+31.2, z+32, True); B.lathe(S_, p, [(3.6, z+32), (3.4, z+41)], 8, smooth=False); [B.lathe(S_, q, [(.5, z+32), (.45, z+40)], 5) for q in circ(p, 4.4, 8, .39)]
        B.lathe('stone.plain', p, [(5.1, z+40), (5.1, z+41), (3., z+41.6), (2.8, z+45), (3.3, z+45.4)], 10); B.lathe('mark.lead', p, [(3.2, z+45.4), (2.6, z+48.5), (.9, z+51), (.3, z+54)], 10); B.lathe('street.gold', p, [(.2, z+54), (.7, z+54.8), (.1, z+56)], 6); occ_poly(rect(*p, 10, 10), z+45)
    KEEP.append((cx, cy, 90)); INFO['cathedral'] = [cx, cy]
def rtower(B, p, R, z0, z1):
    z = z0
    while z < z1: B.lathe('mark.rag', p, [(R, z), (R*.98, min(z+4, z1))], 12); z += 4
    B.flat('mark.rag', circ(p, R*.8, 12), z1-1.); [B.box('mark.rag', p+(q-p)*(1-.4/R), perp((q-p)/R), .85, .45, z1-.05, z1+1.1, True, 1., tile=False) for q in circ(p, R, 8)]; occ_poly(circ(p, R, 8), z1)
def castle(B, gz):
    q = [A2(*p) for p in ((304, 107), (490, 107), (490, 160), (456, 190), (412, 222), (362, 214), (312, 180))]; H_ = 9.; assert tree.query(np.array(q))[0].min() > HALF+9
    for a, b in zip(q, q[1:]+q[:1]):
        z, z1 = min(float(gz(*a)), float(gz(*b))), max(float(gz(*a)), float(gz(*b)))+H_; L = math.dist(a, b); t = (b-a)/L; m = perp(t)*1.2; B.tiled('mark.rag', a, b, z-2, z1, 4*r.integers(0, 6), (.7, 1.)); B.flat('mark.rag', [a, b, b+m, a+m], z1-.05); crenel(B, a+m*.35, b+m*.35, z1-.02); occ_poly([a, b, b+m*2, a+m*2], z1); [rtower(B, a+(b-a)*k, 4.6, z-2, z1+3) for k in np.linspace(0, 1, max(2, round(L/36)))[1:-1]]
    for p in q: z = float(gz(*p)); rtower(B, p, 6.2, z-2, z+H_+5.5)
    c = A2(398, 158); z = float(gz(*c)); zt = z+27; k = rect(*c, 38, 34)
    for a, b in zip(k, k[1:]+k[:1]):                       # the keep: slim round-headed windows, buttresses, battlements
        L = math.dist(a, b); t = (b-a)/L; n = -perp(t); B.tiled('mark.rag', a, b, z-3, zt, 0, (.75, 1.)); crenel(B, a-n*.5, b-n*.5, zt, 1.2, 1.7, 3.4)
        for zz, h in ((z+8, 2.6), (z+15, 3.2), (z+21, 2.4)):
            for e in np.arange(6, L-5, 5.2): p = a+t*e; [B.quad('street', [(*(p-t*x+n*o), zz-y), (*(p+t*x+n*o), zz-y), (*(p+t*x+n*o), zz+h+y), (*(p-t*x+n*o), zz+h+y)], [SW[s]]*4, 1.) for x, y, o, s in ((1., .35, .06, 'stone'), (.6, 0, .10, 'glass'))]
        [B.box('mark.portland', a+t*e+n*.2, t, .8, .5, z-2, zt-2, True, 1.) for e in np.arange(L/5, L-1, L/5)]
    B.flat('mark.lead', k, zt-1); occ_poly(k, zt+3)
    for p in k:
        B.box('mark.rag', p, (1, 0), 3.4, 3.4, z-3, zt+6, True); [crenel(B, p+u*3-perp(u)*3.3, p+u*3+perp(u)*3.3, zt+6, 1., 1.2, 2.2, .6) for u in AX]; B.lathe('mark.lead', p, [(2.9, zt+6.4), (3.1, zt+8), (2.2, zt+10.2), (.5, zt+11.6)], 8); B.lathe('street.gold', p, [(.12, zt+11.5), (.05, zt+15)], 4); B.pbox('gold', p+[.6, 0], (1, 0), .7, .04, zt+13.6, zt+14.4)
    KEEP.append((398, 158, 78)); INFO['castle'] = [398, 158]
def wheel(B, gz):
    c = np.array([-60., -221., 78.]); R = 62.; n = np.array([.97, -.243, 0]); u = np.array([.243, .97, 0]); up = np.array([0, 0, 1.]); f = lambda a, rr, o=0.: c+(u*math.cos(a)+up*math.sin(a))*rr+n*o; m = 48; W_ = SW['white']
    for k in range(m):
        a, b = 2*np.pi*k/m, 2*np.pi*(k+1)/m; h = (a+b)/2; [B.beam('white', f(a, rr, o), f(b, rr, o), .42, up=n) for rr, o in ((R, 1.7), (R, -1.7), (R-3.4, 0))]; [B.beam('white', f(a, R, o), f(h, R-3.4, 0), .16) for o in (1.7, -1.7)]; B.beam('white', f(a, R, 1.7), f(a, R, -1.7), .16)
        if k % 2 == 0: B.beam('lead', f(a, R-3.4, 0), c+n*4*(1 if k % 4 else -1), .12)
    for k in range(32):                                    # capsules
        p = f(2*np.pi*k/32, R+2.6); rings = [[p+n*x+(u*math.cos(q)+up*math.sin(q))*y for q in np.linspace(0, 2*np.pi, 7)] for x, y in ((-3.6, .4), (-2.6, 1.7), (0, 2.05), (2.6, 1.7), (3.6, .4))]; [B.quad('street', [s0[j], s0[j+1], s1[j+1], s1[j]], [SW[col]]*4, 1.) for s0, s1, col in zip(rings, rings[1:], ('white', 'glass', 'glass', 'white')) for j in range(6)]
    V = [[c+n*x+(u*math.cos(q)+up*math.sin(q))*y for q in np.linspace(0, 2*np.pi, 9)] for y, x in ((.1, -6.2), (2.2, -6), (2.6, -5), (2.6, 5), (2.2, 6), (.1, 6.2))]; [B.quad('street', [V[i][j], V[i][j+1], V[i+1][j+1], V[i+1][j]], [W_]*4, 1.) for i in range(5) for j in range(8)]
    gd = lambda q: np.array([q[0], q[1], float(gz(q[0], q[1]))-.5])
    for s in (-1, 1): foot = gd(c-u*24+n*6+u*s*13); B.beam('white', foot, c+n*6., 2.0, 2.0); B.pbox('granite', foot, u, 2.4, 2.4, foot[2]-1, foot[2]+1.6)
    B.beam('white', gd(c-u*44+n*6), c+n*6, .35); B.box('mark.glass', (c-u*26-n*16)[:2], u, 12, 5, 5.5, 12.5, True, tb='mark.lead'); KEEP.append((-60, -221, 58)); INFO['wheel'] = [float(v) for v in c]
def slab(B, band, q0, q1, z0, z1, n=None):
    """prismatic tower between footprint q0 at z0 and q1 at z1 with whole storeys"""
    n = n or max(1, round((z1-z0)/BH(band))); q0, q1 = np.array(q0, float), np.array(q1, float); v = bv(band, 0, 1); sh = band.split('.')[0]; m = len(q0)
    for e in range(n):
        a, b = q0+(q1-q0)*e/n, q0+(q1-q0)*(e+1)/n; za, zb = z0+(z1-z0)*e/n, z0+(z1-z0)*(e+1)/n
        for k in range(m): j = (k+1) % m; L = math.dist(a[k], a[j])/32; B.quad(sh, [(*a[k], za), (*a[j], za), (*b[j], zb), (*b[k], zb)], [(0, v[0]), (L, v[0]), (L, v[1]), (0, v[1])], 1.)
    B.flat('mark.lead', q1, z1)
def skyline(B):
    B.key = 'FE'; O_ = A2(130, 30); c = A2(430, 520)+O_; H_, R = 172, 27; tt = np.r_[np.linspace(0, .9, 20), .94, .97, .99]      # ---- City cluster: gherkin, leaning wedge, flared tower, slabs
    B.lathe('mark.diagrid', c, [(R*(.80+.20*math.sin(min(1, t/.38)*math.pi/2)) if t < .38 else R*math.sqrt(max(0, 1-((t-.38)/.62)**2.3)), 12+H_*t) for t in tt]+[(0, 12+H_)], 20, rib=1.)
    q = rect(475, 590, 50, 44); q1 = [q[0]+[0, 38], q[1]+[0, 38], q[2], q[3]]; slab(B, 'mark.glass', q, q1, 12, 214, 48)
    for z in np.linspace(20, 206, 9): y = q[0][1]+38*(z-12)/202; B.beam('sky', (q[0][0]-.2, y-.6, z), (q[1][0]+.2, y-.6, z), .9)
    [B.beam('sky', (x, q[0][1]-.7, 12), (x, q[0][1]+37.3, 214), .8) for x in np.linspace(q[0][0], q[1][0], 5)]
    c = A2(255, 470)+O_; e = rect(*c, 40, 34, .3); k = lambda s: [c+(p-c)*s for p in e]; slab(B, 'mark.glass', e, k(1.1), 12, 90, 20); slab(B, 'mark.glass', k(1.1), k(1.28), 90, 152, 16); P_ = lambda b, x, y, w, d, a, z0, z1, n, s=1.: slab(B, b, rect(x, y, w, d, a), rect(x, y, w*s, d*s, a), z0, z1, n)
    P_('mark.glass', 630, 630, 34, 34, .2, 12, 196, 44, .9); P_('mark.glass', 630, 630, 22, 22, .2, 196, 226, 6, .5); P_('brick.office', 525, 670, 40, 30, -.2, 12, 182, 44); P_('mark.glass', 690, 550, 30, 44, .1, 12, 118, 27); P_('brick.flats', 430, 690, 36, 36, .5, 12, 120, 30); P_('mark.glass', 345, 630, 44, 30, .1, 12, 98, 22)
    B.key = 'FS'; c = A2(470, -432); z = 7.; H_ = 268.; an = np.radians([12, 60, 98, 150, 195, 236, 282, 330]); R = np.array([31, 34, 30, 35, 31, 34, 30, 33.]); fl = 40; tw = r.uniform(.965, 1.0, 8); v = bv('mark.glass', 0, 1)      # ---- shard-like spire: eight leaning glass planes that never quite meet
    ring = lambda t, k: c+A2(3*t, -2*t)+A2(math.cos(an[k]), math.sin(an[k]))*R[k]*(1-t*.97)
    for k in range(8):
        j = (k+1) % 8
        for e in range(fl): t0, t1 = e/fl*tw[k], (e+1)/fl*tw[k]; a, b, p, q = ring(t0, k), ring(t0, j), ring(t1, k), ring(t1, j); a, b, p, q = a+(b-a)*.03, b+(a-b)*.03, p+(q-p)*.03, q+(p-q)*.03; L = math.dist(a, b)/32; B.quad('mark', [(*a, z+t0*H_), (*b, z+t0*H_), (*q, z+t1*H_), (*p, z+t1*H_)], [(0, v[0]), (L, v[0]), (L, v[1]), (0, v[1])], 1.)
    P_('mark.glass', 560, -400, 34, 26, .3, 7, 92, 21); P_('brick.office', 395, -400, 30, 30, .1, 7, 118, 32); P_('brick.flats', -380, -480, 30, 30, .4, 7, 128, 38); P_('mark.glass', -300, -430, 26, 34, .1, 7, 88, 20)
    B.key = 'FX'; [P_('mark.glass', x, y, w, w, 0, 6, h, 24) for x, y, w, h in ((2150, 190, 58, 235), (2060, 60, 52, 200), (2250, 40, 52, 200), (1960, 220, 44, 150), (2330, 230, 48, 165), (1900, 60, 40, 120), (2120, -60, 44, 140))]; B.lathe('mark.glass', (2150, 190), [(41, 235), (0, 262)], 4, 1., *SQ, False)      # ---- docklands, relay tower, west end hotels
    c = A2(-640, 1150); B.lathe('mark.lead', c, [(5, 15), (5, 150)], 10); [B.lathe(b_, c, [(q, a), (q, a+h)], 14, rib=1.) for a, h, q, b_ in ((105, 9, 9, 'brick.office'), (118, 8, 9, 'mark.glass'), (132, 9, 10, 'mark.glass'), (143, 6, 10, 'mark.glass'))]; B.lathe('street.lead', c, [(2.5, 150), (.5, 186)], 6)
    [P_('brick.office', x, y, w, w*.7, .3, 8, h, round(h/4)) for x, y, w, h in ((-1160, 640, 34, 96), (-1260, 420, 30, 78), (-1330, 200, 40, 70), (-1240, -260, 36, 92), (-1400, -300, 44, 74))]
    sty = [['brick.ware']*5, ['stone.rust']+['stone.upper']*3+['stone.attic'], ['brick.flats']*7, ['brick.stock1']*4, ['brick.office']*6, ['mark.glass']*6, ['brick.red1']*5]      # ---- river fronts away from the lap
    for bk, s, sp in ((nbank, 1, [(-2600, CBX-345), (700, 2700)]), (sbank, -1, [(-2600, CBX-60), (700, 2700)])):
        for a, b in sp:
            x = a
            while x < b:
                w = int(r.choice([20, 28, 36, 44])); q = [A2(x, float(bk(x))+s*24), A2(x+w, float(bk(x+w))+s*24)][::s]; n = -perp(q[1]-q[0])/math.dist(*q); e = [q[0], q[1], q[1]-n*22, q[0]-n*22]; zz = 6.5
                for bn in sty[r.integers(len(sty))]: [B.wall(bn, e[k], e[(k+1) % 4], zz, None, 4*r.integers(0, 6)) for k in (0, 1, 3)]; zz += BH(bn)
                B.flat('mark.lead', e, zz); x += w+r.choice([0, 0, 9])
    B.key = None
def square(B, gz):
    c = A2(-430, 272); z = float(gz(*c)); INFO['square'] = [*c, z]; KEEP.append((*c, 46)); G = 'mark.granite'; [B.box(G, c, (1, 0), w, w, z-1, z+.35*(k+1), True) for k, w in enumerate((8.5, 7.7, 6.9, 6.1))]
    B.box(G, c, (1, 0), 3.6, 3.6, z+1.4, z+9.5, True); B.box('stone.plain', c, (1, 0), 4.2, 4.2, z+9.2, z+10., True); [B.pbox('iron', c+u*3.62, perp(u), 2.6, .06, z+3, z+7.6) for u in AX]; B.lathe('street.stone', c, [(2.3, z+10), (2.0, z+10.8), (1.75, z+11.2), (1.5, z+43), (2.0, z+44), (2.6, z+45.5)], 14); B.box('stone.plain', c, (1, 0), 2.5, 2.5, z+45.5, z+46.4)
    B.lathe('street.stone', c, [(1., z+46.4), (.95, z+49)], 8); B.lathe('street.granite', c, [(q, z+49+h) for q, h in ((.75, 0), (.62, 1.6), (.9, 2.8), (.72, 3.9), (.3, 4.3), (.38, 4.8), (.3, 5.2), (0, 5.4))], 8)
    for u in ((1, 1), (-1, 1), (1, -1), (-1, -1)):          # bronze lions
        d = A2(*u)/1.414; p = c+A2(*u)*9.6; B.box(G, p, d, 2.6, 1.3, z-1, z+2.6); B.pbox('iron', p-d*.3, d, 1.7, .62, z+2.6, z+3.9, .92); B.pbox('iron', p+d*1.2, d, .75, .7, z+3.2, z+5.1, .8); B.pbox('iron', p+d*1.7, d, .5, .42, z+4.2, z+5.2, .8); [B.pbox('iron', p+d*1.6+perp(d)*e, d, 1.0, .2, z+2.6, z+3.1) for e in (-.45, .45)]
    for s in (-1, 1):                                      # fountains
        p = c+A2(-8, s*30); B.lathe(G, p, [(9.2, z-.5), (9.2, z+.75), (8.6, z+.75), (8.6, z+.45)], 20, rib=.25); B.flat('mark.glass', circ(p, 8.6, 20), z+.5); B.lathe('street.stone', p, [(1.4, z+.4), (.8, z+1.8), (3.0, z+2.6), (3.0, z+2.8), (.6, z+2.8), (.5, z+4), (1.5, z+4.6), (.2, z+4.7)], 12); INFO.setdefault('fountains', []).append([*map(float, p), z+4.7])
    O_ = A2(-432, 490); Q = lambda x, y: A2(x, y)+O_; zc = float(gz(*O_)); q = [Q(-16, -12), Q(28, -12), Q(28, 12), Q(-16, 12)]                        # church with a steeple on the east side
    for k in range(4): a, b = q[k], q[(k+1) % 4]; B.wall('stone.rust', a, b, zc-1, zc+3.5, 0, .8); B.wall('stone.noble', a, b, zc+3.5); B.wall('stone.upper', a, b, zc+8); B.ledge('stone.plain', a, b, zc+11.2, .7, .6)
    m0, m1 = Q(-16, 0), Q(28, 0); B.slope('mark.lead', q[0], q[1], m1, m0, zc+11.7, zc+16.5); B.slope('mark.lead', q[2], q[3], m0, m1, zc+11.7, zc+16.5); occ_poly(q, zc+13); [B.lathe('mark.portland', Q(-22.5, y), [(.85, zc+1), (.7, zc+10.6)], 8) for y in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5)]; B.box('stone.plain', Q(-20, 0), (0, 1), 12.4, 4, zc+10.6, zc+12, True)
    gablet(B, Q(-24, 12.4), Q(-24, -12.4), Q(-24, 0), zc+12, 4.9, A2(8, 0)); [B.box('stone.plain', Q(-23.5, 0), (0, 1), 13.5, 5-k*.6, zc-.6, zc+.2+k*.2, True) for k in range(5)]; p = Q(-8, 0)
    for w, a, b in ((4.2, 12, 23), (3.4, 23.4, 31)): B.box('stone.upper', p, (1, 0), w, w, zc+a, zc+b, True); B.box('stone.plain', p, (1, 0), w+.5, w+.5, zc+b-.4, zc+b+.4)
    B.lathe('mark.portland', p, [(2.8, zc+31.3), (2.6, zc+38), (3.1, zc+38.4), (1.9, zc+39.5), (.25, zc+56)], 8, smooth=False); B.lathe('street.gold', p, [(.1, zc+56), (.5, zc+56.6), (.05, zc+58)], 5); occ_poly(rect(*p, 8, 8), zc+38)
def powerstation(B, gz):
    y = -338; X_ = 118; z = float(gz(X_, y+4)); q = [A2(X_+90, y), A2(X_-90, y), A2(X_-90, y-60), A2(X_+90, y-60)]; H_ = 32; g = bv('mark.glass', 0, 1); [B.tiled('brick.plain', q[k], q[(k+1) % 4], z-1, z+H_, 0, (.75, 1.)) for k in range(4)]; B.flat('mark.lead', q, z+H_); occ_poly(q, z+H_)
    for x in np.arange(X_-80, X_+86, 11.5):
        if abs(x-X_) > 14: B.quad('mark', [(x+2.4, y+.08, z+6), (x-2.4, y+.08, z+6), (x-2.4, y+.08, z+H_-5), (x+2.4, y+.08, z+H_-5)], [(0, g[0]), (.15, g[0]), (.15, g[1]), (0, g[1])], 1.); B.box('brick.plain', (x+5.75, y+.4), (1, 0), .9, .5, z-1, z+H_+1.2, True)
    B.box('brick.plain', (X_, y+4), (1, 0), 9, 9, z-1, z+92, True); B.box('brick.plain', (X_, y+4), (1, 0), 7.5, 7.5, z+92, z+97, True); B.box('mark.glass', (X_, y-28), (1, 0), 78, 14, z+H_, z+H_+8, True, tb='mark.lead'); occ_poly(rect(X_, y+4, 18, 18), z+95); KEEP.append((X_, y-20, 60)); INFO['power'] = [X_, y]
TW = HALF+8                                                # half width of the building over the tunnel
def terrace(B, gz):
    """government terrace the road passes under: both long fronts follow the bend, the portals are built by world.py"""
    ii = np.linspace(tu[0], tu[1], max(2, round((tu[1]-tu[0])*DS/16))+1).round().astype(int); zs = [max(P[a, 2], P[b, 2])+PAVE_ for a, b in zip(ii, ii[1:])]; H_ = 19.
    for e, (i, j) in enumerate(zip(ii, ii[1:])):
        for sg in (1, -1):
            a, b = [P[k, :2]+LN[k, :2]*sg*TW for k in ((j, i) if sg > 0 else (i, j))]; house(B, 'govt', a, b, zs[e], 8*(e % 4), 0, min(float(gz(*a)), float(gz(*b))), (False, False), TW-.2)
        if e: l, h = sorted((zs[e-1], zs[e])); k = ii[e]; a, b = [P[k, :2]+LN[k, :2]*s*TW for s in ((1, -1) if zs[e] > zs[e-1] else (-1, 1))]; B.quad('stone', [(*a, l+H_-1), (*b, l+H_-1), (*b, h+H_), (*a, h+H_)], [(0, bv('stone.plain', .1)[0]), (1.5, bv('stone.plain', .1)[0]), (1.5, bv('stone.plain', .9)[0]), (0, bv('stone.plain', .9)[0])], 1.)
    INFO['terrace'] = [(zs[0]+12.5, ['stone.upper', 'stone.attic']), (zs[-1]+12.5, ['stone.upper', 'stone.attic'])]
PAVE_ = .12
def build(B, gz, inpoly, LAWNS):
    R = lambda p, q, d, st, up=(0, 1), **k: row(B, gz, I(*p), I(*q), math.copysign(HALF+abs(d), d), st, up, **k)      # d = distance from the edge of the road, + = left
    palace(B, gz); cathedral(B, gz); castle(B, gz); wheel(B, gz); square(B, gz); powerstation(B, gz); terrace(B, gz); skyline(B)
    R((-160,122), (2,121), 13, ['govt'], (1,)); R((68,120), (120,122), 13, ['red', 'shopred']); block(B, gz, 'govt', (0, 192), (72, 192), 1, back=True)      # embankment
    R((150,130), (175,300), 12, ['office', 'glass', 'govt'], (0, 1)); R((180,306), (262,285), 12, ['govt', 'red', 'pub']); R((167,212), (170,282), -9, ['stock', 'stucco', 'stock', 'pub'], (0,)); R((267,276), (270,228), -9, ['stucco', 'stock'], (0,))      # castle hill
    R((335,247), (505,205), 12, ['glass', 'govt', 'office', 'red', 'shopred'], (0, 0, 1)); R((515,190), (TBX,116), 11, ['ware', 'shopred'], (0, 1))
    R((TBX,-114), (470,-238), 11, ['ware', 'ware', 'pub'], (0, 1)); R((465,-242), (350,-200), 10, ['ware', 'stock', 'pub', 'ware', 'glass']); R((470,-238), (380,-232), -11, ['ware', 'pub'], (0,)); R((395,-243), (250,-262), -10, ['ware', 'ware', 'stock', 'pub'], (0, 1), depth=16., back=True)      # warehouse esses
    R((310,-212), (165,-262), 10, ['stock', 'shopred', 'pub', 'ware']); R((235,-280), (60,-280), -10, ['ware', 'stock', 'pub'], (0, 1), depth=14., back=True); R((120,-262), (42,-215), 11, ['ware', 'flats'], (0, 1))
    R((-160,-215), (-160,-300), -10, ['flats'], (0, -1)); R((-256,-305), (-256,-235), -9, ['stock', 'pub', 'red'], (0,)); R((-160,-275), (-256,-255), 12, ['office', 'red', 'glass', 'flats'], (0, 1)); R((-258,-225), (CBX,-112), 12, ['govt', 'red', 'office'], (0, 1))      # hairpin and chicane
    R((CBX,112), (-350,300), -11, ['red', 'red', 'govt'], (1,)); R((-342,318), (-505,315), -11, ['govt'], (0,), back=True); R((-506,300), (-512,232), -9, ['stucco'], (0,)); R((-610,240), (-610,440), -9, ['stucco'], (0,))      # round the square
    block(B, gz, 'stucco', (-958, 205), (-958, 500)); block(B, gz, 'stock', (-945, 530), (-675, 530)); block(B, gz, 'flats', (0, -288), (-55, -288), 0, 14, True); block(B, gz, 'office', (-58, -288), (-112, -288), 1, 14, True); block(B, gz, 'govt', (48, 622), (130, 640), 0, 12, True)      # across the park, south of the wheel, north of the cathedral
    R((-611,462), (-395,582), 12, ['regent'], (0,)); R((-385,580), (-275,497), 12, ['regent'], (0,)); R((-350,560), (-215,482), -10, ['govt', 'red'], (0,), back=True)      # crescent
    R((-215,488), (35,554), 12, ['regent'], (0,)); R((-205,488), (22,550), -11, ['regent'], (0,)); R((95,455), (-185,396), 11, ['stucco', 'stucco', 'stock', 'pub'], (0,)); R((55,427), (-150,394), -10, ['stucco', 'red'], (0,)); R((-170,398), (-225,335), -11, ['govt', 'red'], (0,)); R((-262,214), (-240,165), 10, ['shopred', 'red'], (0,))      # cathedral hill
# ------------------------------------------------------------------ river crossings
def parapet(B, lo, hi, ca, cb, step=4):
    for sg in (1, -1):
        for i in range(lo, hi, step):
            j = min(i+step, hi); f = lambda k, l, z: at(k, sg*l, z)
            for prof, col in (([(0, -.1), (0, 1.0), (.25, 1.0), (.25, -.1)], ca), ([(-.06, 1.0), (-.06, 1.16), (.32, 1.16), (.32, 1.0)], cb), ([(-.03, .18), (-.03, .30)], cb), ([(-.03, .80), (-.03, .9)], cb)): [B.quad('street', [f(i, W_IN+p[0], p[1]), f(j, W_IN+p[0], p[1]), f(j, W_IN+q[0], q[1]), f(i, W_IN+q[0], q[1])], [SW[col]]*4, 1.) for p, q in zip(prof, prof[1:])]
            c = at(i, sg*(W_IN+.12), 0); B.pbox(cb, c, T[i], .16, .14, c[2]-.1, c[2]+1.25)
def bridges(B, extrude, M, gz):
    b0, b1 = br; X = TBX; E_ = HALF+2.4; J = HALF+1.65; AT = 16.; zf = lambda y: float(np.interp(-y, -P[b0-30:b1+30, 1], P[b0-30:b1+30, 2])); LEAD, PORT_ = bv('mark.lead', 0, 1), bv('mark.portland', 0, 1)
    def deck(a, b, h): extrude('Deck', [(E_,-.10),(E_,-h),(HALF-2,-h-.6),(2-HALF,-h-.6),(-E_,-h),(-E_,-.10)], M['Concrete'], a-1, b+1, smooth=False); [extrude('Deck', p, M['Concrete'], a-1, b+1, smooth=False) for p in ([(E_,-.10),(HALF+.9,-.09)], [(-HALF-.9,-.09),(-E_,-.10)])]
    deck(b0, b1, 1.3); parapet(B, b0, b1, 'blue', 'white'); Y = 38.; zd = zf(0); INFO['tower_bridge'] = [X, 0., zd]; W_, D_ = HALF+9.5, 9.4; tv = bv('mark.tower', 0, .045)
    for s in (1, -1):
        yc = s*Y; zc = zf(yc); q = [A2(X-W_-5, yc-11), A2(X+W_+5, yc-11), A2(X+W_+13, yc), A2(X+W_+5, yc+11), A2(X-W_-5, yc+11), A2(X-W_-13, yc)]; [B.tiled('mark.granite', q[k], q[(k+1) % 6], -4, zc-2.2, 0, (.6, 1.)) for k in range(6)]; B.flat('mark.granite', q, zc-2.2); zt = zc+AT+35
        for sx in (1, -1): B.box('mark.tower', A2(X+sx*(J+W_)/2, yc), (1, 0), (W_-J)/2, D_, zc-2.2, zc+AT, False, (.7, 1.))      # legs either side of the roadway
        xs = np.linspace(-J, J, 17); h = 6.6+8.2*(1-np.abs(xs/J)**1.8); uv = lambda x, z: ((x+24)/32, tv[0]+(tv[1]-tv[0])*np.clip(z/AT, 0, 1))
        for a, b, ha, hb in zip(xs, xs[1:], h, h[1:]):      # pointed arch: spandrels, soffit, pale moulding
            B.quad('mark', [(X+a, yc-D_, zc+ha), (X+b, yc-D_, zc+hb), (X+b, yc+D_, zc+hb), (X+a, yc+D_, zc+ha)], [(0, tv[0]), (.05, tv[0]), (.05, tv[1]), (0, tv[1])], .45)
            for sy in (1, -1): y = yc+sy*D_; B.quad('mark', [(X+a, y, zc+ha), (X+b, y, zc+hb), (X+b, y, zc+AT), (X+a, y, zc+AT)][::-sy], [uv(a, ha), uv(b, hb), uv(b, AT), uv(a, AT)][::-sy], .95); B.beam('white', (X+a, y+sy*.1, zc+ha+.35), (X+b, y+sy*.1, zc+hb+.35), .35, .7)
        q = rect(X, yc, 2*W_, 2*D_); [B.tiled('mark.tower', q[k], q[(k+1) % 4], zc+AT, zt, 0, 1.) for k in range(4)]; [B.ledge('stone.plain', q[k], q[(k+1) % 4], zz, .8, p) for zz, p in ((zc+AT-.4, .5), (zc+AT+14.6, .4), (zt-.4, .7)) for k in range(4)]; B.box('mark.tracery', (X, yc), (1, 0), W_, D_, zt+.4, zt+2.4, False)
        for sy in (1, -1):                                 # Portland stone piers and a tall central window bay on the road fronts
            y = yc+sy*D_; [B.box('mark.portland', (X+e, y), (1, 0), .75, .5, zc+AT+.4, zt-.4, False, 1.) for e in (-HALF-1, -9.4, 9.4, HALF+1)]; v = bv('mark.tower', .01, .99)
            for e in range(4): z0_, z1_ = zc+AT+.5+8.5*e, zc+AT+.5+8.5*(e+1); B.quad('mark', [(X-8.7, y+sy*.2, z0_), (X+8.7, y+sy*.2, z0_), (X+8.7, y+sy*.2, z1_), (X-8.7, y+sy*.2, z1_)][::-sy], [(0, v[0]), (.375, v[0]), (.375, v[1]), (0, v[1])][::-sy], 1.)
        for sx in (1, -1): B.box('mark.portland', (X+sx*(J+.45), yc), (1, 0), .7, D_+.35, zc+5.7, zc+6.8, True, bottom=True)
        zr = zt+18; hip(B, rect(X, yc, 2*W_-4, 2*D_-2), A2(X-W_+11, yc), A2(X+W_-11, yc), zt+.5, zr); occ_poly(q, zt+8); B.lathe('stone.plain', (X, yc), [(1.3, zr-2), (1.3, zr+2.6), (1.7, zr+2.8), (.1, zr+8)], 8, smooth=False)
        for sx in (-1, 0, 1): B.lathe('street.gold', A2(X+sx*(W_-11), yc), [(.3, zr+(8 if sx == 0 else -.5)), (.05, zr+(10.5 if sx == 0 else 4))], 5)
        [turret(B, 'mark.tower', p, 2.9, zc-2.2, zt+4, 15) for p in rect(X, yc, 2*W_, 2*D_)]
        for sy in (-1, 1): a, b = [A2(X+e, yc+sy*(D_+.3)) for e in (-5*-sy, 5*-sy)]; B.wall('mark.tower', a, b, zt+.4); gablet(B, a, b, (a+b)/2, zt+5.4, 5.6, A2(0, -sy*D_)); [B.wall('mark.tower', *e, zt+.4) for e in ((a+[0, -sy*6], a), (b, b+[0, -sy*6]))]
    za, zb = zd+39.5, zd+46.; ya, yb = -Y+D_, Y-D_; n = 12       # high level walkways
    for sx in (-1, 1):
        x = X+sx*(HALF-1); B.pbox('glass', (x, 0), (0, 1), yb, 1.7, za+.7, zb-.6, 1., 1., False)
        for z0_, z1_ in ((za, za+.7), (zb-.6, zb)): B.pbox('blue', (x, 0), (0, 1), yb, 2.2, z0_, z1_); B.quad('street', [(x-2.2, ya, z0_), (x-2.2, yb, z0_), (x+2.2, yb, z0_), (x+2.2, ya, z0_)], [SW['sky']]*4, .6)
        for k in range(n):
            y0_, y1_ = ya+(yb-ya)*k/n, ya+(yb-ya)*(k+1)/n
            for o in (-2.15, 2.15): B.beam('white', (x+o, y0_, za+.6), (x+o, y1_, zb-.5), .28); B.beam('white', (x+o, y1_, za+.6), (x+o, y0_, zb-.5), .28); B.beam('sky', (x+o, y0_, za+.6), (x+o, y0_, zb-.5), .3)
    for s in (1, -1):                                      # suspension ribs: deep curved trusses from the towers to the abutments
        m = 14; tt = np.linspace(0, 1, m+1); ys = s*(Y+D_)+s*(103-Y-D_)*tt; fl_ = np.array([zf(y) for y in ys]); hi = zf(s*Y)+2.2+33.5*(1-tt)**1.75; lo = np.maximum(hi-1.1-3.6*np.sin(np.pi*tt)**.8, fl_+1.2)
        for sx in (1, -1):
            x = X+sx*(HALF+3.1); f = lambda k, z: (x, ys[k], z[k])
            for k in range(m):
                [B.beam('blue', f(k, z), f(k+1, z), .75, .6) for z in (hi, lo)]; B.beam('white', f(k, lo), f(k+1, hi), .3); B.beam('white', f(k+1, lo), f(k, hi), .3); B.beam('sky', f(k+1, lo), f(k+1, hi), .35)
                if k: B.beam('sky', f(k, fl_-.2), f(k, lo), .28)
            c = A2(X+sx*(HALF+5.9), s*106.); z = zf(s*106.); q = rect(*c, 6.8, 8.4); B.box('mark.tower', c, (1, 0), 3.4, 4.2, z-14, z+10, False); turret(B, 'mark.tower', c, 3.0, z+10, z+14, 7); [B.ledge('stone.plain', q[k], q[(k+1) % 4], z+9.4, .8, .5) for k in range(4)]; occ_poly(q, z+14)
        yw = s*102; B.tiled('mark.granite', *[A2(X-E_-.1, yw), A2(X+E_+.1, yw)][::-s], -3, zf(yw)-1.2, 0, .6)
    c0, c1 = br2; X = CBX; f = lambda y: float(np.interp(y, P[c0-20:c1+20, 1], P[c0-20:c1+20, 2])); deck(c0, c1, .9); parapet(B, c0, c1, 'teal', 'green'); ye = np.linspace(-101, 100, 6)      # low iron arch bridge at the palace
    for y in ye[1:-1]: q = [A2(X-E_-1.6, y-2.2), A2(X+E_+1.6, y-2.2), A2(X+E_+5, y), A2(X+E_+1.6, y+2.2), A2(X-E_-1.6, y+2.2), A2(X-E_-5, y)]; [B.tiled('mark.granite', q[k], q[(k+1) % 6], -4, 4.2, 0, .8) for k in range(6)]; B.flat('mark.granite', q, 4.2); [B.box('mark.granite', (X+sx*(E_+.7), y), (1, 0), 1.2, 1.7, 4., f(y)-.1, True) for sx in (1, -1)]
    for a, b in zip(ye, ye[1:]):
        ys = np.linspace(a+2.2, b-2.2, 11); u = (ys-(a+b)/2)/((b-a)/2-2.2); h = 3.2+(np.array([f(y) for y in ys])-4.9)*np.sqrt(np.clip(1-u**2, 0, 1))
        for y0_, y1_, h0, h1 in zip(ys, ys[1:], h, h[1:]):
            for sx in (1, -1): x = X+sx*(E_+.05); B.quad('street', [(x, y0_, h0), (x, y1_, h1), (x, y1_, f(y1_)-.1), (x, y0_, f(y0_)-.1)], [SW['teal']]*4, .9); B.beam('green', (x+sx*.1, y0_, h0+.2), (x+sx*.1, y1_, h1+.2), .3, .45)
            B.quad('street', [(X-E_, y0_, h0), (X-E_, y1_, h1), (X+E_, y1_, h1), (X+E_, y0_, h0)], [SW['green']]*4, .45)
