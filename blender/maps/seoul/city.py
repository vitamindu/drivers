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
KEEPOUT = []; FOOT = []; RES = []                         # RES: plots kept free for landmarks (quads)
def overlap(p, q):                                        # separating axes of two convex quads
    for a in (p, q):
        for i in range(4):
            e = a[(i+1) % 4]-a[i]; n = np.array([-e[1], e[0]]); u_, v_ = p@n, q@n
            if u_.max() <= v_.min() or v_.max() <= u_.min(): return False
    return True
def fits(q, m, gap=.0):
    q = np.array(q); c = q.mean(0); g = c+(q-c)*(1+gap/np.linalg.norm(q-c, axis=1)[:, None])
    pts_ = [lerp(q[i], q[(i+1) % 4], k/8) for i in range(4) for k in range(8)]
    if tree.query(pts_)[0].min() < m or river(*np.array(pts_).T).min() < 6: return False
    return not any(np.hypot(*(c-f.mean(0))) < 120 and overlap(g, f) for f in [f for f, _ in FOOT]+RES)

def bld(c, t, w, d, z, fl, row, style, front, seq=(0, 1, 2), lobby=False, signs=0, faces='fs', sideshop=False, top=True, back=False):
    """box building centred on c, w along t; front = 0 (right of t) or 2 (left of t)"""
    t = np.asarray(t[:2], float)/np.linalg.norm(t[:2]); q = foot(c, t, w, d); ed = [(q[i], q[(i+1) % 4]) for i in range(4)]; o = np.array([t[1], -t[0]])*(1 if front == 0 else -1); clear(q, EDGE+5.5, 'building'); FOOT.append((np.array(q), fl)); KEEPOUT.append((float(c[0]), float(c[1]), math.hypot(w, d)/2)); gh = 6. if lobby else 5.; fh = FAC[row][3]; H = z+gh+fl*fh
    a, b = ed[front]; boxm(CO, c, t, w/2+.1, d/2+.1, z-2.5, z+.06, top=False); shops(a, b, z, (6, 7) if lobby else seq, gh, 1.6 if lobby else .9, .6 if lobby else .8); wall(a, b, z+gh, fl, row, style)
    for e in (1, 3):
        a, b = ed[e]
        if sideshop: shops(a, b, z, seq[::-1], gh)
        else: rect(FA, a, b, z, z+gh, fac('comm', style*2+1, False, 0, 16, 0, 3.5), sky=[.6, .6, .85, .85])
        wall(a, b, z+gh, fl, row, style)
    if back: a, b = ed[(front+2) % 4]; shops(a, b, z, (6, 7) if lobby else seq[::-1], gh, .9, .7); wall(a, b, z+gh, fl, row, style)
    else: farwall(*ed[(front+2) % 4], z, H)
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
    t = np.asarray(t[:2], float)/np.linalg.norm(t[:2]); q = foot(c, t, w, d); ed = [(q[i], q[(i+1) % 4]) for i in range(4)]; boxm(CO, c, t, w/2+.2, d/2+.2, z-4, z+.4, top=False); H = z+.4+fl*2.8; clear(q, EDGE+5.5, 'building'); FOOT.append((np.array(q), fl)); KEEPOUT.append((float(c[0]), float(c[1]), math.hypot(w, d)/2))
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
    if not clear(q, EDGE+7, 'tower2 (skipped)'): return
    [farwall(q[i], q[(i+1) % 4], z0, z0+h, layer) for i in faces]; quad(DK, [(*p, z0+h) for p in q], layer=layer and layer+'d')
    if crown and h > 70: boxm(NS, c, t, .5, .5, z0+h, z0+h+1.2, uv=st('red'), layer=layer)
def side(i, sg, lat): return (P[int(i) % N]+LN[int(i) % N]*sg*lat)[:2]
def base(TZ, q): z = TZ(*np.array([*q, np.mean(q, 0)]).T); return float(np.nanmax(z))+.04
def row(TZ, i0, i1, sg, kind, front=FRONT):
    """fill one side of the road with buildings between two samples; every footprint is tested against road, plots and neighbours"""
    s = i0*DS; end = i1*DS; k = 0
    while s < end-10:
        w = float(r.choice([16, 16, 32, 32, 48])); w, d, set_, fl, rw, sty, kw = kind(k, w, sg); done = False
        for w_, d_ in ((w, d), (32., min(d, 20.)), (16., min(d, 18.)), (16., 13.)):
            if w_ > w: continue
            i = int((s+w_/2)/DS) % N; c = side(i, sg, front+set_+d_/2); q = foot(c, T[i], w_-.6, d_)
            if not fits(q, front+min(set_, 1)-1.3, .15): continue
            if w_ < 32: kw = {**kw, 'lobby': False, 'seq': kw.get('seq', (0, 3, 5))}; fl = min(fl, 9)
            bk = side(i, sg, front+set_+d_+24); bld(c, T[i], w_-.6, d_, base(TZ, q), fl, rw, sty, 0 if sg > 0 else 2, back=tree.query(bk)[0] < 34, **kw); s += w_+(r.choice([.4, .4, 5.]) if w_ < 40 else 6.); k += 1; done = True; break
        if not done: s += 5
