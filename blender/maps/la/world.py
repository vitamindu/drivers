"""Costa Serena: static world. Terrain, road, bridge, tunnel, barriers, landmarks and scatter data (layout.py has the centre line and height field).
track.json / scatter are written in three.js axes (x, z, -y)."""
from layout import *
import json
from collections import defaultdict
from scipy.spatial import Delaunay
from scipy.interpolate import LinearNDInterpolator
rng = np.random.default_rng(7)
print('length', N*DS, 'min radius', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'tunnel', tu, 'bridge', br)
H, FH = fields(); AO = np.clip(1-(gaussian_filter(H, 5)-H)*.045, .35, 1.); FAO = np.clip(1-(gaussian_filter(FH, 2)-FH)*.012, .4, 1)

reset()
M = {k: mat(k, c) for k, c in dict(Terrain=(.2,.17,.11), Road=(.05,.05,.05), Concrete=(.4,.38,.34), Steel=(.5,.5,.5), Curb=(.7,.7,.7), TunnelWall=(.4,.38,.34), Lamp=(1,.8,.5), White=(.78,.77,.74), Red=(.52,.03,.022), Dark=(.02,.02,.022)).items()}
ALL = []
def grid_obj(name, V, F, m, col=None, uv=None, smooth=True, nrm=None):
    o = mesh_obj(name, V, F, [m], smooth=smooth); me = o.data; li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    if col is not None:
        a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(V), 4), np.float32); c[:, :col.shape[1]] = col; a.data.foreach_set('color', c.ravel()); me.color_attributes.render_color_index = 0; me.color_attributes.active_color_index = 0
    if uv is not None: l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    ALL.append(o); return o
# ------------------------------------------------------------------ terrain: one Delaunay surface, rows aligned to the road, density falling with distance
pts = []; zs = []; LATS = ((13.65, -.13), (15.2, -.33), (17.4, None), (20.5, None), (24.5, None), (30, None))
def road_row(i, step):
    for l, dz in [(0, -.6), (8, -.6), (-8, -.6)]+[(sg*l, dz) for l, dz in LATS for sg in (1, -1)]:
        if abs(l) > 25 and step % 2: continue
        p = P[i]+LN[i]*l; d = tree.query(p[:2])[0]
        if d < abs(l)-.4: continue
        pts.append(p[:2]); zs.append(P[i, 2]+bank[i]*np.clip(l, -13, 13)+dz if dz is not None and not (TUN[i] or BRI[i]) else np.nan)
