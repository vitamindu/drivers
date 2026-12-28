"""Seoul: static world. Terrain, road, sidewalks, bridges, tunnel, barriers, then city.py and landmarks.py; writes world.glb, track.json, scatter.bin.
COLOR_0 = (sunVis, skyVis, data, baked lamp light)."""
from layout import *
import json
from collections import defaultdict
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
from batch import *
rng = np.random.default_rng(7); H, FH = fields(); AO = np.clip(1-(gaussian_filter(H, 5)-H)*.045, .35, 1.); FAO = np.clip(1-(gaussian_filter(FH, 2)-FH)*.012, .4, 1)
# ------------------------------------------------------------------ terrain: one Delaunay surface, rows aligned to the road
pts = []; zs = []; LATS = ((EDGE+.05, -.16), (EDGE+1.6, None), (EDGE+4.4, None), (WALK+.9, None), (EDGE+16.5, None), (EDGE+36, None))
def road_row(i, step):
    for l, dz in [(0, -.7), (10, -.7), (-10, -.7)]+[(sg*l, dz) for l, dz in LATS for sg in (1, -1)]:
        if abs(l) > WALK+2 and step % 2: continue
        if URB[1 if l > 0 else -1][i] and EDGE+1 < abs(l) < WALK+.5: continue
        p = P[i]+LN[i]*l; d = tree.query(p[:2])[0]
        if d < abs(l)-.4: continue
        pts.append(p[:2]); zs.append(P[i, 2]+bank[i]*BC(l)+dz if dz is not None and not (TUN[i] or BRI[i]) else np.nan)