def closer(TZ, i, w, d, fl, rw, sty, far=170, **kw):
    """building straight ahead of sample i, facing the driver, as near as the corner allows"""
    t = T[i % N, :2]/np.linalg.norm(T[i % N, :2]); n = np.array([-t[1], t[0]])
    for a in np.arange(40, far, 3.):
        c = P[i % N, :2]+t*(a+d/2); q = foot(c, n, w, d)
        if tree.query(c-t*(d/2+12))[0] > 14 and fits(q, FRONT-.5, .3): bld(c, n, w, d, base(TZ, q), fl, rw, sty, 2, **kw); return c, t, foot(c, n, w, d)
    print('no room for the building ahead of', i)
def avenue(k, w, sg):
    q = r.random(); seq = list(r.permutation(6))
    if w >= 32 and q < .45: return w, 26., u(1, 5), int(u(16, 34)), 'glass', int(r.integers(2)), dict(lobby=True) if r.random() < .3 else dict(seq=seq, signs=1)
    if w >= 32 and q < .75: return w, 22., 1.5, int(u(9, 15)), 'comm', int(r.integers(2)), dict(seq=seq, signs=1)
    if q < .55: return w, 18., 0., int(u(5, 9)), 'comm', int(r.integers(2)), dict(seq=seq, signs=2)
    if q < .8: return w, 16., .4, int(u(4, 6)), 'offi', 1, dict(seq=seq, signs=2)
    return w, 18., .6, int(u(11, 19)), 'offi', 0, dict(seq=seq, signs=1)
def boulevard(k, w, sg):
    if w < 32: return 32., 24., 5., int(u(9, 14)), 'comm', 0, dict(seq=(3, 5, 1))
    return (w, 28., 7., int(u(14, 22)), 'glass', int(r.integers(2)), dict(lobby=True)) if k % 2 else (w, 26., 6., int(u(9, 13)), 'comm', 0, dict(seq=(5, 1, 3), signs=1))
