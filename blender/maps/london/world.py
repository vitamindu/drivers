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
OI = np.where(~(TUN | CUT | BRI | BRI2))[0]; opent = cKDTree(P[OI][:, :2]); PAVE = .10
def gz(x, y):
    x = np.asarray(x, float); sh = x.shape; x = x.ravel(); y = np.asarray(y, float).ravel(); d, k = opent.query(np.stack([x, y], 1)); i = OI[k]; la = latof(x, y, i); near = P[i, 2]+bank[i]*np.clip(la, -12.8, 12.8)+PAVE; w = sm(62, 24, d); return (near*w+(1-w)*street(x, y)).reshape(sh)
def inpoly(x, y, q):
    q = np.asarray(q, float); c = np.zeros(np.shape(x), bool)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)): c ^= ((ay > y) != (by > y)) & (x < (bx-ax)*(y-ay)/(by-ay+1e-12)+ax)
    return c
off = lambda i0, i1, l, st=3: [tuple((P[i % N]+LN[i % N]*l)[:2]) for i in range(i0, i1, st)]
I_ = near_i; iP0, iP1 = I_(-668, 252), I_(-852, 425)
LAWNS = dict(park=off(iP0, iP1, 17.5)+[(-1010, 470), (-1010, 215), (-760, 215)], castle=off(I_(352, 134), I_(600, 268), -17.5)+[(632, 240), (632, 104), (372, 104)], yard=[(-700, 178), (-712, 212), (-960, 212), (-960, 178)], gardens=off(I_(-190, 105), I_(-72, 101), 19.5, 4)+[(-72, 178), (-190, 178)], potters=off(I_(638, -170), I_(470, -230), -17.5)+[(470, -108), (634, -108)], bank=off(I_(230, -153), I_(120, -160), 18)+[(120, -240), (230, -240)],
    circus=off(1690, 1800, -17.5)+off(1690, 1800, -36)[::-1], corner=off(2160, 2222, 17.5)+[(-384, 160), (-436, 175)], quay=off(2146, 2212, -17.5)+[(-425, 104), (-590, 104), (-590, 168), (-500, 168)], bend=off(1306, 1394, -17.5)+[(-616, -108), (-545, -108)], yard1=[(-440, 638), (-412, 638), (-412, 668), (-440, 668)], yard2=[(-440, 584), (-412, 584), (-412, 614), (-440, 614)])
print('N', N, 'length', N*DS, 'tunnel', tu, 'bridges', br, br2, 'cut', RAMP, flush=True)
# ------------------------------------------------------------------ ground surface: one Delaunay sheet with rows along the road
pts, zs = [], []
def put(q, z): pts.extend(np.asarray(q, float)[:, :2]); zs.extend(np.broadcast_to(z, len(q)))
STOPS = sorted({tu[0]-1, tu[0], tu[1], tu[1]+1, RAMP[0]-1, RAMP[0]}); rows = sorted(set(range(0, N-1, 2))-{s+d for s in STOPS for d in (-1, 1)} | set(STOPS)); Rw = np.array(rows)
for l in (0, 8, -8, 12.65, -12.65, 12.85, -12.85, 16.5, -16.5, 21, -21, 28, -28, 38, -38):
    i = Rw if abs(l) < 20 else Rw[::2]; i = i[~(BRI | BRI2)[i]]; l_ = np.where(CUT[i] & (12.6 < abs(l) < 12.9), np.sign(l)*(13.02 if abs(l) < 12.8 else 13.3), l); q = P[i, :2]+LN[i, :2]*l_[:, None]; k = (tree.query(q)[0] > np.abs(l_)-.4) & (wet(*q.T) < -.4); i, q = i[k], q[k]; road = P[i, 2]+bank[i]*np.clip(l, -13, 13)-.6
    put(q, np.where(TUN[i], street(*q.T), np.where(CUT[i], road if abs(l) < 12.8 else street(*q.T), road if abs(l) < 12.8 else gz(*q.T))))
for x in np.r_[np.arange(-1200, 1000, 8), np.arange(-4200, -1200, 100), np.arange(1000, 4200, 100)]:
    for y, s in ((float(nbank(x)), 1), (float(sbank(x)), -1)):
        if any(abs(x-c) < 13 for c in (652, -640)) and False: continue
        put([(x, y+s*.05)], gz(x, y+s*.05)-(.8 if tree.query([x, y])[0] < 13 else 0)); put([(x, y-s*.5)], -5.)