STOPS = {tu[0]-1, tu[0], tu[1], tu[1]+1, br[0]-1, br[0], br[1], br[1]+1}
for n_, i in enumerate(sorted(set(range(0, N-1, 2)) - {s+d for s in STOPS for d in (-1, 1)} | STOPS)): road_row(i, n_)
def hexgrid(a, b, c, d, s, seed):
    r = np.random.default_rng(seed); X, Y = np.meshgrid(np.arange(a, b, s), np.arange(c, d, s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; return np.stack([X.ravel(), Y.ravel()], 1)+r.uniform(-.27, .27, (X.size, 2))*s
def add(q, s, lo, hi, cond=None):
    d = tree.query(q)[0]; k = (d > lo) & (d <= hi) & ((np.abs(q[:, 0]) < 5400) & (np.abs(q[:, 1]) < 5400))
    if cond is not None: k &= cond(q[:, 0], q[:, 1], d)
    q = q[k]; k = cKDTree(np.array(pts)).query(q)[0] > s*.62; q = q[k]; pts.extend(q); zs.extend([np.nan]*len(q))
add(hexgrid(-1050, 1000, -560, 480, 6.5, 1), 6.5, 31.5, 79)
add(hexgrid(-1300, 1100, -700, 700, 8, 2), 8, 60, 420, lambda x, y, d: (np.abs(inland(x, y)) < 26) & ((d < 170) | (x > 100) & (x < 480)))
add(hexgrid(-1300, 1150, -700, 800, 12, 3), 12, 70, 230)
add(hexgrid(-1900, 1800, -1300, 1500, 26, 4), 26, 200, 700)
add(hexgrid(-3300, 3200, -2600, 2900, 58, 5), 58, 600, 1900)
add(hexgrid(-5400, 5400, -5400, 5400, 125, 6), 125, 1700, 9000)
pts = np.array(pts); zs = np.array(zs); m = np.isnan(zs); r_ = tree.query(pts[m])[0]; zs[m] = np.where(r_ < 420, ground(*pts[m].T), natural(*pts[m].T))
DT = Delaunay(pts); F = DT.simplices; surf = LinearNDInterpolator(DT, zs)
def TZ(x, y): return surf(np.stack([np.asarray(x, float).ravel(), np.asarray(y, float).ravel()], 1))
A, B, C = [np.c_[pts, zs][F[:, i]] for i in range(3)]; fn = np.cross(B-A, C-A); fl = fn[:, 2] < 0; F[fl] = F[fl][:, ::-1]; fn[fl] *= -1
di, ii = tree.query(pts); la = np.abs(latof(pts[:, 0], pts[:, 1], ii)); core = (la < 13.8) & (di < 13.8)
inT, outT = core & TUN[ii], core & ~TUN[ii]; hole = inT[F].any(1) & outT[F].any(1) & core[F].all(1)
keep = (zs[F].max(1) > -7) & ~hole; vn = np.zeros((len(pts), 3)); [np.add.at(vn, F[:, k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True)
near = di < 700; tsv = sunvis(pts[:, 0], pts[:, 1], zs); near_box = (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1)
tao = np.where(near_box, smp(AO, *pts.T), map_coordinates(FAO, [(pts[:, 0]-fx[0])/FC, (pts[:, 1]-fx[0])/FC], order=1, mode='nearest')); tcol = np.stack([tsv, tao, np.where(TUN[ii] & (di < 34), 0, np.clip(1-(di-13)/9, 0, 1))], -1)
cen = pts[F].mean(1); far_ = tree.query(cen)[0] > 520; tag = np.where(far_, 1000+np.floor((cen[:, 0]+5400)/3600)*10+np.floor((cen[:, 1]+5400)/3600), np.floor((cen[:, 0]+1800)/380)*20+np.floor((cen[:, 1]+1300)/380)).astype(int)
for t_ in np.unique(tag[keep]):
    f = F[keep & (tag == t_)]; u, inv = np.unique(f, return_inverse=True); o = grid_obj(f"{'F' if t_ >= 1000 else 'T'}_{t_}", np.c_[pts, zs][u], inv.reshape(-1, 3), M['Terrain'], tcol[u]); o.data.normals_split_custom_set_from_vertices(vn[u].tolist())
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
prof = [(-13.6,-.10),(-11.7,-.015),(-11.2,0),(-5.6,.0),(0,.0),(5.6,.0),(11.2,0),(11.7,-.015),(13.6,-.10)]
for a in range(0, N, 110):
    b = min(N, a+110); V = []; U = []; C = []; F = []; n = len(prof)
    for r, i in enumerate(range(a, b+1)):
        for k, (l, z) in enumerate(prof):
            V.append(at(i, l, z)); U.append((l, i*DS)); C.append((RSV[i % N], SKY[i % N], abs(float(K[i % N]))*40))
            if r and k < n-1: j = r*n+k; F.append((j-n, j-n+1, j+1, j)[::-1])
    grid_obj('Road', V, F, M['Road'], np.array(C), U)
beam = [(-.02,.38),(.06,.40),(.07,.47),(.0,.52),(.0,.57),(.07,.62),(.06,.69),(-.02,.71)]        # W-beam
jersey = [(-.30,-.25),(-.30,.08),(-.12,.33),(-.075,.86),(.075,.86),(.12,.33),(.30,.08),(.30,-.25)]
posts = []
for sgn in (1, -1):
    lat = np.array([hsample(P[:, 0]+LN[:, 0]*sgn*21, P[:, 1]+LN[:, 1]*sgn*21)]).ravel()-P[:, 2]
    wall = gaussian_filter1d((lat > 1.2).astype(float), 14, mode='wrap') > .5; opn = ~(TUN | BRI)
    for a, b in runs(opn & ~wall):
        extrude('Rail', [(sgn*12.55-sgn*l, z) for l, z in (beam if sgn < 0 else beam)][::1 if sgn < 0 else -1], M['Steel'], a, min(b, N))
        for i in range(a, b, 2): posts.append((i, sgn))
    for a, b in runs(opn & wall): extrude('Jersey', [(sgn*12.75+l, z) for l, z in jersey][::-1], M['Concrete'], a, min(b, N), smooth=False)
V = []; F = []; C = []
for i, sg in posts:                                      # I-beam posts merged
    k = len(V)
    for z in (-.6, .74):
        for u, w in ((-.05,-.04),(.05,-.04),(.05,.04),(-.05,.04)): V.append(at(i, sg*(12.66)+u, z)+T[i]*w); C.append((RSV[i], SKY[i], 1))
    F += [(k,k+1,k+5,k+4),(k+1,k+2,k+6,k+5),(k+2,k+3,k+7,k+6),(k+3,k,k+4,k+7),(k+4,k+5,k+6,k+7)]
    if len(V) > 2500 or (i, sg) == posts[-1]: grid_obj('Post', V, F, M['Steel'], np.array(C), smooth=False); V = []; F = []; C = []
# rumble strips on corner insides
for sgn in (1, -1):
    for a, b in runs((sgn*K > 1/170) & ~TUN & ~BRI):
        if b-a < 12: continue
        a, b = max(0, a-8), min(N, b+8)
        V = []; F = []; C = []
        for i in range(a, b):
            k = len(V); c = (1., .0, 0.) if (i % 2) else (0., 1., 0.)
            for j in (i, i+1):
                for l, z in ((10.75,.004),(11.0,.05),(11.6,.075),(11.75,.0)): V.append(at(j, sgn*l, z)); C.append((RSV[i % N], c[0], 1))
            for q_ in range(3): f = (k+q_, k+q_+1, k+q_+5, k+q_+4); F.append(f if sgn > 0 else f[::-1])
        o = grid_obj('Curb', V, F, M['Curb'], np.array(C), smooth=False); fix = o.data
        if fix.polygons[1].normal.z < 0: fix.flip_normals()
# bridge
b0, b1 = br
for sgn in (1, -1): extrude('Parapet', [(sgn*12.75+l, z) for l, z in [(-.22,-.3),(-.22,.10),(-.10,.30),(-.09,.82),(.12,.82),(.14,-.3)]][::-1], M['Concrete'], b0, b1, smooth=False)
extrude('Deck', [(13.7,-.12),(13.7,-.75),(9.6,-1.4),(6.8,-2.9),(-6.8,-2.9),(-9.6,-1.4),(-13.7,-.75),(-13.7,-.12)], M['Concrete'], b0-1, b1+1, smooth=False)
extrude('Deck', [(13.7,-.75),(13.7,-.12),(12.6,-.09)][::-1], M['Concrete'], b0-1, b1+1, smooth=False); extrude('Deck', [(-12.6,-.09),(-13.7,-.12),(-13.7,-.75)][::-1], M['Concrete'], b0-1, b1+1, smooth=False)
def box(name, c, t, u, hx, hy, z0, z1, m, k=1., sun=1.):
    V = []; 
    for z, s in ((z0, 1.), (z1, k)):
        for a, b in ((-1,-1),(1,-1),(1,1),(-1,1)): p = np.array(c)+t*a*hx*s+u*b*hy*s; V.append((p[0], p[1], z))
    o = grid_obj(name, V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m, np.tile([[sun, 1, 1]], (8, 1)), smooth=False); return o
mid = (b0+b1)//2; py = [b0+int((b1-b0)*.27), b0+int((b1-b0)*.73)]; tri = lambda a: np.r_[a[:2], 0]/np.linalg.norm(a[:2])
for i in range(b0+14, b1-8, 26):
    if min(abs(i-p) for p in py) < 14: continue
    box('Pier', P[i], tri(T[i]), LN[i], 1.2, 5.4, -14, P[i, 2]-2.85, M['Concrete'], .82)
for i in py:                                             # cable-stayed A pylons
    t_, z = tri(T[i]), P[i, 2]; box('Pylon', P[i], t_, LN[i], 4, 17.2, -14, 3.5, M['Concrete'], .9)
    for sg in (1, -1):
        A = P[i]+LN[i]*sg*15.6; B_ = P[i]+LN[i]*sg*1.3; V = []
        for c, zz, hx, hy in ((A, -12, 2.1, 1.3), (P[i]+LN[i]*sg*14.9, z+4, 1.7, 1.0), (B_, z+52, 1.25, .85), (B_, z+62, 1.2, .85)):
            for a, b in ((-1,-1),(1,-1),(1,1),(-1,1)): p = c+t_*a*hx+LN[i]*b*hy; V.append((p[0], p[1], zz))
        F = [(q_*4+a, q_*4+(a+1) % 4, q_*4+4+(a+1) % 4, q_*4+4+a) for q_ in range(3) for a in range(4)]+[(12,13,14,15)]; o = grid_obj('Pylon', V, F, M['Concrete'], np.ones((16, 3)), smooth=False); fix_normals(o)
        for k in range(1, 11):
            for dr_ in (1, -1):
                j = i+dr_*k*5
                if not b0-6 < j < b1+6: continue
                a, b = at(j, sg*13.25, .1), np.array([*(P[i]+LN[i]*sg*1.6)[:2], z+34+k*2.4]); o = tube('Cable', [a, b], .085, M['White'], 5); C = np.ones((len(o.data.vertices), 4), np.float32); c = o.data.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', C.ravel()); ALL.append(o)
    box('Pylon', P[i], t_, LN[i], 1.3, 12.6, z+13.2, z+15.4, M['Concrete'])
# tunnel
u0, u1 = tu[0]-1, tu[1]+1; R_ = 12.95; arch = [(R_, -.2), (R_, 1.05), (R_+.0, 2.6)]+[(R_*math.cos(a), 2.6+5.4*math.sin(a)) for a in np.linspace(0, math.pi, 21)[1:-1]]+[(-R_, 2.6), (-R_, 1.05), (-R_, -.2)]
extrude('Tunnel', arch, M['TunnelWall'], u0, u1, seglen=70)
for i, d in ((u0, -1), (u1, 1)):                          # headwall with cornice and arch ring
    t_ = tri(T[i])*d; w = lambda l, z, f: at(i, l, 0)*[1,1,0]+[0,0,P[i, 2]+z]+t_*f; sv = sunvis(*(P[i]+t_*10+[0,0,3]))[0]
    top = [(28,2.6),(22.5,6.6),(16.8,11.0),(8,11.4),(0,11.5),(-8,11.4),(-16.8,11.0),(-22.5,6.6),(-28,2.6)]; inn = arch; ring = [(l*1.08 if abs(l) > 1 else l, z if z < 2.7 else 2.6+(z-2.6)*1.17) for l, z in arch]
    def band(a, b, fa, fb, name='Portal'):
        V = [w(l, z, fa) for l, z in a]+[w(l, z, fb) for l, z in b]; n = len(a); o = grid_obj(name, V, [(k, k+1, n+k+1, n+k) for k in range(n-1)], M['Concrete'], np.tile([[sv, 1 if fb > 0 else .5, 1]], (2*n, 1)), [(l, z) for l, z in list(a)+list(b)], smooth=False)
        return o
    def face(o, v):
        q_ = o.data.polygons[len(o.data.polygons)//2]
        if q_.normal.dot(Vector(v)) < 0: o.data.flip_normals()
    prj = []                                             # project the ring to the wall outline for the front sheet
    for l, z in ring:
        a = math.atan2(z-1.2, l); s_ = min([28/abs(math.cos(a))] if z < 1.3 else [1e9]+[t2 for (l0, z0), (l1, z1) in zip(top, top[1:]) for t2 in [np.linalg.solve([[math.cos(a), l0-l1], [math.sin(a), z0-z1]], [l0, z0-1.2])] if 0 <= t2[1] <= 1 for t2 in [t2[0]]]); prj.append((s_*math.cos(a), 1.2+s_*math.sin(a)) if z > 1.3 else (math.copysign(28, l), -1.5 if z < 0 else 1.0))
    bk = lambda q: [(l, z+float(bank[i])*max(-13, min(13, l))) for l, z in q]; inn = bk(inn); ring = bk(ring)      # the bore follows the road banking
    face(band(ring, prj, .5, .5), t_); face(band(inn, ring, .95, .95), t_); face(band(ring, ring, .95, .5), (0, 0, 1)); face(band(inn, inn, .95, 0), (0, 0, -1))
    cor = [(l, z+.0) for l, z in top]; co2 = [(l, z+.55) for l, z in top]; face(band(cor, co2, .95, .95), t_); face(band(co2, co2, .95, -1.2), (0, 0, 1)); face(band(cor, cor, .95, .5), (0, 0, -1)); face(band(co2, [(l, z-3) for l, z in top], -1.2, -1.2), -t_)
lamps = []
for i in range(u0+3, u1-2, 6):
    for sg in (1, -1):
        c = at(i, sg*6.4, 7.0); o = box('TLamp', c, tri(T[i]), LN[i], 1.3, .16, c[2]-.05, c[2]+.05, M['Lamp'])
keepout = []
import landmarks
def lm_add(name, V, F, m, col, uv, smooth): return grid_obj(name, V, F, m, col, uv, smooth)
landmarks.build(lm_add, M, TZ, keepout)
tris = sum(len(o.data.polygons)*(1 if o.data.polygons[0].loop_total == 3 else 2) for o in ALL); print('objects', len(ALL), 'tris', tris)
# merge by (name, along-track block) to limit draw calls
from collections import defaultdict
grp = defaultdict(list)
for o in ALL:
    n = o.name.split('.')[0]
    if n[:2] in ('T_', 'F_') or n in ('Road',): continue
    if n.split('_')[0] in ('Village', 'Harbour'): grp[(o.data.materials[0].name, n.split('_')[0])].append(o); continue
    v = np.mean([tuple(x.co) for x in list(o.data.vertices)[:: max(1, len(o.data.vertices)//8)]], 0); i = tree.query(v[:2])[1]; grp[(o.data.materials[0].name, i//220)].append(o)
KEEP = [o for o in ALL if o.name[:2] in ('T_', 'F_') or o.name.startswith('Road')]
for (m, b), os_ in grp.items(): KEEP.append(join(os_, f"{m}_{b}") if len(os_) > 1 else os_[0])
print('draws', len(KEEP)); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in KEEP]
for im in bpy.data.images: im.file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'world.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=82)
json.dump(dict(keepout=[[float(v) for v in k] for k in keepout], info=landmarks.INFO), open(os.path.join(RAW, 'landmarks.json'), 'w'), default=float); np.savez(os.path.join(RAW, 'terrain.npz'), pts=pts, z=zs)

# ------------------------------------------------------------------ scatter
KO = np.array(keepout); kot = cKDTree(KO[:, :2]); cnt = {'pine': 1900, 'cypress': 560, 'oak': 1500, 'palm': 190, 'bush': 5600, 'grass': 15000}; KIND = list(cnt); SC = []
GX, GY = np.meshgrid(gx, gy, indexing='ij'); slope = np.hypot(*np.gradient(H, CELL)); dens = fbm(GX, GY, 1/130, 4, 71); SV = sunvis(GX, GY, H)
for k, n in cnt.items():
    got = 0; tries = 0; near = {'grass': 30, 'bush': 89, 'palm': 29}.get(k, 330)
    while got < n and tries < 60:
        tries += 1; i = rng.integers(0, N, 9000); lo = {'grass': 13.8, 'bush': 15.5, 'palm': 17.8, 'cypress': 18}.get(k, 21.5); lat = (lo+(near-lo)*rng.random(9000)**(1.7 if k != 'palm' else 3))*rng.choice([-1, 1], 9000)
        x, y = P[i, 0]+LN[i, 0]*lat, P[i, 1]+LN[i, 1]*lat; d, j = tree.query(np.stack([x, y], 1)); z = TZ(x, y); sl = smp(slope, x, y); dn = smp(dens, x, y); r = rng.random(9000)
        ok = (d > lo-.1) & (z > 2.2) & (x > x0+10) & (x < x1-10) & (y > y0+10) & (y < y1-10) & ~(TUN[j] & (d < 30)) & ~(BRI[j] & (d < 19))
        la_ = latof(x, y, j); kd = kot.query_ball_point(np.stack([x, y], 1), 24); ok &= np.array([not any(math.hypot(x[a]-KO[b, 0], y[a]-KO[b, 1]) < KO[b, 2]+(1 if k in ('grass', 'bush') else 2.5) for b in kd[a]) for a in range(len(x))])
        cst = (j < br[0]) | (j > N-75); sea = cst & (la_ < 0); vill = (j > br[1]) & (j < 1020); wst = j > 1690          # zones: coast, cape village, western descent
        if k in ('pine', 'oak'): ok &= ~sea & ~(cst & (d < 28)) & ~((j > br[1]) & (j < 680) & (la_ < 0))            # keep the sea view open
        if k == 'cypress': ok &= ~sea | (r < .06)
        if k == 'bush': ok &= ~sea | (r < .55)
        ok &= {'pine': (sl < .75) & (dn > -.05) & (r < .8), 'cypress': (sl < .6) & ((dn < -.02) | vill), 'oak': (sl < .7) & (dn > -.12), 'palm': (sl < .6) & (P[j, 1] < -200) & ~sea & ~((la_ > 0) & (la_ < 45) & ((j > N-28) | (j < 62))), 'bush': sl < .95, 'grass': sl < .85}[k]
        w = np.where(ok)[0][:max(0, n-got)]
        for q_ in w: SC.append((KIND.index(k), x[q_], z[q_], -y[q_], rng.random(), rng.random(), float(sunvis(x[q_:q_+1], y[q_:q_+1], z[q_:q_+1]+2)[0]) if k != 'grass' else float(smp(SV, x[q_:q_+1], y[q_:q_+1])[0])))
        got += len(w)
    if k == 'palm':                                      # regular avenue on the sea side + harbour front
        for a in range(6, br[0]-6, 13):
            p = P[a]-LN[a]*17.4; got += 1; SC.append((KIND.index(k), p[0], float(TZ(p[0], p[1])[0]), -p[1], rng.random()*.6+.2, rng.random(), float(sunvis(p[0], p[1], p[2]+4)[0])))
        for x_ in np.linspace(231, 353, 13): y_ = -105+float(((x_-292)/20)**2*.4); zz_ = TZ(x_, y_+0)[0]; SC.append((KIND.index(k), x_, 2.7, -np.interp(x_, *zip(*landmarks.INFO['quay'])), .3, rng.random(), 1.)); got += 1
    print(k, got, flush=True)
np.array(SC, np.float32).tofile(os.path.join(OUT, 'scatter.bin'))
r3 = lambda a, n=3: [round(float(v), n) for v in a]
chev = []
for sgn in (1, -1):
    for a, b in runs((sgn*K > 1/125) & ~TUN & ~BRI):
        for i in range(a, b, 9): chev.append([int(i), -sgn])
json.dump(dict(name='코스타 세레나', ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), tunnel=[int(v) for v in (u0, u1)], bridge=[int(v) for v in (b0, b1)],
    chevrons=chev, kinds=KIND, sunDir=r3([math.cos(SUN_AZ)*math.cos(SUN_EL), math.sin(SUN_EL), -math.sin(SUN_AZ)*math.cos(SUN_EL)], 5)), open(os.path.join(OUT, 'track.json'), 'w'), separators=(',', ':'))
# ------------------------------------------------------------------ preview
from PIL import Image, ImageDraw
g = np.gradient(H, CELL); sh = np.clip(.55-(g[0]*sd[0]+g[1]*sd[1])*-.5, 0, 1)*(.35+.65*SV); im = np.stack([sh*200, sh*180, sh*140], -1); im[H < 0] = (30, 70, 110); im = Image.fromarray(im.astype(np.uint8).transpose(1, 0, 2)[::-1]).resize((len(gx)*3, len(gy)*3)); d = ImageDraw.Draw(im)
pt = lambda i: ((P[i % N, 0]-x0)/CELL*3, (y1-P[i % N, 1])/CELL*3)
for i in range(N): d.line([pt(i), pt(i+1)], fill=(255, 60, 40) if TUN[i] else (60, 220, 255) if BRI[i] else (255, 255, 255), width=4)
d.ellipse([pt(0)[0]-8, pt(0)[1]-8, pt(0)[0]+8, pt(0)[1]+8], fill=(0, 255, 0)); im.save(os.environ.get('SHOTS', RAW)+'/map.png')