def build(TZ, keepout, INFO):
    z = lambda x, y: float(TZ(x, y)[0])
    gt = np.array([GDIR[1], -GDIR[0]]); RES.extend(np.array(q) for q in (foot(GATE-GDIR*20, gt, 100, 78), foot(HALLP, (.25, -.97), 130, 150), foot((330, 432), (1, .2), 80, 30), foot(GOLD, (1, 0), 84, 52), foot(TOWER, (1, 0), 60, 60)))
    # ends of the straights: something tall and lit where the driver looks before the corner
    m = closer(TZ, 112, 40, 26, 24, 'glass', 0, lobby=True)
    if m: c, t, q = m; a, b = q[2], q[3]; rect(NS, lerp(a, b, .25)-t*.4, lerp(a, b, .75)-t*.4, 26, 46, st('led1')); add_light(*(c-t*30), 30, 1.4, 22)
    closer(TZ, 180, 30, 20, 12, 'comm', 1, seq=(5, 1, 0), signs=2); closer(TZ, 278, 36, 24, 21, 'glass', 1, lobby=True); closer(TZ, 400, 40, 26, 30, 'glass', 0, lobby=True); closer(TZ, 522, 32, 20, 15, 'comm', 0, seq=(2, 4, 0), signs=2)
    closer(TZ, 925, 32, 22, 13, 'comm', 0, seq=(3, 5, 1), signs=1); closer(TZ, IX['ap2']-50, 34, 22, 17, 'offi', 0, seq=(2, 0, 4), signs=2)
    # Gangnam: neon on both sides from the last hairpin to the ramp of the rainbow bridge
    for sg in (1, -1): row(TZ, IX['ap2']+8, N+br[0]-26, sg, avenue)
    # boulevard, palace road
    for sg in (1, -1): row(TZ, br[1]+22, IX['kwa']+36 if sg > 0 else IX['kwa']-6, sg, boulevard, FRONT+1)
    # apartment blocks: hairpin by the river, both banks, hill foot
    k = 0
    for x, y, w, fl, yaw in ((-392,-222,46,19,0), (-500,-225,54,23,1.45), (-492,-300,54,21,1.5), (-530,-400,58,24,1.5), (-470,-452,56,20,.25), (-392,-470,52,18,0), (-560,-160,54,26,.2), (-590,-250,58,28,1.4), (-610,-350,58,25,1.5), (-600,-460,58,27,.4), (-520,-540,58,29,.1), (-420,-548,58,23,0), (-330,-228,40,17,1.4), (-240,-300,50,18,0), (-250,-345,40,14,0),
        (-330,212,54,16,.1), (-396,214,58,20,.1), (-466,206,58,22,.12), (-540,190,58,19,.15), (-370,268,58,23,.1), (-440,270,60,25,.1), (-515,262,60,24,.1), (-590,250,58,21,.1), (-360,330,54,22,1.4), (-420,340,58,20,.1), (-500,335,60,26,.1), (-640,190,54,18,.1), (-590,320,60,23,.1)):
        t = (math.cos(yaw), math.sin(yaw)); q = foot((x, y), t, w, 13)
        if fits(q, FRONT+3, 6): slab((x, y), t, w, base(TZ, q)-.4, fl, k % 2, (k//2) % 2+2*(k % 2)); k += 1
    for x in np.arange(-250, 660, 72):                     # river front of the south bank
        q = foot((x, -212), (1, 0), 58, 13)
        if fits(q, FRONT+3, 5): slab((x, -212), (1, 0), 58, 10.7, int(u(15, 32)), int(k//3) % 2, (k % 2)+2*(int(k//3) % 2)); k += 1
    print('apartment slabs', k)
    # towers behind the first row
    n_ = 0
    for _ in range(1500):
        if n_ >= 46: break
        S_ = r.random() < .8; x, y = (u(-600, 640), u(-760, -190)) if S_ else (u(110, 640), u(130, 420)); w, d = u(24, 40), u(22, 32); q = foot((x, y), (1, 0), w, d); dd = tree.query((x, y))[0]
        if dd > 215 or not fits(q, 58 if S_ else 48, 9): continue
        h = u(70, 178) if S_ else u(32, 78); tower2((x, y), (1, 0), w, d, z(x, y)-2, h); FOOT.append((np.array(q), int(h/4))); KEEPOUT.append((x, y, math.hypot(w, d)/2)); n_ += 1
    print('second row towers', n_)
    # 63-storey golden slab: flared base, sheer shaft
    x, y = GOLD; gz = 10.7; uv = lambda y0_, h, w: (0, (FAC['gold'][0]+.02)/64, w/256, (FAC['gold'][0]+3.55)/64); INFO['gold'] = (x, y); gf = np.array([math.cos(.12), math.sin(.12)])
    for zz in range(0, 63, 4):
        h = 4*3.95; q0, q1 = [foot((x, y), gf, 50+22*math.exp(-s_/26), 24+15*math.exp(-s_/26)) for s_ in (zz*3.95, zz*3.95+h)]
        for i in range(4):
            j = (i+1) % 4; w = math.dist(q0[i], q0[j]); o = u(0, .7); a = uv(0, 0, w); quad(FA, [(*q0[i], gz+zz*3.95), (*q0[j], gz+zz*3.95), (*q1[j], gz+zz*3.95+h), (*q1[i], gz+zz*3.95+h)], [(o, a[1]), (o+a[2], a[1]), (o+a[2], a[3]), (o, a[3])])
    q = foot((x, y), gf, 50, 24); quad(DK, [(*p, gz+256*.987) for p in q]); boxm(NS, (x, y), gf, 20, 8, gz+252, gz+256, uv=st('amber')); keepout.append((x, y, 45))
    # far skyline: tiled window boxes in a few big chunks
    for k in range(170):
        s_ = [0, 0, 1, 2][k % 4]; x = u(-3300, 3300); y = {0: -u(620, 1900), 1: -u(1200, 2600), 2: u(240, 900)}[s_]
        if s_ == 2 and -760 < x < 800: x = math.copysign(u(820, 3000), x)
        if s_ != 2 and abs(x) > 820 and r.random() < .5: y = -u(190, 700)
        if river(np.array([x]), np.array([y]))[0] < 50 or tree.query((x, y))[0] < 150: continue
        zz = float(natural(np.array([x]), np.array([y]))[0]); w = u(24, 60); h = u(35, 95) if r.random() < .7 else u(100, 230); tower2((x, y), (math.cos(k), math.sin(k)), w, u(18, 34), zz-3, h, f"F_{int(x > 0)}{int(y > 0)}")
    keepout += KEEPOUT; INFO['buildings'] = len(FOOT); print('buildings', len(FOOT), 'keepouts', len(keepout))
