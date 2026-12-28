"""Los Angeles: static world. Terrain, road, bridge, tunnel, barriers, landmarks and scatter data (layout.py has the centre line and height field).
track.json / scatter are written in three.js axes (x, z, -y)."""
from layout import *
import json
from collections import defaultdict
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
rng = np.random.default_rng(7)
print('length', N*DS, 'min radius', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'tunnel', tu, 'bridge', br)
H, FH = fields(); AO = np.clip(1-(gaussian_filter(H, 5)-H)*.045, .35, 1.); FAO = np.clip(1-(gaussian_filter(FH, 2)-FH)*.012, .4, 1)

reset(); import landmarks
M = {k: mat(k, c) for k, c in dict(Terrain=(.2,.17,.11), Road=(.05,.05,.05), Concrete=(.4,.38,.34), Steel=(.5,.5,.5), Curb=(.7,.7,.7), TunnelWall=(.4,.38,.34), Lamp=(1,.8,.5), White=(.78,.77,.74), Red=(.52,.03,.022), Dark=(.02,.02,.022)).items()}
ALL = []
def grid_obj(name, V, F, m, col=None, uv=None, smooth=True, nrm=None):
    o = mesh_obj(name, V, F, [m], smooth=smooth); me = o.data; li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    if col is not None:
        a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(V), 4), np.float32); c[:, :col.shape[1]] = col; a.data.foreach_set('color', c.ravel()); me.color_attributes.render_color_index = 0; me.color_attributes.active_color_index = 0
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    ALL.append(o); return o
# ------------------------------------------------------------------ terrain: one Delaunay surface, rows aligned to the road, density falling with distance
pts = []; zs = []; LATS = ((EDGE, -.13), (HALF+3.7, -.33), (HALF+5.9, None), (HALF+9, None), (HALF+13, None), (HALF+18.5, None))
def road_row(i, step):
    for l, dz in [(0, -.6), (9, -.6), (-9, -.6)]+[(sg*l, dz) for l, dz in LATS for sg in (1, -1)]:
        if abs(l) > HALF+12.5 and step % 2: continue
        p = P[i]+LN[i]*l; d = tree.query(p[:2])[0]
        if d < abs(l)-.4: continue
        pts.append(p[:2]); zs.append(P[i, 2]+bank[i]*np.clip(l, -EDGE, EDGE)+dz if dz is not None and not (TUN[i] or BRI[i]) else np.nan)
