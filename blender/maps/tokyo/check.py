"""Numeric checks on out/world.glb: terrain/landmarks vs road surface and driving envelope, budgets."""
from geo import *
from mathutils.bvhtree import BVHTree
from collections import Counter
reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'world.glb'))
OB = [o for o in bpy.data.objects if o.type == 'MESH']; tc, mc = Counter(), Counter(); V = []; F = []; W = []
for o in OB:
    me = o.data; me.calc_loop_triangles(); k = me.materials[0].name if me.materials else '-'; tc[k] += len(me.loop_triangles); mc[k] += 1
    if k == 'Road' or k == 'Curb': continue
    PNT = pal('paint') if k == 'NeonPaint' else None
    n = len(V); mw = o.matrix_world; V += [mw @ v.co for v in me.vertices]; F += [tuple(n+i for i in t.vertices) for t in me.loop_triangles]; W += [o.name]*len(me.loop_triangles)
print('tris', sum(tc.values()), dict(tc)); print('meshes', sum(mc.values()), dict(mc))
bv = BVHTree.FromPolygons(V, F); bad = Counter(); worst = {}; gap = 0; pr = lambda l: np.interp(abs(l), [0, HALF-.3, HALF+.2, EDGE], [0, 0, -.015, -.10])
for i in range(N):
    for l in (.2-EDGE, -HALF-.5, -HALF+1, -12, -6, 0, 6, 12, HALF-1, HALF+.5, EDGE-.2):
        for f in ((0, .5) if l else (0,)):
            p = at(i, l, 0)*(1-f)+at(i+1, l, 0)*f; r = p[2]+pr(l)
            h = bv.ray_cast(Vector((p[0], p[1], r+4.3)), Vector((0, 0, -1)), 30)
            if h[0] is None:
                if abs(l) > HALF+1 and not TUN[i]: gap += 1; print('no ground at', i, l)
                continue
            e = h[0].z-r
            if e > (.002 if abs(l) < WALL else 1.1) and not (abs(l) > WALL and W[h[2]].startswith(('Steel', 'Concrete', 'White', 'NeonPaint'))): bad[W[h[2]]] += 1; worst[W[h[2]]] = max(worst.get(W[h[2]], (0, 0, 0)), (round(e, 3), i, l))
            if e > .002 and W[h[2]][:2] in ('T_', 'F_'): bad['TERRAIN'] += 1; worst['TERRAIN'] = max(worst.get('TERRAIN', (0, 0, 0)), (round(e, 3), i, l))
low = Counter(); lowp = {}
for i in range(N):
    for l in np.linspace(-BAR+.2, BAR-.2, 9):
        a_ = at(i, l, .25); 
        for d_, L_max in ((np.array([0, 0, 1.]), 5.25), (T[i], DS*1.02)):
            for h_ in ((0,) if d_[2] > .9 else (0, 1.2, 3., 5.)):
                h = bv.ray_cast(Vector(a_+[0, 0, h_]), Vector(d_), L_max)
                if h[0] is not None: low[W[h[2]]] += 1; lowp.setdefault(W[h[2]], []).append((i, round(float(l), 1), round(h[0].z-P[i, 2], 1)))
print('solid in the driving space (0.25..5.5 m):', dict(low), {k: v[:4] for k, v in lowp.items()})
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
bt = BVHTree.FromPolygons(V, F); dz = np.array([(lambda h: (z_-h[0].z) if h[0] else 99)(bt.ray_cast(Vector((x_, -y_, z_+6)), Vector((0, 0, -1)), 60)) for x_, z_, y_ in SC[::7, 1:4]]); lo = SC[::7][dz < -.5]; print('covering:', Counter(W[bt.ray_cast(Vector((q[1], -q[3], q[2]+6)), Vector((0, 0, -1)), 60)[2]].split('.')[0]+' h%.1f' % (bt.ray_cast(Vector((q[1], -q[3], q[2]+6)), Vector((0, 0, -1)), 60)[0].z-q[2]) for q in lo)); print('plants under another surface', len(lo), [(int(q[0]), int(near(q[1], -q[3])), round(float(latof(np.array([q[1]]), np.array([-q[3]]), np.array([near(q[1], -q[3])]))[0]), 1)) for q in lo][:12]); print('scatter base minus surface: p1/p50/p99', np.percentile(dz, [1, 50, 99]).round(3), 'floating > 0.5 m:', int((dz > .5).sum()), 'of', len(dz))
if os.path.exists(os.path.join(RAW, 'props.glb')):
    pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'props.glb'))
    for o in set(bpy.data.objects)-pre:
        if o.type == 'MESH': PB[o.name.split('.')[0]] = np.array([v.co[:] for v in o.data.vertices])
    inside = Counter()
    for k, a in json.load(open(os.path.join(ASSETS, 'props.json'))).items():
        V_ = PB.get(k)
        if V_ is None: print('prop missing', k); continue
        for x, y, z, yaw, sc, *_ in a:
            c_, s_ = math.cos(yaw), math.sin(yaw); W_ = np.c_[x+(V_[:, 0]*c_-V_[:, 1]*s_)*sc, -z+(V_[:, 0]*s_+V_[:, 1]*c_)*sc, y+V_[:, 2]*sc]; dd, ii_ = tree.query(W_[:, :2]); h_ = W_[:, 2]-P[ii_, 2]
            if ((dd < CLEAR) & (h_ < 5.5) & (h_ > -1.5)).any() and not (BRI[ii_].all() and h_.max() < -1.5): inside[k] += 1
    print('props with geometry inside |lat|<CLEAR below 5.5 m:', dict(inside))
fp = os.path.join(ASSETS, 'props.json'); q = [(v[0], -v[2], k) for k, a in json.load(open(fp)).items() for v in a if k not in ('gantry',)]; d_ = tree.query(np.array([v[:2] for v in q]))[0]; print('props closer than HALF+1.7 m to the centre line:', [(q[i][2], round(float(d_[i]), 1)) for i in np.where(d_ < HALF+1.7)[0] if not BRI[tree.query(q[i][:2])[1]]][:20])
print('visible tris max', max(vis), 'mean', np.mean(vis, 0))
