"""Numeric checks on out/seoul/world.glb: road envelope, holes beside the road, props, plants, budgets."""
from layout import *
from mathutils.bvhtree import BVHTree
from collections import Counter
import json
reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'world.glb'))
OB = [o for o in bpy.data.objects if o.type == 'MESH']; tc, mc = Counter(), Counter(); V = []; F = []; W = []; k0 = 0
for o in OB:
    me = o.data; me.calc_loop_triangles(); k = me.materials[0].name if me.materials else '-'; n = len(me.vertices); t = len(me.loop_triangles); tc[k] += t; mc[k] += 1
    if k in ('Road', 'Curb', 'NeonJet'): continue
    c = np.empty(n*3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); M_ = np.array(o.matrix_world); c = c@M_[:3, :3].T+M_[:3, 3]; f = np.empty(t*3, np.int32); me.loop_triangles.foreach_get('vertices', f); V.append(c); F.append(f.reshape(-1, 3)+k0); W += [o.name]*t; k0 += n
V = np.concatenate(V); F = np.concatenate(F); print('tris', sum(tc.values()), dict(tc)); print('meshes', sum(mc.values()), dict(mc)); bv = BVHTree.FromPolygons(V.tolist(), F.tolist())
bad = Counter(); worst = {}; gap = []; pr = lambda l: np.interp(abs(l), [0, HALF-.3, HALF+.2, EDGE], [0, 0, -.015, -.10])
for i in range(N):                                         # rays from 4.9 m down to the surface: anything in the driving envelope?
    for l in (-EDGE-1.9, -EDGE-.3, -CLEAR+.05, -HALF, -14, -9, -4.5, 0, 4.5, 9, 14, HALF, CLEAR-.05, EDGE+.3, EDGE+1.9):
        p = at(i, l, 0); r = p[2]+pr(l); h = bv.ray_cast(Vector((p[0], p[1], r+5.5)), Vector((0, 0, -1)), 40)
        if h[0] is None:
            if abs(l) > EDGE and not TUN[i]: gap.append((i, l))
            continue
        e = h[0].z-r
        if abs(l) < HALF+.8 and e > .002: bad[W[h[2]]] += 1; worst[W[h[2]]] = max(worst.get(W[h[2]], (0, 0, 0)), (round(e, 3), i, l))
        if abs(l) > EDGE and e < -2.5 and not BRI[i]: gap.append((i, l, round(e, 1)))
    for l in (-HALF-.85, HALF+.85):                                # sideways sweep along the wall line
        h = bv.ray_cast(Vector(at(i, l, 1.0)), Vector(T[i]), 2.)
        if h[0] is not None: bad['side '+W[h[2]]] += 1; worst['side '+W[h[2]]] = (i, l)
print('intrusions', dict(bad), worst); gap = [g for g in gap if not BRI[g[0]]]; print('holes / drops beside the road, bridges excepted (river plane belongs to the engine)', len(gap), gap[:20])
SC = np.fromfile(os.path.join(OUT, 'scatter.bin'), np.float32).reshape(-1, 7); FJ = json.load(open(os.path.join(OUT, 'foliage.json')))['kinds']; ks = json.load(open(os.path.join(OUT, 'track.json')))['kinds']; ds, ji = tree.query(np.c_[SC[:, 1], -SC[:, 3]])
for q_, k_ in enumerate(ks): m_ = SC[:, 0] == q_; print('scatter', k_, int(m_.sum()), 'min lateral', round(float(ds[m_].min()), 2), 'half card', FJ[k_]['w']/2)
dz = np.array([(lambda h: (z_-h[0].z) if h[0] else 99)(bv.ray_cast(Vector((float(x_), float(-y_), float(z_)+3)), Vector((0, 0, -1)), 60)) for x_, z_, y_ in SC[::5, 1:4]]); print('plant base minus surface p1/p50/p99', np.percentile(dz, [1, 50, 99]).round(2), 'floating > .5:', int((dz > .5).sum()), 'buried in something > 1:', int((dz < -1).sum()), 'of', len(dz))
pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'props.glb')); PB = {}
for o in set(bpy.data.objects)-pre:
    if o.type == 'MESH': PB[o.name.split('.')[0].removesuffix('_g')] = np.array([v.co[:] for v in o.data.vertices])
ins = Counter(); fl = Counter(); eg = {}
for k, a in json.load(open(os.path.join(OUT, 'props.json'))).items():
    V_ = PB[k]
    for x, y, z, yaw, sc, *_ in a:
        c_, s_ = math.cos(yaw), math.sin(yaw); W_ = np.c_[x+(V_[:, 0]*c_-V_[:, 1]*s_)*sc, -z+(V_[:, 0]*s_+V_[:, 1]*c_)*sc, y+V_[:, 2]*sc]; dd, ii_ = tree.query(W_[:, :2]); h_ = W_[:, 2]-P[ii_, 2]
        if ((dd < CLEAR) & (h_ < 5.5)).any(): ins[k] += 1; eg[k] = int(ii_[0])
        h = bv.ray_cast(Vector((x, -z, y+.8)), Vector((0, 0, -1)), 30); e = y-h[0].z if h[0] else 99
        if abs(e) > .35: fl[k] += 1; eg[k+' z'] = (int(ii_[0]), round(e, 2))
print('props inside |lat| < 18.3 below 5.5 m', dict(ins), 'props off the ground by > .35', dict(fl), eg)
for f in ('world.glb', 'props.glb', 'props.json', 'scatter.bin', 'track.json', 'sky.webp', 'foliage_c.webp', 'foliage_n.webp'): p = os.path.join(OUT, f); print(f, os.path.getsize(p) if os.path.exists(p) else '-')
