"""London: static world. Pavements and lawns, road, underpass, bridges, barriers, river walls; city.py adds buildings and landmarks.
track.json is written in three.js axes (x, z, -y)."""
from kit import *
from collections import defaultdict
from scipy.spatial import Delaunay
reset(); rng = np.random.default_rng(7); QUICK = os.environ.get('QUICK')
M = {k: mat(k, c) for k, c in dict(Road=(.05,.05,.05), Concrete=(.4,.38,.34), Steel=(.5,.5,.5), Curb=(.7,.7,.7), TunnelWall=(.4,.38,.34), Lamp=(1,.8,.5)).items()}
MATS = dict(stone=tmat('Stone', 'stone'), brick=tmat('Brick', 'brick'), mark=tmat('Mark', 'mark'), street=tmat('Street', 'street', False, .45, True), Paving=tmat('Paving', 'paving'), Lawn=tmat('Lawn', 'lawn', True, .95), Concrete=M['Concrete'])
ALL = []
def grid_obj(name, V, F, m, col, uv, smooth=True):
    o = mesh_obj(name, V, F, [m], smooth=smooth); me = o.data; li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(V), 4), np.float32); c[:, :col.shape[1]] = col; a.data.foreach_set('color', c.ravel()); me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel()); ALL.append(o); return o
# ------------------------------------------------------------------ ground level near the road
OI = np.where(~(BRI | BRI2))[0]; opent = cKDTree(P[OI][:, :2]); PAVE = .10; EDGE = HALF+1.3      # EDGE: where the road slab ends and the pavement begins
def gz(x, y):
    x = np.asarray(x, float); sh = x.shape; x = x.ravel(); y = np.asarray(y, float).ravel(); d, k = opent.query(np.stack([x, y], 1)); i = OI[k]; la = latof(x, y, i); near = P[i, 2]+bank[i]*np.clip(la, -EDGE, EDGE)+PAVE; w = sm(HALF+32, HALF+9, d); return (near*w+(1-w)*street(x, y)).reshape(sh)
def inpoly(x, y, q):
    q = np.asarray(q, float); c = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)): c ^= ((ay > y) != (by > y)) & (x < (bx-ax)*(y-ay)/(by-ay+1e-12)+ax)
    return c
I_ = near_i; g_ = HALF+6
def off(p, q, l, st=3): i0, i1 = I_(*p), I_(*q); return [tuple((P[i % N]+LN[i % N]*l)[:2]) for i in range(i0, i1+(N if i1 < i0 else 0), st)]
LAWNS = dict(park=off((-610, 235), (-608, 470), g_)+[(-945, 512), (-945, 200), (-650, 190)], yard=[(-716, 164), (-716, 183), (-436, 183), (-436, 164)], circus=off((-606, 470), (-400, 582), -g_)+off((-606, 470), (-400, 582), -g_-22)[::-1],
    castle=off((318, 238), (510, 190), -g_)+[(497, 104), (292, 104)], towerhill=[(194, 104), (286, 104), (290, 176), (240, 196), (194, 196)], hairpin=off((168, 282), (266, 270), -g_), gardens=off((4, 121), (66, 120), g_)+[(66, 190), (4, 190)],
    potters=off((TBX, -120), (345, -200), -g_)+[(345, -106), (494, -106)], wheel=off((40, -215), (-160, -215), g_)+[(-136, -262), (16, -262)], bend=off((-258, -225), (CBX, -135), -g_)+[(CBX+24, -106), (-200, -106), (-200, -215)],
    quay=off((-246, 205), (-175, 122), -g_)+[(-196, 104), (-372, 104), (-372, 185)], corner=off((-236, 185), (-165, 122), g_)+[(-150, 186)], yard1=[(112, 462), (112, 538), (196, 538), (196, 462)], square=[(-486, 330), (-486, 356), (-388, 366), (-374, 330)])