for q in LAWNS.values():
    q = np.array(q); q2 = np.roll(q, -1, 0)
    for a, b in zip(q, q2):
        L = math.dist(a, b); n = max(1, round(L/6)); t = (b-a)/L; w = np.array([-t[1], t[0]])*.12; c = a+(b-a)*np.linspace(0, 1, n, endpoint=False)[:, None]
        c = c[tree.query(c)[0] > 14]
        for e in (w, -w): put(c+e, gz(*(c+e).T))
def add(s, lo, hi, box, seed):
    X, Y = np.meshgrid(np.arange(box[0], box[1], s), np.arange(box[2], box[3], s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; q = np.stack([X.ravel(), Y.ravel()], 1)+np.random.default_rng(seed).uniform(-.2, .2, (X.size, 2))*s; d = tree.query(q)[0]; w = wet(*q.T); q = q[(d > lo) & (d <= hi) & ((w < -s*.3) | (w > 2))]; q = q[cKDTree(np.array(pts)).query(q)[0] > s*.6]; put(q, np.where(wet(*q.T) > 0, -5, gz(*q.T)))
add(12, 14, 75, (-1200, 1000, -500, 900), 1); add(34, 60, 330, (-1300, 1100, -700, 1000), 2); add(170, 260, 3800, (-4200, 4200, -3600, 3600), 3)
pts, zs = np.array(pts), np.array(zs, float); _, k = np.unique(np.round(pts, 2), axis=0, return_index=True); pts, zs = pts[k], zs[k]; F = Delaunay(pts).simplices; A, B, C = [np.c_[pts, zs][F[:, i]] for i in range(3)]; fn = np.cross(B-A, C-A); F[fn[:, 2] < 0] = F[fn[:, 2] < 0][:, ::-1]
di, ii = tree.query(pts); la = np.abs(latof(pts[:, 0], pts[:, 1], ii)); core = (la < 12.8) & (di < 12.8); hole = (core & TUN[ii])[F].any(1) & (core & ~TUN[ii])[F].any(1); cen = pts[F].mean(1); keep = (zs[F].max(1) > -4) & ~hole & ~((zs[F].min(1) < -4) & (np.ptp(zs[F], 1) > 2) & (tree.query(cen)[0] < 200))
low = zs[F].min(1); inroad = core[F].all(1) & ~TUN[ii][F].any(1); keep &= ~inroad                       # the road covers it
ls = np.zeros(len(F), bool); 
for q in LAWNS.values(): ls |= inpoly(cen[:, 0], cen[:, 1], q)
GROUND = (pts, zs, F, keep, cen, ls)
# ------------------------------------------------------------------ buildings first: they fill the occlusion raster
B = Builder(); import city; city.build(B, gz, inpoly, LAWNS)
print('buildings', sum(len(d['F']) for d in B.d.values()), flush=True)
RSV = sunvis(P[:, 0], P[:, 1], P[:, 2]+.6); RSV[TUN] = 0; dT = np.minimum(np.abs(idx-tu[0]), np.abs(idx-tu[1])); SKY = np.where(TUN, .06+.7*np.clip(1-dT/14, 0, 1)**1.6, np.where(CUT, np.clip(1-(idx-RAMP[0])/(tu[0]-RAMP[0])*.35, .6, 1), 1.))
road_sv = {l: np.where(TUN, 0, sunvis(P[:, 0]+LN[:, 0]*l, P[:, 1]+LN[:, 1]*l, P[:, 2]+.5)) for l in (-13.6, -5.6, 0, 5.6, 13.6)}; RL = np.stack([road_sv[l] for l in sorted(road_sv)], 1)
def rsv(i, l): return float(np.interp(l, sorted(road_sv), RL[i % N]))
gsv = sunvis(pts[:, 0], pts[:, 1], zs+.4); occ = gaussian_filter(np.where(OCC > -40, 1., 0), 3); gsk = np.clip(1.05-.75*map_coordinates(occ, [(pts[:, 0]-x0)/CELL, (pts[:, 1]-y0)/CELL], order=1, mode='constant'), .45, 1)
bcover = map_coordinates(np.where(OCC > -40, 1., 0), [(cen[:, 0]-x0)/CELL, (cen[:, 1]-y0)/CELL], order=0, mode='constant') > .5; bcover &= (map_coordinates(np.where(OCC > -40, 1., 0), [(pts[:, 0]-x0)/CELL, (pts[:, 1]-y0)/CELL], order=0, mode='constant') > .5)[F].all(1); fcen = tree.query(cen)[0] > 330
tag = np.where(fcen, 999, tree.query(cen)[1]//CHUNK)
for t_ in np.unique(tag):
    for m, s in (('Paving', False), ('Lawn', True)):
        f = F[keep & (tag == t_) & (ls == s) & ~(bcover & (tree.query(cen)[0] > 24) & ~TUN[tree.query(cen)[1]])]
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
prof = [(-13.6,-.10),(-11.7,-.015),(-11.2,0),(-5.6,.0),(0,.0),(5.6,.0),(11.2,0),(11.7,-.015),(13.6,-.10)]
for a in range(0, N, 110):
    b = min(N, a+110); V, U_, C, F_ = [], [], [], []; n = len(prof)
    for r, i in enumerate(range(a, b+1)):
        for k, (l, z) in enumerate(prof):
            V.append(at(i, l, z)); U_.append((l, i*DS)); C.append((rsv(i, l), SKY[i % N], abs(float(K[i % N]))*40))
            if r and k < n-1: j = r*n+k; F_.append((j-n, j-n+1, j+1, j)[::-1])
    grid_obj('Road', V, F_, M['Road'], np.array(C), U_)
# barriers: a low granite kerb wall with spear railings; the river side of the embankment is a solid granite parapet
bnd = lambda band, f0, f1: (lambda v: (v[0]+(v[1]-v[0])*f0, v[0]+(v[1]-v[0])*f1))(BANDS[band.split('.')[0]][band.split('.')[1]])
def strip(m, sg, prof, vs, lo, hi, step, ulen, sky=1.):
    """prof [(lat, h)] with v per point; both sides of the track via sg, u = metres / ulen"""
    for a in range(lo, hi, step):
        b = min(hi, a+step)
        for (l0, h0), (l1, h1), v0, v1 in zip(prof, prof[1:], vs, vs[1:]):
            q = [at(a, sg*l0, h0), at(b, sg*l0, h0), at(b, sg*l1, h1), at(a, sg*l1, h1)]; ua, ub = a*DS/ulen, b*DS/ulen; sv = [rsv(a, sg*12.5), rsv(b, sg*12.5)]*2; sv[2], sv[3] = sv[1], sv[0]; B.quad(m, q, [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], sky, None)
gv = bnd('mark.granite', .02, .98); vg = lambda *h: [gv[0]+(gv[1]-gv[0])*x/3 for x in h]
stp = np.where(np.abs(K) > 1/160, 2, 4); emb = (I_(-398, 118)-15, I_(316, 121)); WET = [((emb[0]), N, -1), (0, emb[1], -1)]
def spans(sg):                                              # everything except the tunnel, the bridges and the embankment parapet
    m = ~(TUN | BRI | BRI2); 
    if sg < 0: m &= ~((idx >= emb[0]) | (idx <= emb[1]))
    return runs(m)
for sg in (1, -1):
    for a, b in spans(sg):
        i = a
        while i < b:
            st = int(stp[i]); j = min(i+st, b); strip('mark', sg, [(12.5, -.15), (12.5, .42), (12.80, .42), (12.84, .02)], vg(1.8, 2.37, 2.67, 2.99), i, j, st, 32)
            if not CUT[i]: strip('street', sg, [(12.66, .40), (12.66, 1.42)], [1.06/16, 2.5/16], i, j, st, 9.6)
            i = j
for lo, hi, sg in WET: strip('mark', sg, [(12.5, -.15), (12.5, .92), (12.44, .95), (12.44, 1.10), (13.32, 1.10), (13.32, .92), (13.24, .92), (13.24, -.3), (13.6, -.5), (13.75, -9)], vg(0, 1.1, 1.15, 1.3, 2.1, 2.3, 2.4, 0, .3, 3), lo, hi, 5, 32)
for sg in (1, -1):                                          # red and white kerbs on the inside of the corners
    for a, b in runs((sg*K > 1/170) & ~TUN & ~BRI & ~BRI2):
        if b-a < 12: continue
        V, F_, C = [], [], []
        for i in range(max(0, a-8), min(N, b+8)):
            k = len(V); c = 1. if i % 2 else 0.
            for j in (i, i+1):
                for l, z in ((10.75,.004),(11.0,.05),(11.6,.075),(11.75,.0)): V.append(at(j, sg*l, z)); C.append((rsv(i, sg*11), c, 1))
            F_ += [(k+q_, k+q_+1, k+q_+5, k+q_+4)[::sg] for q_ in range(3)]
        o = grid_obj('Curb', V, F_, M['Curb'], np.array(C), np.zeros((len(V), 2)), False)
        if o.data.polygons[1].normal.z < 0: o.data.flip_normals()
# retaining walls of the cutting, coursed granite, with a balustrade at street level
for sg in (1, -1):
    for a in range(RAMP[0], tu[0], 3):
        b = min(a+3, tu[0]); q0, q1 = at(a, sg*12.95, 0), at(b, sg*12.95, 0); t0, t1 = [float(street(*(q+LN[j]*sg*.9)[:2])) for q, j in ((q0, a), (q1, b))]; g0, g1 = q0[2]-.4, q1[2]-.4; k = 0
        while k == 0 or t0-k*3 > g0 or t1-k*3 > g1:
            vv = vg(.03, 2.97); B.quad('mark', [(*q0[:2], t0-3*k-3), (*q1[:2], t1-3*k-3), (*q1[:2], t1-3*k), (*q0[:2], t0-3*k)][::sg], [(a*DS/32, vv[0]), (b*DS/32, vv[0]), (b*DS/32, vv[1]), (a*DS/32, vv[1])][::sg], (.6, .6, .9, .9)); k += 1
        for l0, l1, z0_, z1_ in ((12.85, 12.85, -.3, 0.), (12.85, 13.5, 0., .0), (13.05, 13.05, .0, 1.0), (13.05, 13.45, 1.0, 1.0)):
            q = [(*at(j, sg*l, 0)[:2], t+z) for j, t, l, z in ((a, t0, l0, z0_), (b, t1, l0, z0_), (b, t1, l1, z1_), (a, t0, l1, z1_))]; vv = BANDS['stone']['noble']; e = vv[0]+(vv[1]-vv[0])*np.array([0, .21]); B.quad('stone', q[::sg], [(a*DS/32, e[0]), (b*DS/32, e[0]), (b*DS/32, e[1]), (a*DS/32, e[1])][::sg], 1.)
# tunnel
u0, u1 = tu[0]-1, tu[1]+1; R_ = 12.95; arch = [(R_, -.2), (R_, 1.05), (R_, 2.6)]+[(R_*math.cos(a), 2.6+5.4*math.sin(a)) for a in np.linspace(0, math.pi, 21)[1:-1]]+[(-R_, 2.6), (-R_, 1.05), (-R_, -.2)]
extrude('Tunnel', arch, M['TunnelWall'], u0, u1, 70); tri = lambda a: np.r_[a[:2], 0]/np.linalg.norm(a[:2])
for i, d, wd in ((u0, -1, 13.2), (u1, 1, 22)):               # granite portal: ring of voussoirs, wall, cornice and balustrade
    t_ = tri(T[i])*d; top = TOP-P[i, 2]+.3; w = lambda l, z, f: at(i, l, 0)*[1, 1, 0]+[0, 0, P[i, 2]+z]+t_*f; ring = [(l*1.075, z if z < 2.7 else 2.6+(z-2.6)*1.15) for l, z in arch]; gb = BANDS['mark']['granite']; pb = BANDS['mark']['portland']
    uvg = lambda l, z: ((l+40)/32, gb[0]+(gb[1]-gb[0])*((z/3) % 1.0001)); n = len(arch); V = lambda pr, f: [w(l, z, f) for l, z in pr]
    for a, b, fa, fb, sk in ((arch, ring, .55, .55, 1), (arch, arch, .55, -.05, .5), (ring, ring, .55, .3, 1)):
        for k in range(n-1): B.quad('mark', [w(*a[k], fa), w(*a[k+1], fa), w(*b[k+1], fb), w(*b[k], fb)], [((k % 4)/4, pb[0]+.01), ((k % 4+1)/4*.98, pb[0]+.01), ((k % 4+1)/4*.98, pb[0]+.05), ((k % 4)/4, pb[0]+.05)], sk)
    outl = [(math.copysign(wd, l) if z < 2.7 else l*wd/R_, z if z < 2.7 else top) for l, z in ring]      # wall sheet in vertical slices
    for k in range(n-1):
        (l0, z0_), (l1, z1_) = ring[k], ring[k+1]
        if z0_ < 2.7 and z1_ < 2.7:
            s_ = math.copysign(1, l0); q = [(s_*13.6, z0_), (s_*wd, z0_), (s_*wd, z1_), (s_*13.6, z1_)]
            if abs(z1_-z0_) < .01 or wd < 13.7: continue
            B.quad('mark', [w(*p, .3) for p in q], [uvg(p[0], min(p[1], 2.9) if p[1] > 0 else 0) for p in q], .9)
        else: z2 = max(z0_, 2.6), max(z1_, 2.6); q = [(l0, z2[0]), (l1, z2[1]), (l1, top), (l0, top)]; B.quad('mark', [w(*p, .3) for p in q], [((p[0]+40)/32, gb[0]+(gb[1]-gb[0])*np.clip(p[1]/11.5, 0, 1)) for p in q], .95)
    if wd > 14:
        for s_ in (1, -1): q = [(s_*13.9, 2.6), (s_*wd, 2.6), (s_*wd, top), (s_*13.9, top)]; B.quad('mark', [w(*p, .3) for p in q], [((p[0]+40)/32, gb[0]+(gb[1]-gb[0])*np.clip(p[1]/11.5, 0, 1)) for p in q], .95)
    e = BANDS['stone']['noble']; e = e[0]+(e[1]-e[0])*np.array([0, .21])
    for (f0, h0), (f1, h1), v0, v1 in (((.3, 0), (.7, .12), e[1]*.99, e[1]), ((.7, .12), (.7, .5), pb[0]+.01, pb[0]+.02), ((.7, .5), (.1, .5), pb[0]+.01, pb[0]+.02), ((.25, .5), (.25, 1.5), e[0], e[1]), ((.25, 1.5), (-.3, 1.5), e[1]*.995, e[1])): B.quad('stone' if v1 < 1 and (h1 == 1.5) else 'mark', [w(-wd, top+h0, f0), w(wd, top+h0, f0), w(wd, top+h1, f1), w(-wd, top+h1, f1)], [(0, v0), (2*wd/32, v0), (2*wd/32, v1), (0, v1)], 1.)
for i in range(u0+3, u1-2, 6):
    for sg in (1, -1): c = at(i, sg*6.4, 7.0); q = [c+tri(T[i])*a*1.3+LN[i]*b*.16 for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; V = [p+[0, 0, z] for z in (-.05, .05) for p in q]; grid_obj('TLamp', V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], M['Lamp'], np.ones((8, 3)), np.zeros((8, 2)), False)
# river walls away from the embankment road, with a parapet
for bk, s in ((nbank, 1), (sbank, -1)):
    xs = np.arange(-1200, 1001, 16.)
    for a, b in zip(xs, xs[1:]):
        if s > 0 and a > -402 and b < 322: continue
        p, q = np.array([a, float(bk(a))]), np.array([b, float(bk(b))]); za, zb = float(gz(p[0], p[1]+s*1.)), float(gz(q[0], q[1]+s*1.)); vv = vg(.03, 2.97); br_ = min(abs((a+b)/2-652), abs((a+b)/2+640)) < 14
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
r3 = lambda a, n=3: [round(float(v), n) for v in a]; chev = [[int(i), -sg] for sg in (1, -1) for a, b in runs((sg*K > 1/125) & ~TUN & ~BRI) for i in range(a, b, 9)]
json.dump(dict(name='런던', ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), tunnel=[int(v) for v in (u0, u1)], bridge=[int(v) for v in br], chevrons=chev, kinds=['plane', 'lime', 'shrub'], garage=round(float(S[I_(-640, -10)]), 1),
    env=dict(time='day', sun=[1, .89, .70], sunI=8.), sunDir=r3([math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL), -math.sin(SUN_AZ)*math.cos(SUN_EL)], 5)), open(os.path.join(ASSETS, 'track.json'), 'w'), separators=(',', ':'))
