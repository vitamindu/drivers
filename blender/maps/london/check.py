"""Numeric checks on out/london/world.glb: terrain/landmarks vs road surface and driving envelope, budgets."""
from layout import *
from mathutils.bvhtree import BVHTree
from collections import Counter
reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'world.glb'))
OB = [o for o in bpy.data.objects if o.type == 'MESH']; tc, mc = Counter(), Counter(); V = []; F = []; W = []
for o in OB:
    me = o.data; me.calc_loop_triangles(); k = me.materials[0].name if me.materials else '-'; tc[k] += len(me.loop_triangles); mc[k] += 1
    if k == 'Road' or k == 'Curb': continue
    n = len(V); mw = o.matrix_world; V += [mw @ v.co for v in me.vertices]; F += [tuple(n+i for i in t.vertices) for t in me.loop_triangles]; W += [o.name]*len(me.loop_triangles)
print('tris', sum(tc.values()), dict(tc)); print('meshes', sum(mc.values()), dict(mc))
bv = BVHTree.FromPolygons(V, F); bad = Counter(); worst = {}; gap = 0; pr = lambda l: np.interp(abs(l), [0, HALF-.3, HALF+.2, VERGE], [0, 0, -.015, -.10])
for i in range(N):
    for l in [s*q for s in (-1, 1) for q in (0, 5, 10, HALF-1, HALF+.5, HALF+.9)]:
        for f in ((0, .5) if l else (0,)):
            p = at(i, l, 0)*(1-f)+at(i+1, l, 0)*f; r = p[2]+pr(l)
            h = bv.ray_cast(Vector((p[0], p[1], r+5.4)), Vector((0, 0, -1)), 30)
            if h[0] is None:
                if abs(l) > HALF+1 and not TUN[i]: gap += 1; print('no ground at', i, l)
                continue
            e = h[0].z-r
            if e > (.002 if abs(l) < HALF+.7 else 1.6): bad[W[h[2]]] += 1; worst[W[h[2]]] = max(worst.get(W[h[2]], (0, 0, 0)), (round(e, 3), i, l))
            if e > .002 and W[h[2]][:2] in ('T_', 'F_'): bad['TERRAIN'] += 1; worst['TERRAIN'] = max(worst.get('TERRAIN', (0, 0, 0)), (round(e, 3), i, l))
print('intrusions', dict(bad), worst, 'nothing below verge', gap)
# visible triangles from the driving line (90 deg cone, 1.6 km)
cen = {o.name: (np.array([o.matrix_world @ Vector(c) for c in o.bound_box]), len(o.data.loop_triangles)) for o in OB}; vis = []
for i in range(0, N, 60):
    n = 0; m = 0
    for b, t in cen.values():
        d = b[:, :2]-P[i, :2]; f = d@T[i, :2]; s_ = np.abs(d@LN[i, :2])
        if ((f > 0) & (s_ < f*1.1+30)).any() or (np.abs(d).max(0) < 200).all(): n += t; m += 1
    vis.append((n, m))