print('N', N, 'length', N*DS, 'tunnel', tu, 'bridges', br, br2, flush=True)
# ------------------------------------------------------------------ ground surface: one Delaunay sheet with rows along the road
pts, zs = [], []
def put(q, z): pts.extend(np.asarray(q, float)[:, :2]); zs.extend(np.broadcast_to(z, len(q)))
Rw = np.arange(0, N-1, 2)
for l in [0]+[s*q for q in (9, EDGE-.15, EDGE+.05, HALF+5, HALF+9.5, HALF+16.5, HALF+26.5) for s in (1, -1)]:
    i = Rw if abs(l) < HALF+8.5 else Rw[::2]; i = i[~(BRI | BRI2)[i]]; q = P[i, :2]+LN[i, :2]*l; k = (tree.query(q)[0] > abs(l)-.4) & (wet(*q.T) < -.4); i, q = i[k], q[k]; road = P[i, 2]+bank[i]*np.clip(l, -EDGE, EDGE)-.6; put(q, road if abs(l) < EDGE else gz(*q.T))
for x in np.r_[np.arange(-1200, 1000, 8), np.arange(-4200, -1200, 100), np.arange(1000, 4200, 100)]:
    for y, s in ((float(nbank(x)), 1), (float(sbank(x)), -1)):
        put([(x, y+s*.05)], gz(x, y+s*.05)-(.8 if tree.query([x, y])[0] < EDGE+.2 else 0)); put([(x, y-s*.5)], -5.)
for q in LAWNS.values():
    q = np.array(q); q2 = np.roll(q, -1, 0)
    for a, b in zip(q, q2):
        L = math.dist(a, b); n = max(1, round(L/6)); t = (b-a)/L; w = np.array([-t[1], t[0]])*.12; c = a+(b-a)*np.linspace(0, 1, n, endpoint=False)[:, None]
        c = c[tree.query(c)[0] > HALF+3]
        for e in (w, -w): put(c+e, gz(*(c+e).T))
