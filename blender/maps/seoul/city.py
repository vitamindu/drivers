"""Buildings of the Seoul map: Teheran-ro style avenue, riverside apartment slabs, boulevard, corner towers, back rows and the far skyline."""
from batch import *
r = np.random.default_rng(21); u = r.uniform; FA, NS, HN, FR = [M(k) for k in ('WindowFacade', 'NeonStreet', 'WindowHanok', 'WindowFar')]; CO, DK, WH, STL = M('Concrete'), M('Dark'), M('White'), M('Steel')
lerp = lambda a, b, t: np.asarray(a)*(1-t)+np.asarray(b)*t
def wall(a, b, z0, fl, row, style, sky0=.75):
    """atlas facade: 16 m wide cells (stretched to fit) x groups of floors; returns the top"""
    _, _, nf, fh = FAC[row]; L = math.dist(a, b); n = max(1, round(L/16)); x1 = 16. if L > 12.5 else max(4, 4*round(L/4)); k = 0
    while k < fl:
        m = min(nf, fl-k); za, zb = z0+k*fh, z0+(k+m)*fh
        for i in range(n): rect(FA, lerp(a, b, i/n), lerp(a, b, (i+1)/n), za, zb, fac(row, style*2+int(r.integers(2)), r.random() < .5 and row != 'gable', 0, x1, 0, m*fh), sky=[(sky0 if k == 0 else 1)]*2+[1, 1])
        k += m
    return z0+fl*fh
def farwall(a, b, z0, z1, layer='', off=None, bay=3.4, fh=3.7, **k): L = math.dist(a, b); o = r.integers(0, 32, 2)/32 if off is None else off; rect(FR, a, b, z0, z1, (o[0], o[1], o[0]+round(L/bay)/32, o[1]+round((z1-z0)/fh)/32), layer=layer, **k)
def clear(q, m, what):                                    # smallest distance of a footprint from the centre line
    d = min(tree.query(lerp(q[i], q[(i+1) % 4], k/12))[0] for i in range(4) for k in range(12)); 
    if d < m: print('TOO CLOSE', what, np.mean(q, 0).round(), round(float(d), 1))
    return d >= m
def foot(c, t, w, d): t = np.asarray(t[:2], float); n = np.array([-t[1], t[0]]); return [np.asarray(c[:2], float)+t*a*w/2+n*b*d/2 for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]
def shops(a, b, z, seq, h=5., depth=.9, light=.75):
    L = math.dist(a, b); n = max(1, round(L/16)); t = (np.subtract(b, a))/L; o = np.array([t[1], -t[0]])
    for i in range(n):
        p, q = lerp(a, b, i/n), lerp(a, b, (i+1)/n); m = (p+q)/2; k = seq[i % len(seq)]
        for j in range(2): rect(NS, lerp(p, q, j/2), lerp(p, q, (j+1)/2), z, z+h, st(f'shop{k}', j/2, (j+1)/2), sky=[.7, .7, .9, .9])
        [add_light(*(lerp(p, q, f)+o*2.2), z+2.6, light, 6.5) for f in (.25, .75)]
    boxm(CO, (np.asarray(a)+b)/2+o*depth/2, t, L/2, depth/2, z+h-.12, z+h+.28, bottom=True)
def vsign(p, t, o, z, k, w=1.05, h=6.2):
    """projecting sign: hangs off the facade point p along the outward normal o, faces along +-t"""
    p = np.asarray(p, float); a, b = p+o*.25, p+o*(.25+w); s = .16; uv = st(f'v{k}')
    rect(NS, b-t*s, a-t*s, z, z+h, uv) if np.cross(np.r_[a-b, 0], (0, 0, 1))@np.r_[-t, 0] > 0 else rect(NS, a-t*s, b-t*s, z, z+h, uv)
    rect(NS, a+t*s, b+t*s, z, z+h, uv) if np.cross(np.r_[b-a, 0], (0, 0, 1))@np.r_[t, 0] > 0 else rect(NS, b+t*s, a+t*s, z, z+h, uv)
    e0, e1 = (b-t*s, b+t*s); e0, e1 = (e0, e1) if np.cross(np.r_[e1-e0, 0], (0, 0, 1))@np.r_[o, 0] > 0 else (e1, e0); rect(DK, e0, e1, z, z+h, (0, 0, 0, 0)); boxm(DK, p+o*.15, o, .15, .05, z+.8, z+.95); boxm(DK, p+o*.15, o, .15, .05, z+h-.9, z+h-.75)