import json
SC = np.fromfile(os.path.join(ASSETS, 'scatter.bin'), np.float32).reshape(-1, 7); FJ = json.load(open(os.path.join(ASSETS, 'foliage.json')))['kinds']; ks = json.load(open(os.path.join(ASSETS, 'track.json')))['kinds']; ds, ji = tree.query(np.c_[SC[:, 1], -SC[:, 3]])
for q_, k_ in enumerate(ks): m_ = SC[:, 0] == q_; print('scatter', k_, int(m_.sum()), 'min lateral', round(float(ds[m_].min()), 2), 'half card', FJ[k_]['w']/2)
PB = {}
bt = BVHTree.FromPolygons(V, F); dz = np.array([(lambda h: (z_-h[0].z) if h[0] else 99)(bt.ray_cast(Vector((x_, -y_, z_+6)), Vector((0, 0, -1)), 60)) for x_, z_, y_ in SC[::7, 1:4]]); print('scatter base minus surface: p1/p50/p99', np.percentile(dz, [1, 50, 99]).round(3), 'floating > 0.5 m:', int((dz > .5).sum()), 'of', len(dz))
if os.path.exists(os.path.join(RAW, 'props.glb')):
    pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'props.glb'))
    for o in set(bpy.data.objects)-pre:
        if o.type == 'MESH': PB[o.name.split('.')[0]] = np.array([v.co[:] for v in o.data.vertices])
    inside = Counter()
    for k, a in json.load(open(os.path.join(ASSETS, 'props.json'))).items():
        V_ = PB[k]
        for x, y, z, yaw, sc, _ in a:
            c_, s_ = math.cos(yaw), math.sin(yaw); W_ = np.c_[x+(V_[:, 0]*c_-V_[:, 1]*s_)*sc, -z+(V_[:, 0]*s_+V_[:, 1]*c_)*sc, y+V_[:, 2]*sc]; dd, ii_ = tree.query(W_[:, :2]); h_ = W_[:, 2]-P[ii_, 2]
            if ((dd < HALF+1.3) & (h_ < 5.5) & (h_ > -1.5)).any() and not (BRI[ii_].all() and h_.max() < -1.5): inside[k] += 1
    print('props with geometry inside |lat|<HALF+1.3 below 5.5 m:', dict(inside))
fp = os.path.join(ASSETS, 'props.json'); q = [(v[0], -v[2], k) for k, a in json.load(open(fp)).items() for v in a if k not in ('gantry',)]; d_ = tree.query(np.array([v[:2] for v in q]))[0]; print('props closer than HALF+1.7 m to the centre line:', [(q[i][2], round(float(d_[i]), 1)) for i in np.where(d_ < HALF+1.7)[0] if not BRI[tree.query(q[i][:2])[1]]][:20])
print('visible tris max', max(vis), 'mean', np.mean(vis, 0))

if PB:      # props standing on something
    z0 = []
    for k, a in json.load(open(fp)).items():
        if k in ('cruiser', 'barge', 'gantry', 'lampglobe', 'lamptriple'): continue
        for x, y, z, *_ in a: h = bt.ray_cast(Vector((x, -z, y+1.5)), Vector((0, 0, -1)), 60); z0.append((round(y-h[0].z, 2) if h[0] else 99, k, round(x), round(-z)))
    bad_ = [q for q in z0 if not -.35 < q[0] < .25]; print('props off the ground (gap outside -0.35..0.25 m):', len(bad_), 'of', len(z0), sorted(bad_)[:6], sorted(bad_)[-6:])

rg = np.random.default_rng(1); n_ = h_ = 0; bad_ = []      # holes in the ground beside the road (not water, not under buildings)
OCC[:] = np.load(os.path.join(RAW, 'occ.npy'))
for i in range(0, N, 3):
    if BRI[i] or BRI2[i] or TUN[i]: continue
    for l in [s*(HALF+q) for s in (1, -1) for q in (4, 8, 14, 22, 32)]:
        p = P[i]+LN[i]*l
        if wet(p[0], p[1]) > -1 or osmp([p[0]], [p[1]])[0] > -40 or tree.query(p[:2])[0] < abs(l)-1: continue
        n_ += 1; q = bt.ray_cast(Vector((p[0], p[1], 90)), Vector((0, 0, -1)), 200)
        if not q[0] or q[0].z < 3: bad_.append((i, l))
print('ground holes beside the road:', len(bad_), 'of', n_, bad_[:12])

# buildings, trees and props against every part of the lap
o_ = np.argwhere(OCC > -40); d_ = tree.query(np.c_[gx[o_[:, 0]], gy[o_[:, 1]]])[0]; k_ = tree.query(np.c_[gx[o_[:, 0]], gy[o_[:, 1]]])[1]; f_ = (d_ < HALF+4) & ~TUN[k_] & ~BRI[k_]; print('building cells within HALF+4 of the centre line (not tunnel or bridge):', int(f_.sum()), sorted(set((k_[f_]//10*10).tolist()))[:20])
print('trees closer than HALF+4:', int((ds < HALF+4).sum()))