STOPS = {q+o for a, b in (tu, br, br2) for q in ((a-1, a, b, b+1)) for o in (0,)}
for n_, i in enumerate(sorted(set(range(0, N-1, 3)) - {s+d for s in STOPS for d in (-2, -1, 1, 2)} | STOPS)): road_row(i, n_)
def hexgrid(a, b, c, d, s, seed):
    r = np.random.default_rng(seed); X, Y = np.meshgrid(np.arange(a, b, s), np.arange(c, d, s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; return np.stack([X.ravel(), Y.ravel()], 1)+r.uniform(-.27, .27, (X.size, 2))*s
def urbmask(q):
    d, i = tree.query(q); la = latof(q[:, 0], q[:, 1], i); return np.where(la > 0, URB[1][i], URB[-1][i]) & (d < WALK+1.5)
def add(q, s, lo, hi, cond=None):
    d = tree.query(q)[0]; k = (d > lo) & (d <= hi) & ((np.abs(q[:, 0]) < 5400) & (np.abs(q[:, 1]) < 5400)) & ~urbmask(q)
    if cond is not None: k &= cond(q[:, 0], q[:, 1], d)
    q = q[k]; k = cKDTree(np.array(pts)).query(q)[0] > s*.62; q = q[k]; pts.extend(q); zs.extend([np.nan]*len(q))
flat = lambda x, y, d: FLAT[tree.query(np.stack([x, y], 1))[1]]
hilly = lambda x, y, d: (x > -520) & (x < 170) & (y > 60) & (y < 760)
add(hexgrid(-560, 560, -720, 480, 19, 8), 19, WALK+7, 66, flat)
add(hexgrid(-420, 200, 80, 760, 8, 1), 8, WALK+3, 105, lambda x, y, d: hilly(x, y, d) & (d < 80) & ~flat(x, y, d))
add(hexgrid(-900, 900, -200, 170, 9, 2), 9, EDGE+.4, 400, lambda x, y, d: (np.abs(river(x, y)-1) < 12))
add(hexgrid(-900, 900, -260, 170, 16, 9), 16, WALK+3, 500, lambda x, y, d: river(x, y) < 75)
add(hexgrid(-620, 300, 60, 860, 15, 3), 15, 60, 330, hilly)
add(hexgrid(-1300, 1300, -1000, 1100, 60, 4), 60, 50, 700)
add(hexgrid(-2400, 2600, -1900, 1500, 120, 5), 120, 500, 2200)
add(hexgrid(-700, 1900, 1900, 3400, 46, 8), 46, 500, 5000, lambda x, y, d: natural(x, y) > 190)      # crest of the granite massif over the palace
add(hexgrid(-1500, 2700, 1200, 4300, 95, 6), 95, 500, 5000)
add(hexgrid(-5400, 5400, -5400, 5400, 230, 7), 230, 1700, 9000)
pts = np.array(pts); zs = np.array(zs); m = np.isnan(zs); r_ = tree.query(pts[m])[0]; zs[m] = np.where(r_ < 420, ground(*pts[m].T), natural(*pts[m].T))
DT = Delaunay(pts); F = DT.simplices; surf = LinearNDInterpolator(DT, zs)
def TZ(x, y): return surf(np.stack([np.asarray(x, float).ravel(), np.asarray(y, float).ravel()], 1))
A, B, C = [np.c_[pts, zs][F[:, i]] for i in range(3)]; fn = np.cross(B-A, C-A); fl = fn[:, 2] < 0; F[fl] = F[fl][:, ::-1]; fn[fl] *= -1
di, ii = tree.query(pts); la = np.abs(latof(pts[:, 0], pts[:, 1], ii)); core = (la < EDGE+.2) & (di < EDGE+.2); inT, outT = core & TUN[ii], core & ~TUN[ii]; hole = inT[F].any(1) & outT[F].any(1) & core[F].all(1)
cen = pts[F].mean(1); paved = np.zeros(len(F), bool); dc, ic = tree.query(cen); lc = latof(cen[:, 0], cen[:, 1], ic); uc = np.where(lc > 0, URB[1][ic], URB[-1][ic]); paved = uc & (dc < WALK+.2) & ~np.roll(BRI, 6)[ic] & ~np.roll(BRI, -6)[ic]      # hidden under the pavement
block = FLAT[ic] & (dc >= WALK+.2) & (dc < 60) & (zs[F].min(1) > P[ic, 2]-1.6) & ~BRI[ic]                    # city blocks are paved
keep = (zs[F].max(1) > -4) & ~hole & ~paved & ~block; vn = np.zeros((len(pts), 3)); [np.add.at(vn, F[:, k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True)
tsv = sunvis(pts[:, 0], pts[:, 1], zs); nb = (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1); tao = np.where(nb, smp(AO, *pts.T), map_coordinates(FAO, [(pts[:, 0]-fx[0])/FC, (pts[:, 1]-fx[0])/FC], order=1, mode='nearest'))
tcol = np.stack([tsv, tao, np.where(TUN[ii] & (di < EDGE+20), 0, np.clip(1-(di-EDGE)/9, 0, 1)), 0*tsv], -1); TERR = (pts, zs, F, keep, vn, tcol, dc, cen)
for b in np.unique(ic[block]//BLK):
    f = F[block & (ic//BLK == b)]; u, inv = np.unique(f, return_inverse=True); mesh('Block', np.c_[pts, zs][u], inv.reshape(-1, 3), M('Paving'), tsv[u], np.maximum(tao[u], .8), pts[u]*.25, True, up=True)
# ------------------------------------------------------------------ track-following geometry
RSV = sunvis(P[:, 0], P[:, 1], P[:, 2]+.6); RSV[TUN] = 0
TK = np.clip(1-np.array([min(abs(i-tu[0]), abs(i-tu[1])) for i in idx])/14, 0, 1); SKY = np.where(TUN, .06+.7*TK**1.6, 1.)
def extrude(name, prof, m, lo, hi, step=1, smooth=True, sky=1., uvs=1., lampk=1., seglen=110):
    """prof [(lateral, height)] swept over the samples lo..hi; vectorised"""
    n = len(prof); pr = np.array(prof, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]
    for a in range(lo, hi, seglen):
        b = min(hi, a+seglen); R = np.array(list(range(a, b, step))+[b]); i = R % N; V = P[i][:, None]+LN[i][:, None]*pr[None, :, :1]; V[..., 2] += pr[:, 1]+bank[i][:, None]*BC(pr[:, 0])
        U = np.stack([np.broadcast_to(d*uvs, V.shape[:2]), np.broadcast_to((R*DS*uvs)[:, None], V.shape[:2])], -1); k = (np.arange(1, len(R))[:, None]*n+np.arange(n-1)).ravel(); F = np.stack([k-n, k-n+1, k+1, k], 1); mesh(name, V.reshape(-1, 3), F, m, np.repeat(RSV[i], n), np.repeat(SKY[i], n)*sky, U.reshape(-1, 2), smooth, lampk=lampk)
# road surface
_h = [(HALF*q, 0) for q in (.3, .65)]+[(HALF-.3, 0), (HALF+.2, -.015), (EDGE, -.10)]; pr = np.array([(-l, z) for l, z in _h[::-1]]+[(0, 0)]+_h)
for a in range(0, N, 220):
    b = min(N, a+220); R = np.array(sorted(set(range(a, b, 2)) | {b})); i = R % N; n = len(pr); V = P[i][:, None]+LN[i][:, None]*pr[None, :, :1]; V[..., 2] += pr[:, 1]+bank[i][:, None]*BC(pr[:, 0]); U = np.stack([np.broadcast_to(pr[:, 0], V.shape[:2]), np.broadcast_to((R*DS)[:, None], V.shape[:2])], -1); k = (np.arange(1, len(R))[:, None]*n+np.arange(n-1)).ravel()
    F_ = np.stack([k, k+1, k-n+1, k-n], 1); mesh('Road', V.reshape(-1, 3), F_, M('Road'), np.repeat(RSV[i], n), np.repeat(SKY[i], n), U.reshape(-1, 2), True, b=np.repeat(np.abs(K[i])*40, n), up=True, keep=True)
opn = ~(TUN | BRI); u0, u1 = tu[0]-1, tu[1]+1
# sidewalks: kerb, 7 m of pavers, then the paved forecourts up to the building line
for sg in (1, -1):
    for a, b in runs(URB[sg]): f = (lambda q: q[::-1]) if sg > 0 else (lambda q: q); extrude('Walk', f([(sg*l, z) for l, z in ((EDGE-.05, -.3), (EDGE, .06), (EDGE+.8, .07), (EDGE+3.6, .08), (WALK, .07), (WALK+1., .04), (WALK+1.3, -.6))]), M('Paving'), a, min(b, N), 3, False, 1., .25)
# barriers: steel W-beam in the city, concrete with a rail on the river road, hill and ramps
beam = [(-.02,.38),(.07,.45),(.0,.545),(.07,.64),(-.02,.71)]; jersey = [(-.12,.95),(-.13,.42),(-.30,.10),(-.30,-.35)]; posts = []
HARD = np.zeros(N, bool); HARD[br[0]-40:br[0]] = HARD[br[1]:br[1]+30] = True; HARD[IX['nam1']-40:IX['ap1']-10] = True
for sg in (1, -1):
    f = (lambda q: q[::-1]) if sg > 0 else (lambda q: q)
    for a, b in runs(opn & ~HARD):
        extrude('Rail', f([(sg*(HALF+1.05-l), z) for l, z in beam])[::-1], M('Steel'), a, min(b, N), 2)
        posts += [(i, sg) for i in range(a, b, 4)]
    for a, b in runs(opn & HARD): extrude('Jersey', f([(sg*(HALF+1.25+l), z) for l, z in jersey+[(.12, -.35), (.12, .95), (-.12, .95)]][::1]), M('Concrete'), a, min(b, N), 2, False); extrude('Rail', f([(sg*(HALF+1.25+l), z) for l, z in ((-.05, 1.12), (-.05, 1.22), (.05, 1.22), (.05, 1.12))]), M('Steel'), a, min(b, N), 3)
for i, sg in posts: boxm(M('Steel'), at(i, sg*(HALF+1.16), 0), T[i, :2], .05, .05, P[i, 2]-.5, P[i, 2]+.72, top=False)
for sg in (1, -1):                                        # rumble strips on the insides of corners
    for a, b in runs((sg*K > 1/170) & opn):
        if b-a < 12: continue
        a, b = max(0, a-8), min(N, b+8); q = [(HALF-.75,.004),(HALF-.5,.05),(HALF+.1,.075),(HALF+.25,.0)]; V = np.array([at(j, sg*l, z) for i in range(a, b) for j in (i, i+1) for l, z in q]); k = (np.arange(b-a)[:, None]*8+np.arange(3)).ravel(); F_ = np.stack([k, k+1, k+5, k+4], 1); F_ = F_ if sg < 0 else F_[:, ::-1]
        mesh('Curb', V, F_[:, ::-1] if False else F_, M('Curb'), np.ones(len(V)), np.repeat((np.arange(a, b) % 2).astype(float), 8), None, False, up=True)
# ------------------------------------------------------------------ bridges
b0, b1 = br; c0, c1 = br2
for lo, hi in (br, br2):
    for sg in (1, -1):
        f = (lambda q: q[::-1]) if sg > 0 else (lambda q: q); extrude('Parapet', f([(sg*(HALF+1.25+l), z) for l, z in [(-.10,.95),(-.13,.42),(-.30,.10),(-.30,-.3)]+[]]), M('Concrete'), lo, hi, 2, False); extrude('Parapet', f([(sg*(HALF+1.25+l), z) for l, z in [(.9,-.12),(.12,-.12),(.12,.95),(-.10,.95)]]), M('Concrete'), lo, hi, 2, False)
        for z in (1.12, 1.36): extrude('Rail', f([(sg*(HALF+1.25+l), z+o) for l, o in ((-.05, 0), (-.05, .09), (.05, .09), (.05, 0))]), M('Steel'), lo, hi, 4)
    extrude('Deck', [(EDGE+.05,-.12),(EDGE+.05,-1.1),(HALF-3,-1.5),(HALF-5,-3.3),(5-HALF,-3.3),(3-HALF,-1.5),(-EDGE-.05,-1.1),(-EDGE-.05,-.12)], M('Concrete'), lo-1, hi+1, 3, False, .8)
for lo, hi, st in ((b0, b1, 23), (c0, c1, 20)):
    for i in range(lo+8, hi-4, st):
        if river(*P[i, :2]) < 6: boxm(M('Concrete'), P[i], tri(T[i])[:2], 1.6, HALF-4, -8, P[i, 2]-4.4, k=.9); boxm(M('Concrete'), P[i], tri(T[i])[:2], 1.8, HALF-3, P[i, 2]-4.4, P[i, 2]-3.2)
# ------------------------------------------------------------------ tunnel
R_ = HALF+1.45; HV = 5.; arch = [(R_, -.2), (R_, 1.05), (R_, HV)]+[(R_*math.cos(a), HV+5.5*math.sin(a)) for a in np.linspace(0, math.pi, 19)[1:-1]]+[(-R_, HV), (-R_, 1.05), (-R_, -.2)]
extrude('Tunnel', arch, M('TunnelWall'), u0, u1, 2, seglen=70, lampk=0)
for i, d in ((u0, -1), (u1, 1)):                          # headwall with coping and arch ring
    t_ = tri(T[i])*d; w = lambda l, z, f: at(i, l, 0)*[1,1,0]+[0,0,P[i, 2]+z]+t_*f
    W0 = R_+15; _t = [(W0,3.4),(R_+9.5,8.4),(R_+3.8,13.6),(9,14.1)]; top = _t+[(0,14.2)]+[(-l, z) for l, z in _t[::-1]]; inn = arch; ring = [(l*1.06 if abs(l) > 1 else l, z if z <= HV else HV+(z-HV)*1.17) for l, z in arch]
    def band(a, b, fa, fb, want, m='Concrete', scale=1.):
        V = np.array([w(l, z, fa) for l, z in a]+[w(l, z, fb) for l, z in b]); n = len(a); F_ = np.array([(k, k+1, n+k+1, n+k) for k in range(n-1)]); k = n//2; nr = np.cross(V[F_[k, 1]]-V[F_[k, 0]], V[F_[k, 2]]-V[F_[k, 0]])
        if nr@np.asarray(want, float) < 0: F_ = F_[:, ::-1]
        mesh('Portal', V, F_, M(m), np.full(2*n, .5), np.full(2*n, 1. if fb > 0 else .6), np.array([(l*scale, z*scale) for l, z in list(a)+list(b)]), False)
    prj = []
    for l, z in ring:
        a = math.atan2(z-1.2, l); s_ = min([W0/abs(math.cos(a))] if z < 1.3 else [1e9]+[t2 for (l0, z0), (l1, z1) in zip(top, top[1:]) for t2 in [np.linalg.solve([[math.cos(a), l0-l1], [math.sin(a), z0-z1]], [l0, z0-1.2])] if 0 <= t2[1] <= 1 for t2 in [t2[0]]]); prj.append((s_*math.cos(a), 1.2+s_*math.sin(a)) if z > 1.3 else (math.copysign(W0, l), -1.5 if z < 0 else 1.0))
    bk = lambda q: [(l, z+float(bank[i])*max(-EDGE, min(EDGE, l))) for l, z in q]; inn = bk(inn); ring = bk(ring); up_ = (0, 0, 1)
    band(ring, prj, .5, .5, t_); band(inn, ring, .95, .95, t_); band(ring, ring, .95, .5, up_); band(inn, inn, .95, 0, (0, 0, -1))
    cor = [(l, z) for l, z in top]; co2 = [(l, z+.55) for l, z in top]; band(cor, co2, .95, .95, t_); band(co2, co2, .95, -1.2, up_); band(cor, cor, .95, .5, (0, 0, -1)); band(co2, [(l, z-3) for l, z in top], -1.2, -1.2, -t_); add_light(*(w(0, 9, 9)), 1.8, 12.)
for i in range(u0+3, u1-2, 6):
    for sg in (1, -1): c = at(i, sg*9., 8.7); boxm(M('Lamp'), c, tri(T[i])[:2], 1.3, .16, c[2]-.05, c[2]+.05)
# ------------------------------------------------------------------ city + landmarks, then bake the light and merge
keepout = []; INFO = {}
import city, landmarks
city.build(TZ, keepout, INFO); landmarks.build(TZ, keepout, INFO, extrude)
near = dc < 560; tcol[:, 3] = bake(np.c_[pts, zs+.2], np.tile([0, 0, 1.], (len(pts), 1)))*(di < 90)
tag = np.where(~near, 1000+np.floor((cen[:, 0]+5400)/5400)*10+np.floor((cen[:, 1]+5400)/5400), np.floor((cen[:, 0]+1800)/900)*20+np.floor((cen[:, 1]+1300)/780)).astype(int)
for t_ in np.unique(tag[keep]):
    f = F[keep & (tag == t_)]; u, inv = np.unique(f, return_inverse=True); raw_mesh(f"{'F' if t_ >= 1000 else 'T'}_{t_}", np.c_[pts, zs][u], inv.reshape(-1, 3), M('Terrain'), tcol[u], None, vn[u])
print('terrain tris', keep.sum(), 'near', (keep & near).sum())
KEEP = flush(); tot = defaultdict(int)
for o in KEEP: tot[o.data.materials[0].name] += sum(p.loop_total-2 for p in o.data.polygons)
print('meshes', len(KEEP), 'tris', sum(tot.values()), dict(tot)); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in KEEP]
if DRY: sys.exit()
for im in bpy.data.images: im.file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'world.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=int(os.environ.get('Q', 76)))
json.dump(dict(foot=[np.asarray(q, float).tolist() for q, _ in city.FOOT]+[np.asarray(q, float).tolist() for q in city.RES], keepout=[[float(v) for v in k] for k in keepout], info=INFO, lights=[[float(v) for v in l] for l in __import__('layout')._L]), open(os.path.join(RAW, 'landmarks.json'), 'w'), default=float); np.savez(os.path.join(RAW, 'terrain.npz'), pts=pts, z=zs)
r3 = lambda a, n=3: [round(float(v), n) for v in a]
json.dump(dict(name='서울', ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), lamp=r3(np.where(TUN, 0, np.clip(bake(P+[0, 0, .8], np.tile([0, 0, 1.], (N, 1))), 0, 1)), 2), tunLamp=[9.0, 8.7], tunnel=[int(u0), int(u1)], bridge=[int(b0), int(b1)], bridge2=[int(c0), int(c1)],
    kinds=['pine', 'ginkgo', 'zelkova', 'bush', 'grass'], sunDir=r3([math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL), -math.sin(SUN_AZ)*math.cos(SUN_EL)], 5), garage=GARAGE, env=ENV), open(os.path.join(OUT, 'track.json'), 'w'), separators=(',', ':'))