def roofkit(q, t, z, tall):
    c = np.mean(q, 0); w, d = math.dist(q[0], q[1]), math.dist(q[1], q[2]); quad(CO, [(*p, z) for p in q], sky=.95)
    boxm(CO, c, t, w*.28, d*.27, z, z+(5.5 if tall else 3.2))
    if tall: [boxm(NS, p, t, .35, .35, z+.1, z+.9, uv=st('red')) for p in (lerp(q[0], c, .06), lerp(q[2], c, .06))]
    elif r.random() < .5: boxm(M('White'), lerp(q[int(r.integers(4))], c, .45), t, 1.6, 1.3, z, z+2.2)
KEEPOUT = []; FOOT = []
def bld(c, t, w, d, z, fl, row, style, front, seq=(0, 1, 2), lobby=False, signs=0, faces='fs', sideshop=False, top=True):
    """box building centred on c, w along t; front = 0 (right of t) or 2 (left of t)"""
    t = np.asarray(t[:2], float)/np.linalg.norm(t[:2]); q = foot(c, t, w, d); ed = [(q[i], q[(i+1) % 4]) for i in range(4)]; o = np.array([t[1], -t[0]])*(1 if front == 0 else -1); clear(q, 19.5, 'building'); FOOT.append((np.array(q), fl)); KEEPOUT.append((float(c[0]), float(c[1]), math.hypot(w, d)/2)); gh = 6. if lobby else 5.; fh = FAC[row][3]; H = z+gh+fl*fh
    a, b = ed[front]; boxm(CO, c, t, w/2+.1, d/2+.1, z-2.5, z+.06, top=False); shops(a, b, z, (6, 7) if lobby else seq, gh, 1.6 if lobby else .9, .6 if lobby else .8); wall(a, b, z+gh, fl, row, style)
    for e in (1, 3):
        a, b = ed[e]
        if sideshop: shops(a, b, z, seq[::-1], gh)
        else: rect(FA, a, b, z, z+gh, fac('comm', style*2+1, False, 0, 16, 0, 3.5), sky=[.6, .6, .85, .85])
        wall(a, b, z+gh, fl, row, style)
    if 'b' in faces: farwall(*ed[(front+2) % 4], z, H)
    if top: roofkit(q, t, H, fl > 13)
    if fl > 13:                                            # lit crown
        for e in (front, 1, 3): a, b = ed[e]; rect(NS if r.random() < .5 else DK, a, b, H, H+2.2, st('crown'))
    if signs:
        a, b = ed[front]; L = w; tt = (b-a)/L; m = int(L//5.2); ks = r.permutation(20)
        for i in range(m+1):
            p = lerp(a, b, np.clip((i+.02)/m, .03, .97)); zz = z+gh+.6; lim = H-.5; [vsign(p, tt, o, zz+j*6.5, int(ks[(i*2+j) % 20])) for j in range(signs) if zz+j*6.5+6.2 < lim]
        for f in range(min(fl, signs*2)):                  # flat boards between the floors
            for x in np.arange(3.2, L-3, 5.4):
                if r.random() < .55: p = a+tt*(x-2)+o*.22; zf = z+gh+f*fh-.1; rect(NS, p, p+tt*4, zf, zf+.95, st(f'h{r.integers(6)}'))
        add_light(*((a+b)/2+o*4), z+9, .7, 9)
    return H
def slab(c, t, w, z, fl, style, num, d=13., front='both', noground=False):
    """apartment slab: balconies on the long sides, painted number on the gables"""
    t = np.asarray(t[:2], float)/np.linalg.norm(t[:2]); q = foot(c, t, w, d); ed = [(q[i], q[(i+1) % 4]) for i in range(4)]; boxm(CO, c, t, w/2+.2, d/2+.2, z-4, z+.4, top=False); H = z+.4+fl*2.8; clear(q, 19.5, 'building'); FOOT.append((np.array(q), fl)); KEEPOUT.append((float(c[0]), float(c[1]), math.hypot(w, d)/2))
    for e in (0, 2):
        if front == 'both' or e in front: wall(*ed[e], z+.4, fl, 'apt', style)
    for e in (1, 3):
        a, b = ed[e]; rect(FA, a, b, H-11.2, H, fac('gable', num))
        for zb in np.arange(H-11.2, z+.6, -11.2): h = min(11.2, zb-z-.4); gable(a, b, zb-h, zb, num, h)
    quad(CO, [(*p, H) for p in q]); boxm(WH, c, t, w*.12, d*.35, H, H+4.5); boxm(WH, lerp(q[0], c, .5), t, 3, 3, H, H+4); return H
def gable(a, b, z0, z1, num, h):                          # plain painted wall: colour band left, window strip right
    f = 1.6/16; g = 13./16; rect(FA, a, lerp(a, b, f), z0, z1, fac('gable', num, False, .3, 1.3, 5., 5.5)); rect(FA, lerp(a, b, f), lerp(a, b, g), z0, z1, fac('gable', num, False, 12.6, 13.0, 4.2, 4.5)); rect(FA, lerp(a, b, g), b, z0, z1, fac('gable', num, False, 13, 16, 0, h))
def tower2(c, t, w, d, z0, h, layer='', crown=True, faces=(0, 1, 2, 3)):
    q = foot(c, t, w, d)
    if not clear(q, 24, 'tower2 (skipped)'): return
    [farwall(q[i], q[(i+1) % 4], z0, z0+h, layer) for i in faces]; quad(DK, [(*p, z0+h) for p in q], layer=layer and layer+'d')
    if crown and h > 70: boxm(NS, c, t, .5, .5, z0+h, z0+h+1.2, uv=st('red'), layer=layer)
def side(i, sg, lat): return (P[int(i) % N]+LN[int(i) % N]*sg*lat)[:2]
def row(i0, i1, sg, kind, front=20.8):
    """fill one side of the road with buildings between two samples"""
    s = i0*DS; end = i1*DS; k = 0
    while s < end-14:
        w = float(r.choice([16, 16, 32, 32, 48])); f = kind(k, w, sg); w, d, set_, fl, rw, sty, kw = f; 
        if s+w > end: w = 16.; d = min(d, 20); fl = min(fl, 9)
        if s+w > end: break
        i = int((s+w/2)/DS); c = side(i, sg, front+set_+d/2); bld(c, T[i % N], w-.6, d, P[i % N, 2]+.04, fl, rw, sty, 0 if sg > 0 else 2, **kw); s += w+(r.choice([.4, .4, 5.]) if w < 40 else 7.); k += 1
def avenue(k, w, sg):
    q = r.random(); seq = list(r.permutation(6))
    if w >= 32 and q < .45: return w, 26., u(3, 7), int(u(16, 34)), 'glass', int(r.integers(2)), dict(lobby=True)
    if w >= 32 and q < .75: return w, 22., 1.5, int(u(9, 15)), 'comm', int(r.integers(2)), dict(seq=seq, signs=1)
    if q < .55: return w, 18., 0., int(u(5, 9)), 'comm', int(r.integers(2)), dict(seq=seq, signs=2)
    if q < .8: return w, 16., .4, int(u(4, 6)), 'offi', 1, dict(seq=seq, signs=2)
    return w, 18., .6, int(u(11, 19)), 'offi', 0, dict(seq=seq, signs=1)
def boulevard(k, w, sg):
    if w < 32: return 32., 24., 5., int(u(9, 14)), 'comm', 0, dict(seq=(3, 5, 1))
    return (w, 28., 7., int(u(14, 22)), 'glass', int(r.integers(2)), dict(lobby=True)) if k % 2 else (w, 26., 6., int(u(9, 13)), 'comm', 0, dict(lobby=True))
def build(TZ, keepout, INFO):
    z = lambda x, y: float(TZ(x, y)[0])
    # Teheran-ro: both sides, from the south-west corner to the south-east corner
    row(2212-N, 536, 1, avenue); row(2208-N, 540, -1, avenue)
    row(648, 694, -1, avenue); row(648, 684, 1, avenue)
    # corner closers seen at the end of the straights
    e = np.array([-1., 0]); 
    for (x, y), w, d, fl, rw, sty, ang in (((806, -434), 44, 30, 26, 'glass', 0, 90), ((772, -512), 40, 28, 30, 'glass', 1, 60), ((802, -372), 32, 24, 17, 'comm', 1, 104)):
        t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); bld((x, y), t, w, d, 11.1, fl, rw, sty, 2, lobby=True)
    a, b = foot((806, -434), (0, 1.), 44, 30)[2:4]; o = np.array([-1., 0]); rect(NS, a+o*.4+[0, -10], b+o*.4+[0, 10], 26, 46, st('led1')); add_light(786, -434, 30, 1.4, 22)
    for (x, y), w, d, fl, rw, sty, ang in (((-806, -470), 46, 26, 24, 'glass', 1, 90), ((-770, -512), 40, 26, 16, 'comm', 0, 130)): t = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]); bld((x, y), t, w, d, 10.9, fl, rw, sty, 0, lobby=True)
    # second rows of towers behind the avenue
    for x in np.arange(-640, 720, 58):
        for sg, y0_ in ((1, -335), (-1, -528)):
            if r.random() < .82: h = u(70, 175); tower2((x+u(-14, 14), y0_+u(-12, 12)), (1, 0), u(24, 42), u(22, 32), 10, h, faces=(1, 2, 3, 0))
    # boulevard to the palace
    row(900, 1046, 1, boulevard, 22.); row(896, 1040, -1, boulevard, 22.)
    for x, y, w, h in ((640, 520, 34, 62), (700, 470, 30, 88), (690, 585, 44, 40), (770, 540, 32, 74), (850, 480, 36, 110), (640, 430, 40, 48), (790, 640, 46, 36), (900, 600, 34, 66)):      # blocks east of the palace corner
        if tree.query((x, y))[0] > 70: tower2((x, y), (math.cos(x), math.sin(x)), w, 22, z(x, y)-2, h)
    # apartments: north bank beside the river road, south-west approach, river front of the south bank
    for k, (x, y, w, fl) in enumerate(((-505, 206, 58, 17), (-590, 214, 62, 20), (-672, 218, 58, 22), (-545, 268, 60, 23), (-640, 276, 62, 25), (-790, 230, 60, 24), (-800, 165, 54, 18), (-815, 95, 48, 15))): slab((x, y), (1, .02), w, z(x, y), fl, 0 if k % 2 else 1, (k % 2)+(0 if k % 2 else 2))
    for k, i in enumerate((2056, 2078, 2100)):
        for sg in (1, -1): c = side(i, sg, 22+29); slab(c, LN[i, :2], 56, 10.7, [19, 23, 21, 24, 18, 22][k*2+(sg > 0)], int(sg > 0), [0, 1, 0][k] if sg < 0 else [2, 3, 2][k])
    for sg in (1, -1): c = side(2122, sg, 22+(26 if sg > 0 else 29)); 
    for k, x in enumerate(np.arange(-590, 540, 74)):
        if -470 < x < -375 or abs(x-60) < 30: continue
        slab((x+u(-5, 5), -226+u(-4, 4)), (1, 0), 60, 10.7, int(u(15, 34)), int(k//4) % 2, (k % 2)+2*(int(k//4) % 2), front=(2,))
    # 63-storey golden slab: flared base, sheer shaft
    x, y = -424, -238; gz = 10.7; uv = lambda y0_, h, w: (0, (FAC['gold'][0]+.02)/64, w/256, (FAC['gold'][0]+3.55)/64); INFO['gold'] = (x, y)
    for zz in range(0, 63, 4):
        h = 4*3.95; q0, q1 = [foot((x, y), (1, 0), 50+22*math.exp(-s_/26), 24+15*math.exp(-s_/26)) for s_ in (zz*3.95, zz*3.95+h)]
        for i in range(4):
            j = (i+1) % 4; w = math.dist(q0[i], q0[j]); o = u(0, .7); a = uv(0, 0, w); quad(FA, [(*q0[i], gz+zz*3.95), (*q0[j], gz+zz*3.95), (*q1[j], gz+zz*3.95+h), (*q1[i], gz+zz*3.95+h)], [(o, a[1]), (o+a[2], a[1]), (o+a[2], a[3]), (o, a[3])])
    q = foot((x, y), (1, 0), 50, 24); quad(DK, [(*p, gz+256*.987) for p in q]); boxm(NS, (x, y), (1, 0), 20, 8, gz+252, gz+256, uv=st('amber')); keepout.append((x, y, 45))
    # far skyline: tiled window boxes in a few big chunks
    for k in range(170):
        s_ = [0, 0, 1, 2][k % 4]; x = u(-3300, 3300); y = {0: -u(620, 1900), 1: -u(1200, 2600), 2: u(240, 900)}[s_]
        if s_ == 2 and -760 < x < 800: x = math.copysign(u(820, 3000), x)
        if s_ != 2 and abs(x) > 820 and r.random() < .5: y = -u(190, 700)
        if river(np.array([x]), np.array([y]))[0] < 50 or tree.query((x, y))[0] < 150: continue
        zz = float(natural(np.array([x]), np.array([y]))[0]); w = u(24, 60); h = u(35, 95) if r.random() < .7 else u(100, 230); tower2((x, y), (math.cos(k), math.sin(k)), w, u(18, 34), zz-3, h, f"F_{int(x > 0)}{int(y > 0)}")
    keepout += KEEPOUT; INFO['buildings'] = len(FOOT); print('buildings', len(FOOT), 'keepouts', len(keepout))