def add(s, lo, hi, box, seed):
    X, Y = np.meshgrid(np.arange(box[0], box[1], s), np.arange(box[2], box[3], s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; q = np.stack([X.ravel(), Y.ravel()], 1)+np.random.default_rng(seed).uniform(-.2, .2, (X.size, 2))*s; d = tree.query(q)[0]; w = wet(*q.T); q = q[(d > lo) & (d <= hi) & ((w < -s*.3) | (w > 2))]; q = q[cKDTree(np.array(pts)).query(q)[0] > s*.6]; put(q, np.where(wet(*q.T) > 0, -5, gz(*q.T)))
add(12, HALF+3, 80, (-1200, 1000, -500, 900), 1); add(34, 65, 330, (-1300, 1100, -700, 1000), 2); add(170, 260, 3800, (-4200, 4200, -3600, 3600), 3)
pts, zs = np.array(pts), np.array(zs, float); _, k = np.unique(np.round(pts, 2), axis=0, return_index=True); pts, zs = pts[k], zs[k]; F = Delaunay(pts).simplices; A, B, C = [np.c_[pts, zs][F[:, i]] for i in range(3)]; fn = np.cross(B-A, C-A); F[fn[:, 2] < 0] = F[fn[:, 2] < 0][:, ::-1]
di, ii = tree.query(pts); la = np.abs(latof(pts[:, 0], pts[:, 1], ii)); core = (la < EDGE) & (di < EDGE); cen = pts[F].mean(1); keep = (zs[F].max(1) > -4) & ~((zs[F].min(1) < -4) & (np.ptp(zs[F], 1) > 2) & (tree.query(cen)[0] < 200))
low = zs[F].min(1); inroad = core[F].all(1); keep &= ~inroad                       # the road covers it
ls = np.zeros(len(F), bool); 
for q in LAWNS.values(): ls |= inpoly(cen[:, 0], cen[:, 1], q)
GROUND = (pts, zs, F, keep, cen, ls)
# ------------------------------------------------------------------ buildings first: they fill the occlusion raster
B = Builder(); import city; city.build(B, gz, inpoly, LAWNS)
print('buildings', sum(len(d['F']) for d in B.d.values()), flush=True)
RSV = sunvis(P[:, 0], P[:, 1], P[:, 2]+.6); RSV[TUN] = 0; dT = np.minimum(np.abs(idx-tu[0]), np.abs(idx-tu[1])); SKY = np.where(TUN, .06+.7*np.clip(1-dT/14, 0, 1)**1.6, 1.)
road_sv = {l: np.where(TUN, 0, sunvis(P[:, 0]+LN[:, 0]*l, P[:, 1]+LN[:, 1]*l, P[:, 2]+.5)) for l in (-VERGE, -8.5, 0, 8.5, VERGE)}; RL = np.stack([road_sv[l] for l in sorted(road_sv)], 1)
def rsv(i, l): return float(np.interp(l, sorted(road_sv), RL[i % N]))
gsv = sunvis(pts[:, 0], pts[:, 1], zs+.4); occ = gaussian_filter(np.where(OCC > -40, 1., 0), 3); gsk = np.clip(1.05-.75*map_coordinates(occ, [(pts[:, 0]-x0)/CELL, (pts[:, 1]-y0)/CELL], order=1, mode='constant'), .45, 1)
bcover = map_coordinates(np.where(OCC > -40, 1., 0), [(cen[:, 0]-x0)/CELL, (cen[:, 1]-y0)/CELL], order=0, mode='constant') > .5; bcover &= (map_coordinates(np.where(OCC > -40, 1., 0), [(pts[:, 0]-x0)/CELL, (pts[:, 1]-y0)/CELL], order=0, mode='constant') > .5)[F].all(1); fcen = tree.query(cen)[0] > 330
tag = np.where(fcen, 999, tree.query(cen)[1]//CHUNK)
for t_ in np.unique(tag):
    for m, s in (('Paving', False), ('Lawn', True)):
        f = F[keep & (tag == t_) & (ls == s) & ~(bcover & (tree.query(cen)[0] > HALF+12))]
        if len(f): u, inv = np.unique(f, return_inverse=True); grid_obj(f"{'F' if t_ == 999 else 'T'}_{m}_{t_}", np.c_[pts, zs][u], inv.reshape(-1, 3), MATS[m], np.stack([gsv[u], gsk[u], np.ones(len(u))], 1), pts[u]/(4 if m == 'Paving' else 10.))
print('ground tris', keep.sum(), flush=True)
# ------------------------------------------------------------------ track-following geometry
def extrude(name, prof, m, lo, hi, seglen=110, step=1, smooth=True, uv=None, sky=None):
    """prof: [(lateral, height)] swept from sample lo to hi; uv(k, i) optional"""
    n = len(prof); d = np.r_[0, np.cumsum([math.dist(prof[i], prof[i+1]) for i in range(n-1)])]
    for a in range(lo, hi, seglen):
        b = min(hi, a+seglen); V, U_, C, F_ = [], [], [], []
        for r, i in enumerate(list(range(a, b, step))+[b]):
            for k, (l, z) in enumerate(prof):
                V.append(at(i, l, z)); U_.append((d[k], i*DS) if uv is None else uv(k, i)); C.append((rsv(i, l), SKY[i % N] if sky is None else sky, 1.))
                if r and k < n-1: j = r*n+k; F_.append((j-n, j-n+1, j+1, j))
        o = grid_obj(name, V, F_, m, np.array(C), U_, smooth)
prof = [(-VERGE, -.10), (-HALF-.2, -.015), (-HALF+.3, 0), (-8.5, 0), (0, 0), (8.5, 0), (HALF-.3, 0), (HALF+.2, -.015), (VERGE, -.10)]
for a in range(0, N, 110):
    b = min(N, a+110); V, U_, C, F_ = [], [], [], []; n = len(prof)
    for r, i in enumerate([i for i in range(a, b+1) if i in (a, b) or i % 2 == 0 or np.abs(K[np.arange(i-3, i+4) % N]).max() > 1/160]):      # 4 m steps where the road is nearly straight
        for k, (l, z) in enumerate(prof):
            V.append(at(i, l, z)); U_.append((l, i*DS)); C.append((rsv(i, l), SKY[i % N], abs(float(K[i % N]))*40))
            if r and k < n-1: j = r*n+k; F_.append((j-n, j-n+1, j+1, j)[::-1])
    for k, (l, z) in enumerate(prof): V.append(at(b, l, z-.015)+T[b % N]*.6); U_.append((l, b*DS+.6)); C.append(C[-n]); j = (len(V)-1); k < n-1 and F_.append((j-n, j-n+1, j+1, j)[::-1])      # tongue under the next piece: no light through the seam
    grid_obj('Road', V, F_, M['Road'], np.array(C), U_)
# barriers: a low granite kerb wall with spear railings; the river side of the embankment is a solid granite parapet
bnd = lambda band, f0, f1: (lambda v: (v[0]+(v[1]-v[0])*f0, v[0]+(v[1]-v[0])*f1))(BANDS[band.split('.')[0]][band.split('.')[1]])
def strip(m, sg, prof, vs, lo, hi, step, ulen, sky=1.):
    """prof [(lat, h)] with v per point; both sides of the track via sg, u = metres / ulen"""
    for a in range(lo, hi, step):
        b = min(hi, a+step)
        for (l0, h0), (l1, h1), v0, v1 in zip(prof, prof[1:], vs, vs[1:]):
            q = [at(a, sg*l0, h0), at(b, sg*l0, h0), at(b, sg*l1, h1), at(a, sg*l1, h1)]; ua, ub = a*DS/ulen, b*DS/ulen; sv = [rsv(a, sg*W_IN), rsv(b, sg*W_IN)]*2; sv[2], sv[3] = sv[1], sv[0]; B.quad(m, q, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], sky, None)
gv = bnd('mark.granite', .02, .98); vg = lambda *h: [gv[0]+(gv[1]-gv[0])*x/3 for x in h]
stp = np.where(np.abs(K) > 1/160, 2, 4); emb = (I_(-172, 122), I_(108, 119)); WET = [((emb[0]), N, -1), (0, emb[1], -1)]
def spans(sg):                                              # everything except the tunnel, the bridges and the embankment parapet
    m = ~(TUN | BRI | BRI2); 
    if sg < 0: m &= ~((idx >= emb[0]) | (idx <= emb[1]))
    return runs(m)
for sg in (1, -1):
    for a, b in spans(sg):
        i = a
        while i < b:
            st = int(stp[i]); j = min(i+st, b); strip('mark', sg, [(W_IN, -.15), (W_IN, .42), (W_IN+.30, .42), (W_IN+.34, .02)], vg(1.8, 2.37, 2.67, 2.99), i, j, st, 32)
            strip('street', sg, [(W_IN+.16, .40), (W_IN+.16, 1.42)], [1.06/16, 2.5/16], i, j, st, 9.6)
            i = j
for lo, hi, sg in WET: strip('mark', sg, [(W_IN+a, h) for a, h in ((0, -.15), (0, .92), (-.06, .95), (-.06, 1.10), (.82, 1.10), (.82, .92), (.74, .92), (.74, -.3), (1.1, -.5), (1.25, -9))], vg(0, 1.1, 1.15, 1.3, 2.1, 2.3, 2.4, 0, .3, 3), lo, hi, 5, 32)
for sg in (1, -1):                                          # red and white kerbs on the inside of the corners
    for a, b in runs((sg*K > 1/170) & ~TUN & ~BRI & ~BRI2):
        if b-a < 12: continue
        V, F_, C = [], [], []
        for i in range(max(0, a-8), min(N, b+8)):
            k = len(V); c = 1. if i % 2 else 0.
            for j in (i, i+1):
                for l, z in ((HALF-.75,.004),(HALF-.5,.05),(HALF+.1,.075),(HALF+.25,.0)): V.append(at(j, sg*l, z)); C.append((rsv(i, sg*HALF), c, 1))
            F_ += [(k+q_, k+q_+1, k+q_+5, k+q_+4)[::sg] for q_ in range(3)]
        o = grid_obj('Curb', V, F_, M['Curb'], np.array(C), np.zeros((len(V), 2)), False)
        if o.data.polygons[1].normal.z < 0: o.data.flip_normals()
# tunnel: an arched passage under the terrace building (city.terrace), with a rusticated portal at both ends
u0, u1 = tu; R_ = HALF+1.45; RISE = 7.9; arch = [(R_, -.2), (R_, 1.05), (R_, 2.6)]+[(R_*math.cos(a), 2.6+RISE*math.sin(a)) for a in np.linspace(0, math.pi, 25)[1:-1]]+[(-R_, 2.6), (-R_, 1.05), (-R_, -.2)]; LAMP = (9.0, 8.7)
extrude('Tunnel', arch, M['TunnelWall'], u0, u1, 70); tri = lambda a: np.r_[a[:2], 0]/np.linalg.norm(a[:2])
for i, d in ((u0, -1), (u1, 1)):
    t_ = tri(T[i])*d; zt = city.INFO['terrace'][0 if d < 0 else 1]; top = zt[0]-P[i, 2]; wd = city.TW; w = lambda l, z, f: at(i, l, 0)*[1, 1, 0]+[0, 0, P[i, 2]+z]+t_*f; wb = lambda l, z, f: w(l, z+bank[i]*l, f); ring = [(l*1.06, z if z < 2.7 else 2.6+(z-2.6)*1.13) for l, z in arch]; gb = BANDS['mark']['granite']; pb = BANDS['mark']['portland']; n = len(arch)
    for a, b, fa, fb, sk in ((arch, ring, .55, .55, 1), (arch, arch, .55, -.05, .5), (ring, ring, .55, .3, 1)):
        for k in range(n-1): B.quad('mark', [wb(*a[k], fa), wb(*a[k+1], fa), wb(*b[k+1], fb), wb(*b[k], fb)], [((k % 4)/4, pb[0]+.01), ((k % 4+1)/4*.98, pb[0]+.01), ((k % 4+1)/4*.98, pb[0]+.05), ((k % 4)/4, pb[0]+.05)], sk)
    for k in range(n-1):                                   # wall above the ring in vertical slices
        (l0, z0_), (l1, z1_) = ring[k], ring[k+1]; b0, b1 = bank[i]*l0, bank[i]*l1
        if z0_ < 2.55 or z1_ < 2.55 or abs(l0-l1) < 1e-6: continue
        m_ = max(2, math.ceil((top-min(z0_, z1_))/3))
        for e in range(m_): za_, zb_, zc_, zd_ = [zz+(top-zz)*f/m_ for f, zz in ((e, z0_+b0), (e, z1_+b1), (e+1, z1_+b1), (e+1, z0_+b0))]; B.quad('mark', [w(l0, za_, .3), w(l1, zb_, .3), w(l1, zc_, .3), w(l0, zd_, .3)], [((l+40)/32, gb[0]+(gb[1]-gb[0])*np.clip(f, .02, .98)) for l, f in ((l0, 0), (l1, 0), (l1, 1), (l0, 1))], .95)
    for s_ in (1, -1):
        l0 = R_*1.06; a, b = [w(s_*q, 0, .3)[:2] for q in (l0, wd)]; a, b = (a, b) if s_*d > 0 else (b, a); B.tiled('mark.granite', a, b, P[i, 2]-1.5, P[i, 2]+top, 0, .95)
    a, b = [w(q, 0, .3)[:2] for q in ((wd, -wd) if d < 0 else (-wd, wd))]; a, b = b, a; zz = zt[0]; B.ledge('stone.plain', a, b, zz-.5, .7, .55); m = (a+b)/2; tt = (b-a)/np.linalg.norm(b-a)
    for r_ in zt[1]: zz = B.wall(r_, a, b, zz, None, 0, 1.)
    B.ledge('stone.plain', a, b, zz-.6, .6, .45); city.gablet(B, m-tt*9, m+tt*9, m, zz, 4.6, -t_[:2]*5)
for i in range(u0+3, u1-2, 6):
    for sg in (1, -1): c = at(i, sg*LAMP[0], LAMP[1]); q = [c+tri(T[i])*a*1.3+LN[i]*b*.16 for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; V = [p+[0, 0, z] for z in (-.05, .05) for p in q]; grid_obj('TLamp', V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], M['Lamp'], np.ones((8, 3)), np.zeros((8, 2)), False)
# river walls away from the embankment road, with a parapet
for bk, s in ((nbank, 1), (sbank, -1)):
    xs = np.array(sorted({x for x in np.arange(-1200, 1001, 16.) if min(abs(x-TBX), abs(x-CBX)) > HALF+7} | {c+s_*(HALF+3.2) for c in (TBX, CBX) for s_ in (1, -1)}))
    for a, b in zip(xs, xs[1:]):
        if s > 0 and a > -165 and b < 100: continue
        p, q = np.array([a, float(bk(a))]), np.array([b, float(bk(b))]); za, zb = float(gz(p[0], p[1]+s*1.)), float(gz(q[0], q[1]+s*1.)); vv = vg(.03, 2.97); br_ = min(abs((a+b)/2-TBX), abs((a+b)/2-CBX)) < HALF+3; za, zb = (za-.9, zb-.9) if br_ else (za, zb)      # below the deck where the road crosses
        for k in range(5):
            if max(za, zb)-3*k < -.5: break
            B.quad('mark', [(*p, za-3*k-3), (*q, zb-3*k-3), (*q, zb-3*k), (*p, za-3*k)][::s], [(a/32, vv[0]), (b/32, vv[0]), (b/32, vv[1]), (a/32, vv[1])][::s], (.7, .7, 1, 1))
        if br_: continue
        for o0, o1, h0, h1 in ((0, 0, 0, 1.), (0, .45, 1., 1.), (.45, .45, 1., -.1)): B.quad('mark', [(p[0], p[1]+s*o0, za+h0), (q[0], q[1]+s*o0, zb+h0), (q[0], q[1]+s*o1, zb+h1), (p[0], p[1]+s*o1, za+h1)][::s], [(a/32, vv[0]), (b/32, vv[0]), (b/32, vv[0]+.03), (a/32, vv[0]+.03)][::s], 1.)
city.bridges(B, extrude, M, gz)
# ------------------------------------------------------------------ merge, export
ALL += B.flush(MATS); grp = defaultdict(list); tris = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons)
for o in ALL:
    n = o.name.split('.')[0]; m = o.data.materials[0].name
    if n[:2] in ('F_', 'T_') or n == 'Road': grp[(n[:2], o.name)].append(o); continue
    v = np.mean([tuple(x.co) for x in list(o.data.vertices)[:: max(1, len(o.data.vertices)//8)]], 0); grp[(m, tree.query(v[:2])[1]//CHUNK if m not in ('Stone', 'Brick', 'Mark', 'Street') else o.name)].append(o)
KEEP = []
for (m, b), os_ in grp.items():
    o = join(os_, f'{m}_{b}') if len(os_) > 1 else os_[0]; KEEP.append(o)
from collections import Counter
tc = Counter(); [tc.update({o.data.materials[0].name: tris(o)}) for o in KEEP]; print('meshes', len(KEEP), 'tris', sum(tc.values()), dict(tc), flush=True)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in KEEP]
for im in bpy.data.images: im.file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'world.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=int(os.environ.get('TQ', 78)))
print('bytes', os.path.getsize(os.path.join(RAW, 'world.glb')), flush=True); k = keep; np.savez(os.path.join(RAW, 'terrain.npz'), pts=pts, z=zs); json.dump({q: [[float(a), float(b)] for a, b in v] for q, v in LAWNS.items()} | {'keepout': city.KEEP, 'info': city.INFO}, open(os.path.join(RAW, 'city.json'), 'w')); np.save(os.path.join(RAW, 'occ.npy'), OCC)
r3 = lambda a, n=3: [round(float(v), n) for v in a]; chev = [[int(i), -sg] for sg in (1, -1) for a, b in runs((sg*K > 1/140) & ~TUN & ~BRI) for i in range(a, b, 9)]
json.dump(dict(name='런던', ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), tunnel=[int(v) for v in (u0, u1)], bridge=[int(v) for v in br], chevrons=chev, kinds=['plane', 'lime', 'shrub'], tunLamp=list(LAMP), garage=round(float(S[I_(CBX, -10)]), 1),
    env=dict(time='day', sun=[1, .89, .70], sunI=8.), sunDir=r3([math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL), -math.sin(SUN_AZ)*math.cos(SUN_EL)], 5)), open(os.path.join(ASSETS, 'track.json'), 'w'), separators=(',', ':'))
