"""Numeric checks on out/world.glb: terrain/landmarks vs road surface and driving envelope, budgets."""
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
bv = BVHTree.FromPolygons(V, F); bad = Counter(); worst = {}; gap = 0; pr = lambda l: np.interp(abs(l), [0, 7.2, 7.7, 9.6], [0, 0, -.015, -.10])
for i in range(N):
    for l in (-9.4, -8.0, -7.2, -5, -2.5, 0, 2.5, 5, 7.2, 8.0, 9.4):
        for f in ((0, .5) if l else (0,)):
            p = at(i, l, 0)*(1-f)+at(i+1, l, 0)*f; r = p[2]+pr(l)
            h = bv.ray_cast(Vector((p[0], p[1], r+5.5)), Vector((0, 0, -1)), 30)
            if h[0] is None: gap += (abs(l) > 9 and not TUN[i]); continue
            e = h[0].z-r
            if e > (.002 if abs(l) < 8.2 else 1.1) and not (abs(l) > 8.2 and W[h[2]].startswith(('Steel', 'Concrete', 'Rail', 'Jersey', 'Post'))): bad[W[h[2]]] += 1; worst[W[h[2]]] = max(worst.get(W[h[2]], (0, 0, 0)), (round(e, 3), i, l))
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
print('visible tris max', max(vis), 'mean', np.mean(vis, 0))