STOPS = {tu[0]-1, tu[0], tu[1], tu[1]+1, br[0]-1, br[0], br[1], br[1]+1}
for n_, i in enumerate(sorted(set(range(0, N-1, 2)) - {s+d for s in STOPS for d in (-1, 1)} | STOPS)): road_row(i, n_)
def hexgrid(a, b, c, d, s, seed):
    r = np.random.default_rng(seed); X, Y = np.meshgrid(np.arange(a, b, s), np.arange(c, d, s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; return np.stack([X.ravel(), Y.ravel()], 1)+r.uniform(-.27, .27, (X.size, 2))*s
def add(q, s, lo, hi, cond=None):
    d = tree.query(q)[0]; k = (d > lo) & (d <= hi) & ((np.abs(q[:, 0]) < 5400) & (np.abs(q[:, 1]) < 5400))
    if cond is not None: k &= cond(q[:, 0], q[:, 1], d)
    q = q[k]; k = cKDTree(np.array(pts)).query(q)[0] > s*.62; q = q[k]; pts.extend(q); zs.extend([np.nan]*len(q))
add(hexgrid(-1080, 980, -580, 480, 6.5, 1), 6.5, 37, 79)
add(hexgrid(-1300, 1300, -760, 700, 8, 2), 8, 60, 420, lambda x, y, d: (np.abs(inland(x, y)) < 26) & ((d < 170) | (x > 100) & (x < 480)))
add(hexgrid(-1300, 1320, -760, 800, 12, 3), 12, 70, 230)
add(hexgrid(-1900, 1800, -1300, 1500, 26, 4), 26, 200, 700)
add(hexgrid(-3300, 3200, -2600, 2900, 58, 5), 58, 600, 1900)
add(hexgrid(-5400, 5400, -5400, 5400, 125, 6), 125, 1700, 9000)
pts = np.array(pts); zs = np.array(zs); m = np.isnan(zs); r_ = tree.query(pts[m])[0]; zs[m] = np.where(r_ < 420, ground(*pts[m].T), natural(*pts[m].T))
DT = Delaunay(pts); F = DT.simplices; surf = LinearNDInterpolator(DT, zs)
def TZ(x, y): return surf(np.stack([np.asarray(x, float).ravel(), np.asarray(y, float).ravel()], 1))
A, B, C = [np.c_[pts, zs][F[:, i]] for i in range(3)]; fn = np.cross(B-A, C-A); fl = fn[:, 2] < 0; F[fl] = F[fl][:, ::-1]; fn[fl] *= -1
di, ii = tree.query(pts); la = np.abs(latof(pts[:, 0], pts[:, 1], ii)); core = (la < EDGE+.2) & (di < EDGE+.2)
inT, outT = core & TUN[ii], core & ~TUN[ii]; hole = inT[F].any(1) & outT[F].any(1) & core[F].all(1)
keep = (zs[F].max(1) > -7) & ~hole; vn = np.zeros((len(pts), 3)); [np.add.at(vn, F[:, k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True)
tsv = sunvis(pts[:, 0], pts[:, 1], zs); near_box = (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1)
tao = np.where(near_box, smp(AO, *pts.T), map_coordinates(FAO, [(pts[:, 0]-fx[0])/FC, (pts[:, 1]-fx[0])/FC], order=1, mode='nearest')); tcol = np.stack([tsv, tao, np.where(TUN[ii] & (di < 34+W_), 0, np.clip(1-(di-EDGE+.6)/9, 0, 1))], -1)
cen = pts[F].mean(1); cz = zs[F].mean(1); wd_ = inland(*cen.T); beach = (beachy(*cen.T) > .5) & (cz < 7.5) & (np.abs(wd_) < 260) & (cen[:, 0] > -2600); dc, ic = tree.query(cen); lc = latof(cen[:, 0], cen[:, 1], ic); beach &= (dc > HALF+8.6) & ~((lc > 0) & (dc < 90)); far_ = tree.query(cen)[0] > 520; tag = np.where(far_, 1000+np.floor((cen[:, 0]+5400)/3600)*10+np.floor((cen[:, 1]+5400)/3600), np.floor((cen[:, 0]+1800)/520)*20+np.floor((cen[:, 1]+1300)/520)).astype(int); tag = np.where(beach, 5000+np.floor((cen[:, 0]+2700)/700).astype(int), tag)
sandm = landmarks.tmat('Sand', 'sand', rough=.95, nrm='sand_n')
for t_ in np.unique(tag[keep]):
    f = F[keep & (tag == t_)]; u, inv = np.unique(f, return_inverse=True); o = grid_obj(f"{'F' if 1000 <= t_ < 5000 else 'T'}_{t_}", np.c_[pts, zs][u], inv.reshape(-1, 3), M['Terrain'] if t_ < 5000 else sandm, tcol[u] if t_ < 5000 else np.c_[tcol[u, :2], np.ones(len(u))], pts[u]/8 if t_ >= 5000 else None); o.data.normals_split_custom_set_from_vertices(vn[u].tolist())
print('terrain tris', keep.sum(), 'near', (keep & ~far_).sum())
# ------------------------------------------------------------------ track-following geometry
RSV = sunvis(P[:, 0], P[:, 1], P[:, 2]+.6); RSV[TUN] = 0
edge = lambda m: gaussian_filter1d(m.astype(float), 1.5, mode='wrap')
TK = np.clip(1-np.array([min(abs(i-tu[0]), abs(i-tu[1])) for i in idx])/14, 0, 1)
SKY = np.where(TUN, .06+.7*TK**1.6, 1.)
def extrude(name, prof, m, lo, hi, closed=False, flip=False, seglen=110, step=1, smooth=True, colf=None):
    """prof: [(lateral, height)], swept from sample lo to hi"""
    n = len(prof); pr = prof if not flip else [(-a, b) for a, b in prof][::-1]
    d = np.r_[0, np.cumsum([math.dist(prof[i], prof[i+1]) for i in range(n-1)])]; d = d if not flip else d[-1]-d[::-1]
    for a in range(lo, hi, seglen):
        b = min(hi, a+seglen); rows = list(range(a, b, step))+[b]; V = []; U = []; C = []; F = []
        for r, i in enumerate(rows):
            for k, (l, z) in enumerate(pr):
                V.append(at(i, l, z)); U.append((d[k], i*DS)); C.append((RSV[i % N], SKY[i % N], 1.) if colf is None else colf(i, l, z))
                if r and k < n-1: j = r*n+k; F.append((j-n, j-n+1, j+1, j))
        grid_obj(name, V, F, m, np.array(C), U, smooth)
rows = np.arange(N+1)
prof = [(-EDGE,-.10),(-HALF,0),(0,.0),(HALF,0),(EDGE,-.10)]
for a in range(0, N, 224):
    b = min(N, a+224); V = []; U = []; C = []; F = []; n = len(prof)
    for r, i in enumerate(range(a, b+1)):
        for k, (l, z) in enumerate(prof):
            V.append(at(i, l, z)); U.append((l, i*DS)); C.append((RSV[i % N], SKY[i % N], abs(float(K[i % N]))*40))
            if r and k < n-1: j = r*n+k; F.append((j-n, j-n+1, j+1, j)[::-1])
    grid_obj('Road', V, F, M['Road'], np.array(C), U)
beam = [(-.02,.38),(.07,.45),(.0,.545),(.07,.64),(-.02,.71)]        # W-beam
jersey = [(-.30,-.25),(-.30,.08),(-.12,.33),(-.075,.86),(.075,.86),(.26,.0)]
posts = []
cut = lambda R: [(max(a, q), min(b, q+440)) for a, b in R for q in range(a//440*440, b, 440) if min(b, q+440)-max(a, q) > 1]      # pieces that can be culled
for sgn in (1, -1):
    lat = np.array([hsample(P[:, 0]+LN[:, 0]*sgn*(HALF+9.5), P[:, 1]+LN[:, 1]*sgn*(HALF+9.5))]).ravel()-P[:, 2]
    wall = gaussian_filter1d((lat > 1.2).astype(float), 14, mode='wrap') > .5; opn = ~(TUN | BRI)
    for a, b in cut(runs(opn & ~wall)):
        extrude('Rail', [(sgn*(W_+12.55)-sgn*l, z) for l, z in (beam if sgn < 0 else beam)][::1 if sgn < 0 else -1], M['Steel'], a, min(b, N), step=2)
        for i in range(a, b, 4): posts.append((i, sgn))
    for a, b in cut(runs(opn & wall)): extrude('Jersey', [(sgn*(W_+12.75)+l, z) for l, z in jersey][::-1], M['Concrete'], a, min(b, N), smooth=False, step=2)
V = []; F = []; C = []
lasts = {p for p, q in zip(posts, posts[1:]) if p[0]//440 != q[0]//440}
for i, sg in posts:                                      # I-beam posts merged
    k = len(V)
    for z in (-.6, .74):
        for u, w in ((-.05,-.04),(.05,-.04),(.05,.04),(-.05,.04)): V.append(at(i, sg*(W_+12.66)+u, z)+T[i]*w); C.append((RSV[i], SKY[i], 1))
    F += [(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7),(k+4,k+5,k+6,k+7)]
    if len(V) > 1800 or (i, sg) == posts[-1] or (i, sg) in lasts: grid_obj('Post', V, F, M['Steel'], np.array(C), smooth=False); V = []; F = []; C = []
# rumble strips on corner insides
for sgn in (1, -1):
    for a, b in runs((sgn*K > 1/170) & ~TUN & ~BRI):
        if b-a < 12: continue
        a, b = max(0, a-8), min(N, b+8)
        V = []; F = []; C = []
        for i in range(a, b):
            k = len(V); c = (1., .0, 0.) if (i % 2) else (0., 1., 0.)
            for j in (i, i+1):
                for l, z in ((10.75,.004),(11.0,.05),(11.6,.075),(11.75,.0)): V.append(at(j, sgn*(W_+l), z)); C.append((RSV[i % N], c[0], 1))
            for q_ in range(3): f = (k+q_, k+q_+1, k+q_+5, k+q_+4); F.append(f if sgn > 0 else f[::-1])
        o = grid_obj('Curb', V, F, M['Curb'], np.array(C), smooth=False); fix = o.data
        if fix.polygons[1].normal.z < 0: fix.flip_normals()
# bridge: viaduct carried by pairs of canted concrete arches that rise beside the road (four spans)
b0, b1 = br
def box(name, c, t, u, hx, hy, z0, z1, m, k=1., sun=1.):
    V = []
    for z, s in ((z0, 1.), (z1, k)):
        for a, b in ((-1,-1),(1,-1),(1,1),(-1,1)): p = np.array(c)+t*a*hx*s+u*b*hy*s; V.append((p[0], p[1], z))
    return grid_obj(name, V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m, np.tile([[sun, 1, 1]], (8, 1)), smooth=False)
tri = lambda a: np.r_[a[:2], 0]/np.linalg.norm(a[:2])
for sgn in (1, -1): extrude('Parapet', [(sgn*(W_+12.75)+l, z) for l, z in [(-.22,-.3),(-.22,.10),(-.10,.30),(-.09,.82),(.12,.82),(.14,-.3)]][::-1], M['Concrete'], b0, b1, smooth=False, step=2)
extrude('Deck', [(EDGE+.1,-.12),(EDGE+.1,-.95),(W_+10.6,-1.7),(-W_-10.6,-1.7),(-EDGE-.1,-.95),(-EDGE-.1,-.12)], M['Concrete'], b0-1, b1+1, smooth=False, step=2)
extrude('Deck', [(EDGE+.1,-.95),(EDGE+.1,-.12),(W_+12.6,-.09)][::-1], M['Concrete'], b0-1, b1+1, smooth=False, step=2); extrude('Deck', [(-W_-12.6,-.09),(-EDGE-.1,-.12),(-EDGE-.1,-.95)][::-1], M['Concrete'], b0-1, b1+1, smooth=False, step=2)
SPAN = np.linspace(b0+3, b1-3, 5); rise = lambda s: -5.5+19.5*(1-(2*s-1)**2)
for a, b in zip(SPAN, SPAN[1:]):
    for sg in (1, -1):
        V = []; C = []; ns = 18
        for q_ in range(ns+1):
            s_ = q_/ns; h = rise(s_); i = a+(b-a)*s_; i0 = int(i); c = at(i0, 0, 0)*(1-i+i0)+at(i0+1, 0, 0)*(i-i0); lt = W_+15.1+.17*max(h, -3); th = .95-.25*math.sin(math.pi*s_); sl = -4*19.5*(2*s_-1)/((b-a)*DS); e = np.array([*(T[i0, :2]*-sl), 1.])/math.hypot(1, sl)
            for u, v in ((-.72, -th), (.72, -th), (.72, th), (-.72, th)): V.append(c+LN[i0]*sg*(lt+u)+[0, 0, h]+e*v); C.append((1, 1, 1))
        F = [(q_*4+k, q_*4+(k+1) % 4, q_*4+4+(k+1) % 4, q_*4+4+k) for q_ in range(ns) for k in range(4)]; o = grid_obj('Arch', V, F, M['Concrete'], np.array(C), smooth=False); fix_normals(o)
        for q_ in np.arange(a+4, b-3, 3.4):               # hangers
            h = rise((q_-a)/(b-a))
            if h < 2.2: continue
            i = int(q_); p0, p1 = at(i, sg*(W_+13.45), -.1), at(i, sg*(W_+15.1+.17*h), 0)+[0, 0, h-.6]; o = tube('Cable', [p0, p1], .06, M['White'], 4); C_ = np.ones((len(o.data.vertices), 4), np.float32); c = o.data.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', C_.ravel()); ALL.append(o)
for k, i in enumerate(SPAN):                              # flared piers under the springings, transverse beam
    i = int(i); t_, z = tri(T[i]), P[i, 2]
    for sg in (1, -1): box('Pier', P[i]+LN[i]*sg*(W_+11.6), t_, LN[i], 1.5, 3.2, -14, z-3.2, M['Concrete'], 1.); box('Pier', P[i]+LN[i]*sg*(W_+13.6), t_, LN[i], 1.35, 1.9, z-9, z-2.6, M['Concrete'], 1.25)
    box('Pier', P[i], t_, LN[i], 1.2, W_+13.4, z-4.2, z-1.6, M['Concrete'])
# tunnel
u0, u1 = tu[0]-1, tu[1]+1; R_ = HALF+1.45; arch = [(R_, -.2), (R_, 1.05), (R_+.0, 2.6)]+[(R_*math.cos(a), 2.6+7.9*math.sin(a)) for a in np.linspace(0, math.pi, 21)[1:-1]]+[(-R_, 2.6), (-R_, 1.05), (-R_, -.2)]
extrude('Tunnel', arch, M['TunnelWall'], u0, u1, seglen=70, step=2)
for i, d in ((u0, -1), (u1, 1)):                          # headwall with cornice and arch ring
    t_ = tri(T[i])*d; w = lambda l, z, f: at(i, l, 0)*[1,1,0]+[0,0,P[i, 2]+z]+t_*f; sv = sunvis(*(P[i]+t_*10+[0,0,3]))[0]
    top = [(36,2.6),(29.5,8.2),(23,14.0),(11,14.4),(0,14.5),(-11,14.4),(-23,14.0),(-29.5,8.2),(-36,2.6)]; inn = arch; ring = [(l*1.08 if abs(l) > 1 else l, z if z < 2.7 else 2.6+(z-2.6)*1.17) for l, z in arch]
    def band(a, b, fa, fb, name='Portal'):
        V = [w(l, z, fa) for l, z in a]+[w(l, z, fb) for l, z in b]; n = len(a); o = grid_obj(name, V, [(k, k+1, n+k+1, n+k) for k in range(n-1)], M['Concrete'], np.tile([[sv, 1 if fb > 0 else .5, 1]], (2*n, 1)), [(l, z) for l, z in list(a)+list(b)], smooth=False)
        return o
    def face(o, v):
        q_ = o.data.polygons[len(o.data.polygons)//2]
        if q_.normal.dot(Vector(v)) < 0: o.data.flip_normals()
    prj = []                                             # project the ring to the wall outline for the front sheet
    for l, z in ring:
        a = math.atan2(z-1.2, l); s_ = min([36/abs(math.cos(a))] if z < 1.3 else [1e9]+[t2 for (l0, z0), (l1, z1) in zip(top, top[1:]) for t2 in [np.linalg.solve([[math.cos(a), l0-l1], [math.sin(a), z0-z1]], [l0, z0-1.2])] if 0 <= t2[1] <= 1 for t2 in [t2[0]]]); prj.append((s_*math.cos(a), 1.2+s_*math.sin(a)) if z > 1.3 else (math.copysign(36, l), -1.5 if z < 0 else 1.0))
    bk = lambda q: [(l, z+float(bank[i])*max(-EDGE, min(EDGE, l))) for l, z in q]; inn = bk(inn); ring = bk(ring)      # the bore follows the road banking
    face(band(ring, prj, .5, .5), t_); face(band(inn, ring, .95, .95), t_); face(band(ring, ring, .95, .5), (0, 0, 1)); face(band(inn, inn, .95, 0), (0, 0, -1))
    cor = [(l, z+.0) for l, z in top]; co2 = [(l, z+.55) for l, z in top]; face(band(cor, co2, .95, .95), t_); face(band(co2, co2, .95, -1.2), (0, 0, 1)); face(band(cor, cor, .95, .5), (0, 0, -1)); face(band(co2, [(l, z-3) for l, z in top], -1.2, -1.2), -t_)
LAMP = (9.0, 8.7)
for i in range(u0+3, u1-2, 6):
    for sg in (1, -1):
        c = at(i, sg*LAMP[0], LAMP[1]); o = box('TLamp', c, tri(T[i]), LN[i], 1.3, .16, c[2]-.05, c[2]+.05, M['Lamp'])
keepout = []
def lm_add(name, V, F, m, col, uv, smooth): return grid_obj(name, V, F, m, col, uv, smooth)
landmarks.build(lm_add, M, TZ, keepout)
tris = sum(len(o.data.polygons)*(1 if o.data.polygons[0].loop_total == 3 else 2) for o in ALL); print('objects', len(ALL), 'tris', tris)
# merge by (name, along-track block) to limit draw calls
from collections import defaultdict
grp = defaultdict(list)
for o in ALL:
    n = o.name.split('.')[0]
    if n[:2] in ('T_', 'F_') or n in ('Road',): continue
    v = np.mean([tuple(x.co) for x in list(o.data.vertices)[:: max(1, len(o.data.vertices)//8)]], 0); i = tree.query(v[:2])[1]; m_ = o.data.materials[0].name; grp[(m_, 0 if m_ in ('RoofTile', 'White', 'Dark', 'Pave') else i//440)].append(o)
KEEP = [o for o in ALL if o.name[:2] in ('T_', 'F_') or o.name.startswith('Road')]
for (m, b), os_ in grp.items(): KEEP.append(join(os_, f"{m}_{b}") if len(os_) > 1 else os_[0])
print('draws', len(KEEP)); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in KEEP]
for im in bpy.data.images: im.file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'world.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=82)
json.dump(dict(keepout=[[float(v) for v in k] for k in keepout], info=landmarks.INFO), open(os.path.join(RAW, 'landmarks.json'), 'w'), default=float); np.savez(os.path.join(RAW, 'terrain.npz'), pts=pts, z=zs)

# ------------------------------------------------------------------ scatter
KO = np.array(keepout); kot = cKDTree(KO[:, :2]); cnt = {'fanpalm': 150, 'canary': 90, 'eucalyptus': 420, 'oak': 1150, 'cypress': 0, 'bush': 11500, 'grass': 11000}; cnt.pop('cypress'); KIND = list(cnt); SC = []
GX, GY = np.meshgrid(gx, gy, indexing='ij'); slope = np.hypot(*np.gradient(H, CELL)); dens = fbm(GX, GY, 1/130, 4, 71); SV = sunvis(GX, GY, H)
house = cKDTree(KO[:, :2]); cap = lambda x, y: np.minimum(sight(x, y)+6, clear(x, y)+5)      # sight line to the sign
def put(k, x, y, z=None, r1=None, view=None, sun=None):
    """view: which of the four individuals (the engine takes floor(rand2 * 997) % 4)"""
    z = float(TZ(x, y)[0]) if z is None else z; r2 = rng.random()
    if view is not None: r2 = ((rng.integers(0, 249))*4+view+.5)/997
    SC.append((KIND.index(k), x, z, -y, rng.random() if r1 is None else r1, r2, float(sunvis(x, y, z+2)[0]) if sun is None else sun))
for k, n in cnt.items():
    got = 0; tries = 0; far_l = {'grass': 38, 'bush': 250, 'fanpalm': 150, 'canary': 90}.get(k, 330)
    while got < n and tries < 60:
        tries += 1; i = rng.integers(0, N, 9000); lo = W_+{'grass': 13.8, 'bush': 15.5, 'fanpalm': 18, 'canary': 19}.get(k, 21.5); lat = (lo+(far_l-lo)*rng.random(9000)**(1.25 if k == 'bush' else 1.7))*rng.choice([-1, 1], 9000)
        x, y = P[i, 0]+LN[i, 0]*lat, P[i, 1]+LN[i, 1]*lat; d, j = tree.query(np.stack([x, y], 1)); z = TZ(x, y); sl = smp(slope, x, y); dn = smp(dens, x, y); q = rng.random(9000)
        ok = (d > lo-.1) & (z > 4.0) & (x > x0+10) & (x < x1-10) & (y > y0+10) & (y < y1-10) & ~(TUN[j] & (d < 38) & (z < P[j, 2]+19)) & ~(BRI[j] & (d < 32))
        la_ = latof(x, y, j); kd = kot.query_ball_point(np.stack([x, y], 1), 14); ok &= np.array([not any(math.hypot(x[a]-KO[b, 0], y[a]-KO[b, 1]) < KO[b, 2]+(0 if k in ('grass', 'bush') else 1.5) for b in kd[a]) for a in range(len(x))])
        sea = (la_ < 0) & (beachy(x, y+20) > .1) | (beachy(x, y) > .3); pad = np.where(la_ > 0, PADL[j], PADR[j]) > 2; flat = pad & (d < 46+W_); hs = house.query(np.stack([x, y], 1))[0]; u, v = (np.stack([x, y], -1)-SIGN_C)@SIGN_D, (np.stack([x, y], -1)-SIGN_C)@SIGN_U; sg = (np.abs(v) < 118) & (u > 20) & (u < 190)
        ok &= ~sea & ~(flat & (d < 24+W_)) & (z+{'eucalyptus': 15, 'oak': 7, 'fanpalm': 20, 'canary': 9}.get(k, 1) < cap(x, y))
        ok &= {'eucalyptus': (sl < .5) & (dn > .02) & ~sg & (d < 210), 'oak': (sl < .55) & ((dn > .0) | (hs < 22)) & ~(sg & (u < 0)), 'fanpalm': (sl < .35) & (hs < 26) & ~sg, 'canary': (sl < .3) & (hs < 24) & ~sg, 'bush': (sl < .95) & (sm(-.35, .25, dn) > q*.8), 'grass': (sl < .85) & ~flat}[k]
        w = np.where(ok)[0][:max(0, n-got)]
        for a in w: put(k, x[a], y[a], z[a], None, (3 if hs[a] < 13 and rng.random() < .5 else int(rng.choice([0, 1, 2], p=[.50, .32, .18]))) if k == 'bush' else (2 if rng.random() < .07 else int(rng.choice([0, 1, 3]))) if k == 'grass' else None, float(smp(SV, x[a:a+1], y[a:a+1])[0]) if k == 'grass' else None)
        got += len(w)
    if k == 'fanpalm':                                    # avenue: both sides of the boulevard, the west strip, the marina and the pier head
        for a, b, st, l in ((BLV[0]+4, BLV[1]+6, 14, 16.4), (BLV[0]+4, BLV[1], 7, -16.6), (BLV[1]+66, br[0]-8, 9, -16.8), (BLV[1]+58, br[0]-4, 13, 16.8), (CITY[0]-20, OVER-8, 9, 16.5), (CITY[0]+10, CITY[1]+16, 9, -16.5), (OVER+10, BLV[0]+N, 10, 17)):
            for i in range(a, b, st):
                if any(abs(i % N-q % N) < 6 for q in landmarks.CROSS) and l > 0 and i < 400 or (l > 0 and landmarks.THEATRE[0] <= i <= landmarks.THEATRE[1]): continue
                if cap(*at(i, l+math.copysign(W_, l), 0)[:2]) < P[i % N, 2]+16 and i > 400: continue
                p = at(i+rng.integers(-1, 2), l+math.copysign(W_, l)+rng.normal(0, .25), -.15); put(k, p[0], p[1], p[2] if BLV[0] < i < BLV[1] else None, .15+.75*rng.random()**1.3)
        for x_ in np.linspace(landmarks.INFO['quay'][0][0]+4, landmarks.INFO['quay'][-1][0]-4, 12): y_ = np.interp(x_, *zip(*landmarks.INFO['quay'])); put(k, x_, y_-3, 2.7, .3*rng.random())
        for _ in range(40): i = rng.integers(BLV[0], br[0]-60); p = P[i, :2]-LN[i, :2]*rng.uniform(46, 90); d_ = tree.query(p)[0]; (d_ > 26 and inland(*p) > 14) and put(k, *p, None, .5*rng.random())
    if k == 'canary':
        for i in range(BLV[0]+8, BLV[1], 14): p = at(i, -20.3-W_, -.2); put(k, p[0], p[1], p[2], .1+.4*rng.random())
    if k == 'bush':                                       # hedge of bougainvillea, sage and agave on the bluff edge
        for i in range(BLV[0], BLV[1]): p = at(i, -23.2-W_-rng.random()*2, 0); put(k, p[0], p[1], None, .4*rng.random(), int(rng.choice([0, 1, 2, 3], p=[.3, .3, .15, .25])))
    print(k, got, flush=True)
np.array(SC, np.float32).tofile(os.path.join(OUT, 'scatter.bin'))
r3 = lambda a, n=3: [round(float(v), n) for v in a]
chev = []
GARAGE = 62                                            # metres after the line: the lit picture palace stands behind the car
ENV = dict(time='sunset', ground=[1.45, 1.12, .72], fog=[.74, .56, .43], haze=[2.5, 1.35, .60], hor=[1.35, .98, .72], sun=[1, .69, .40], sunI=8.4, envI=1.5, fogD=.00028)
for sgn in (1, -1):
    for a, b in runs((sgn*K > 1/160) & ~TUN & ~BRI):
        for i in range(a, b, 9): chev.append([int(i), -sgn])
json.dump(dict(name='로스앤젤레스', tunLamp=LAMP, garage=GARAGE, env=ENV, ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), tunnel=[int(v) for v in (u0, u1)], bridge=[int(v) for v in (b0, b1)],
    chevrons=chev, kinds=KIND, sunDir=r3([math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL), -math.sin(SUN_AZ)*math.cos(SUN_EL)], 5)), open(os.path.join(OUT, 'track.json'), 'w'), separators=(',', ':'))
# ------------------------------------------------------------------ preview
from PIL import Image, ImageDraw
g = np.gradient(H, CELL); sh = np.clip(.55-(g[0]*sd[0]+g[1]*sd[1])*-.5, 0, 1)*(.35+.65*SV); im = np.stack([sh*200, sh*180, sh*140], -1); im[H < 0] = (30, 70, 110); im = Image.fromarray(im.astype(np.uint8).transpose(1, 0, 2)[::-1]).resize((len(gx)*3, len(gy)*3)); d = ImageDraw.Draw(im)
pt = lambda i: ((P[i % N, 0]-x0)/CELL*3, (y1-P[i % N, 1])/CELL*3)
for i in range(N): d.line([pt(i), pt(i+1)], fill=(255, 60, 40) if TUN[i] else (60, 220, 255) if BRI[i] else (255, 255, 255), width=4)
d.ellipse([pt(0)[0]-8, pt(0)[1]-8, pt(0)[0]+8, pt(0)[1]+8], fill=(0, 255, 0)); im.save(os.environ.get('SHOTS', RAW)+'/map.png')
