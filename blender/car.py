"""Original hypercar, modelled from code. X forward, Y left, Z up, metres."""
from common import *
from scipy.interpolate import PchipInterpolator, CubicSpline, Akima1DInterpolator
from mathutils.bvhtree import BVHTree
PREVIEW = os.environ.get('PREVIEW')
reset()
PAINT = mat('Paint', (.62, .02, .015), .55, .28, 1.)
CARBON = mat('Carbon', (.012, .012, .014), .1, .38)
DARK = mat('Dark', (.004, .004, .005), 0, .7)
GLASS = mat('Glass', (.008, .010, .012), 0, .04, 1.)
RIM = mat('Rim', (.10, .10, .11), 1, .28)
TYRE = mat('Tyre', (.012, .012, .012), 0, .82)
DISC = mat('Disc', (.35, .34, .33), 1, .35)
CALIPER = mat('Caliper', (.85, .45, .02), .2, .35)
CHROME = mat('Chrome', (.6, .6, .62), 1, .15)
HEAD = mat('HeadLight', (1, 1, 1), 0, .3, emit=(.85, .93, 1), estr=8)
TAIL = mat('TailLight', (.3, 0, 0), 0, .3, emit=(1, .02, .01), estr=5)
LENS = mat('Lens', (.02, .02, .025), 0, .03, 1., alpha=.25)

# ---------------------------------------------------------------- body loft
X = np.array([2.28, 2.10, 1.80, 1.38, .95, .5, 0, -.5, -.9, -1.32, -1.75, -2.05, -2.25])
T = {  # feature lines: (y, z) per station
 'sill':  ([.80,.86,.92,.94,.90,.87,.86,.87,.90,.95,.94,.88,.80], [.15,.13,.12,.12,.12,.12,.12,.12,.12,.13,.16,.21,.27]),
 'low':   ([.87,.925,.965,.985,.955,.935,.93,.935,.955,1.0,.985,.93,.86], [.23,.23,.25,.27,.25,.23,.23,.24,.28,.33,.36,.38,.41]),
 'waist': ([.87,.93,.975,.99,.925,.868,.845,.852,.92,1.005,.995,.94,.87], [.31,.34,.40,.47,.45,.43,.42,.44,.49,.54,.56,.56,.55]),
 'crease':([.83,.905,.96,.985,.955,.935,.93,.94,.97,1.005,.985,.93,.86], [.385,.455,.575,.68,.67,.655,.665,.69,.735,.785,.80,.795,.78]),
 'fend':  ([.68,.745,.79,.81,.80,.80,.81,.83,.84,.85,.83,.79,.74], [.425,.535,.70,.815,.775,.73,.72,.765,.835,.90,.905,.885,.865]),
 'inner': ([.44,.49,.53,.55,.55,.55,.56,.57,.58,.58,.56,.53,.50], [.42,.495,.59,.665,.70,.71,.71,.74,.79,.85,.875,.872,.862]),
 'mid':   ([0]*13, [.435,.515,.605,.675,.71,.72,.72,.74,.79,.845,.872,.872,.865]),
}
NAMES = list(T); O = np.argsort(X)
fy = {k: Akima1DInterpolator(X[O], np.array(v[0])[O], method='makima') for k, v in T.items()}
fz = {k: Akima1DInterpolator(X[O], np.array(v[1])[O], method='makima') for k, v in T.items()}

def seg(P, n, c0='natural', c1='natural'):
    P = np.array(P); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**.6)]
    bc = lambda c, d: ((2, np.zeros(2)) if c == 'natural' else (1, np.array(c, float)))
    return CubicSpline(t, P, bc_type=(bc(c0, 0), bc(c1, 1)))(np.linspace(0, t[-1], n))

def section(x):
    q = {k: (float(fy[k](x)), float(fz[k](x))) for k in NAMES}
    a = seg([q['sill'], q['low'], q['waist'], q['crease']], 17)
    b = seg([q['crease'], q['fend'], q['inner'], q['mid']], 27, c1=(-1, 0))
    u = b[::-1, 0]*(q['sill'][0]/q['crease'][0])             # floor points share the bonnet's y so the fascias stay flat
    r = np.vstack([np.c_[u[:-1], np.full(len(u)-1, q['sill'][1])], a, b[1:]])
    return r
def plan(x, y):       # plan-view curvature of nose and tail
    return x - .20*(max(0, (x-1.3)/.98)**2)*np.abs(y)**2.2 + .10*(max(0, (-1.6-x)/.65)**2)*np.abs(y)**2.2

def body():
    xs = np.r_[np.linspace(2.28, -2.25, 150)]
    secs = [np.c_[plan(x, s[:, 0]), s] for x in xs for s in [section(x)]]
    def cap(s, sign, r=.055, k=5):                     # rounded edge towards the fascia
        zc = (s[:, 2].max() + s[:, 2].min())/2; out = []
        for a in np.linspace(0, math.pi/2, k+1)[1:]:
            q = s.copy(); d = r*(1-math.cos(a))
            q[:, 1] = np.maximum(0, s[:, 1] - d*(s[:, 1]/s[:, 1].max()))
            h = (s[:, 2].max()-s[:, 2].min())/2; q[:, 2] = zc + (s[:, 2]-zc)*(1-d/h); q[:, 0] += sign*r*math.sin(a)
            out.append(q)
        return out
    rows = cap(secs[0], 1)[::-1] + secs + cap(secs[-1], -1)
    n = len(rows[0]); V = np.vstack(rows).tolist(); F = []
    for i in range(len(rows)-1):
        for j in range(n-1): F.append((i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j))
    m = n//2                                             # close the fascias: zip lower and upper half
    for r in (0, len(rows)-1):
        lo, hi = 0, n-1
        while hi-lo > 1:
            if hi-lo == 2: F.append((r*n+lo, r*n+lo+1, r*n+hi)); break
            F.append((r*n+lo, r*n+lo+1, r*n+hi-1, r*n+hi)); lo += 1; hi -= 1
    A = np.array(V); lim = np.interp
    def carbon(f):
        c = A[list(f)].mean(0); return c[2] < np.interp(c[0], [-2.3, -1.75, -1.6, -.9, .9, 1.8, 2.4], [.455, .44, .30, .205, .195, .20, .20])
    k = len(V); FM = [1 if carbon(f) else 0 for f in F]
    V += [[a, -b, c] for a, b, c in V]; F += [tuple(k+i for i in f[::-1]) for f in F]
    o = mesh_obj('Body', V, F, [PAINT, CARBON], FM+FM); fix_normals(o); return o

B = body()
ref = B.copy(); ref.data = B.data.copy(); ref.name = 'ref'; bpy.context.collection.objects.link(ref)
def corner_tree(o):
    me = o.data; return BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
REFT = corner_tree(ref); RVN = np.array([v.normal[:] for v in ref.data.vertices]); RP = [p.vertices[:] for p in ref.data.polygons]
RCO = np.array([v.co[:] for v in ref.data.vertices])
def side(x, z, s=1):      # surface point seen from the side
    h = REFT.ray_cast(Vector((x, 2*s, z)), Vector((0, -s, 0))); return h[0], h[1]
def top(x, y):
    h = REFT.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1))); return h[0], h[1]
def front(y, z, s=1):
    h = REFT.ray_cast(Vector((4*s, y, z)), Vector((-s, 0, 0))); return h[0], h[1]

parts = []; cutters = []; lenses = []
def both(pts, **k): return [pts, [(-p[0], p[1]) for p in pts]]
def cut(o): cutters.append(o); return o
FA, RA = 1.38, -1.32; RF, RR = .345, .36
for x, r in ((FA, RF+.038), (RA, RR+.042)):               # wheel arches
    for s in (1, -1):
        a = np.linspace(0, 2*math.pi, 72, endpoint=False)
        cut(prism('arch', [(x+r*math.cos(t), .345+r*math.sin(t)) for t in a], 'y', s*.62, s*1.3, DARK))
# front fascia intakes
for p in both([(.40,.165),(.80,.175),(.835,.30),(.62,.315),(.46,.275)]): cut(prism('in', p, 'x', 1.98, 2.6, DARK, .012))
cut(prism('in', [(-.34,.165),(.34,.165),(.40,.27),(.27,.335),(-.27,.335),(-.40,.27)], 'x', 2.05, 2.6, DARK, .012))
# headlights
HL = [(.50,.385),(.60,.375),(.86,.445),(.875,.50),(.80,.505),(.56,.42)]
for p in both(HL): cut(prism('hl', p, 'x', 1.78, 2.6, DARK, .006))
# side intake behind the door
for s in (1, -1): cut(prism('si', [(-.42,.30),(-.80,.33),(-.86,.60),(-.70,.655),(-.50,.50)], 'y', s*.72, s*1.2, DARK, .015))
# rear light panel + diffuser tunnel
cut(prism('rp', [(-.80,.60),(.80,.60),(.78,.735),(-.78,.735)], 'x', -2.24, -2.6, DARK, .02))
cut(prism('df', [(-.72,.10),(.72,.10),(.66,.40),(-.66,.40)], 'x', -1.95, -2.6, DARK, .02))
for p in both([(.17,.0),(.42,.0),(.36,.0)]): pass
# bonnet vents
for s in (1, -1): cut(prism('hv', [(1.50,s*.20),(1.24,s*.42),(1.15,s*.42),(1.36,s*.16)], 'z', .635, 1.0, DARK, .008))

def boolean(o, c, op='DIFFERENCE'):
    m = o.modifiers.new('x', 'BOOLEAN'); m.operation = op; m.object = c; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'; apply_mods(o)
def patch(c, m, off=-.002):                               # piece of the original skin inside a cutter
    r = ref.copy(); r.data = ref.data.copy(); bpy.context.collection.objects.link(r); r.data.materials.clear(); r.data.materials.append(PAINT)
    boolean(r, c, 'INTERSECT'); bm = bmesh.new(); bm.from_mesh(r.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if REFT.find_nearest(f.calc_center_median())[3] > 1e-4], context='FACES')
    for v in bm.verts: h = REFT.find_nearest(v.co); v.co += h[1]*off
    bm.to_mesh(r.data); bm.free(); r.data.materials.clear(); r.data.materials.append(m); r.data.polygons.foreach_set('material_index', [0]*len(r.data.polygons)); r.name = 'patch'; return r
for c in cutters:
    if c.name.startswith('hl'): parts.append(patch(c, LENS))
for c in cutters: boolean(B, c)
for c in cutters: bpy.data.objects.remove(c)

# ---------------------------------------------------------------- canopy
CX = np.array([1.22, .95, .6, .2, -.2, -.6, -1.0, -1.45, -1.9, -2.12])
base_y = [.64,.70,.755,.785,.79,.77,.70,.58,.42,.32]; base_z = [.62,.63,.64,.65,.66,.68,.72,.77,.80,.80]
beltY  = [.62,.67,.72,.745,.745,.72,.645,.52,.38,.29]; beltZ = [.66,.72,.755,.775,.79,.815,.85,.88,.88,.86]
edgeY  = [.57,.575,.565,.55,.535,.51,.465,.41,.33,.26]; edgeZ = [.672,.80,.94,1.045,1.07,1.05,1.0,.93,.885,.865]
railY  = [.50,.505,.495,.48,.465,.44,.395,.34,.27,.21]; railZ = [.68,.818,.965,1.078,1.105,1.085,1.03,.95,.892,.868]
midZ   = [.692,.845,1.0,1.118,1.148,1.125,1.06,.965,.895,.87]
o_ = np.argsort(CX); ip = lambda v: Akima1DInterpolator(CX[o_], np.array(v)[o_], method='makima')
C = [(ip(a), ip(b)) for a, b in ((base_y, base_z), (beltY, beltZ), (edgeY, edgeZ), (railY, railZ))] + [(lambda x: 0., ip(midZ))]
def canopy():
    xs = np.linspace(1.22, -2.12, 120); V = []; F = []; M = []; n = None
    for x in xs:
        p = [(float(a(x)), float(b(x))) for a, b in C]
        a = seg(p[:3], 13); b = seg(p[2:4], 4); c = seg(p[3:], 13, c0=np.array(p[3])-np.array(p[2]) and None or 'natural', c1=(-1, 0)) if 0 else seg(p[3:4]+[(p[3][0]*.5, p[3][1]+(p[4][1]-p[3][1])*.76)]+p[4:], 13, c1=(-1, 0))
        s = np.vstack([a, b[1:], c[1:]]); n = len(s); wf = max(0, (x-.1)/1.12)**1.0
        V += [(x - .62*wf*q[0]**2, q[0], q[1]) for q in s]
    for i in range(len(xs)-1):
        xm = (xs[i]+xs[i+1])/2
        for j in range(n-1):
            F.append((i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j))
            if j < 12: m = 1 if (-.95 < xm < .98 and j >= 3 and not -.36 < xm < -.31) else (2 if xm < -.95 else 0)
            elif j < 15: m = 0
            else: m = 1 if xm > .24 else (0 if xm > -.62 else 1 if xm > -1.0 else 2)
            M.append(m)
    k = len(V); V += [(a, -b, c) for a, b, c in V]; F += [tuple(k+i for i in f[::-1]) for f in F]; M = M+M
    o = mesh_obj('Canopy', V, F, [PAINT, GLASS, CARBON], M); fix_normals(o)
    return o
K = canopy(); parts.append(K)
KT = corner_tree(K)
# engine cover louvres
for i in range(5):
    x = -1.12-.13*i; w = float(ip(railY)(x))*.95; z = KT.ray_cast(Vector((x, 0, 3)), Vector((0, 0, -1)))[0].z
    zz = KT.ray_cast(Vector((x, w*.9, 3)), Vector((0, 0, -1)))[0].z
    ys = np.linspace(-w, w, 9); V = []
    for y in ys:
        zq = z + (zz-z)*(y/(w*.9))**2
        V += [(x+.05, y, zq-.004), (x-.055, y, zq+.026), (x-.055, y, zq+.014), (x+.05, y, zq-.02)]
    F = [(i*4+a, i*4+(a+1) % 4, i*4+4+(a+1) % 4, i*4+4+a) for i in range(8) for a in range(4)] + [(3,2,1,0), (32,33,34,35)]
    o = mesh_obj('louvre', V, F, [CARBON], smooth=False); fix_normals(o); parts.append(o)

# ---------------------------------------------------------------- panel gaps (dark ribbons on the skin)
def gap(points, proj, w=.0042):
    P = np.array(points, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    cs = PchipInterpolator(d, P); P = cs(np.linspace(0, d[-1], max(12, int(d[-1]/.02)))); L = []
    for p in P:
        c, n = proj(*p)
        if c: L.append((np.array(c), np.array(n)))
    V = []; F = []
    for i, (c, n) in enumerate(L):
        t = L[min(i+1, len(L)-1)][0] - L[max(i-1, 0)][0]; b = np.cross(t, n); b /= np.linalg.norm(b)+1e-9
        V += [c+b*w/2+n*.0009, c-b*w/2+n*.0009]
        if i: F.append((2*i-2, 2*i-1, 2*i+1, 2*i))
    o = mesh_obj('gap', V, F, [DARK])
    if len(F) and o.data.polygons[0].normal.dot(Vector(L[0][1])) < 0: o.data.flip_normals()
    parts.append(o)
for s in (1, -1):
    sd = lambda x, z, s=s: side(x, z, s); tp = lambda x, y, s=s: top(x, s*y)
    gap([(.86,.70),(.84,.60),(.76,.40),(.70,.22),(.60,.175),(0,.17),(-.36,.18),(-.40,.27)], sd)
    gap([(-.47,.53),(-.60,.66),(-.62,.72)], sd)
    gap([(1.93,.66),(1.66,.69),(1.30,.685),(1.02,.66)], tp)
    gap([(1.93,.0),(1.94,.34),(1.93,.66)], tp)
    gap([(1.79,.555),(1.86,.48),(1.90,.40),(1.86,.30)], sd)
    gap([(-1.70,.79),(-1.80,.60),(-1.84,.44),(-1.80,.28)], sd)
# ---------------------------------------------------------------- aero and details
def splitter(z, dx, y0, m, th=.014):
    ys = np.linspace(-y0, y0, 41); f = [(float(plan(2.28, y))+dx-.06*max(0, abs(y)-.7)/.2, y) for y in ys]
    return prism('split', f + [(1.55, y0), (1.55, -y0)], 'z', z, z+th, m, .004)
parts.append(splitter(.088, .115, .93, CARBON))
for s in (1, -1):
    parts.append(prism('skirt', [(.92,s*.90),(.7,s*.97),(-.70,s*.985),(-.88,s*.94),(-.88,s*.7),(.92,s*.7)], 'z', .085, .105, CARBON, .004))
    parts.append(prism('canard', [(2.02,.30),(1.80,.345),(1.80,.355),(2.02,.308)], 'y', s*.90, s*1.0, CARBON, taper=.8))
    for y in (.45, .62, .78): parts.append(prism('slat', [(2.22,y*s-.004),(2.02,y*s-.004),(2.02,y*s+.004),(2.22,y*s+.004)], 'z', .165, .30, CARBON))
for i in range(3): parts.append(prism('grille', [(2.14,.20+.042*i),(2.24,.195+.042*i),(2.24,.20+.042*i),(2.14,.212+.042*i)], 'y', -.36, .36, CARBON))
for y in np.linspace(-.55, .55, 7): parts.append(prism('fin', [(-1.95,.12),(-2.36,.18),(-2.34,.36),(-2.0,.34)], 'y', y-.005, y+.005, CARBON))
parts.append(prism('diff', [(-1.62,.125),(-2.36,.36),(-2.36,.372),(-1.62,.14)], 'y', -.70, .70, CARBON))
# headlight internals: twin light blades
for s in (1, -1):
    for dz, dx, y0, y1 in ((0, 0, .565, .865), (-.030, .0, .60, .86)):
        pts = []
        for t in np.linspace(0, 1, 14):
            y = y0+(y1-y0)*t; z = .405+dz+.078*t+.012*t*t + (0.0 if dz == 0 else .006); h = front(s*y, max(.39, z)); pts.append((h[0].x-.035, s*y, z))
        parts.append(tube('led', pts, .0052 if dz == 0 else .0036, HEAD, 6))
    for y in (.63, .71, .79):
        h = front(s*y, .43+(y-.6)*.2); c = h[0]; a = np.linspace(0, 2*math.pi, 20, endpoint=False)
        parts.append(prism('proj', [(s*y+.017*math.cos(t), .418+(y-.6)*.24+.013*math.sin(t)) for t in a], 'x', c.x-.10, c.x-.055, CHROME, .003))
# tail light bar
def bar(z, r, y1, m, off):
    pts = []
    for y in np.linspace(-y1, y1, 41): h = front(y, z, -1); pts.append((h[0].x+off, y, z + .012*abs(y/y1)**4))
    parts.append(tube('tl', pts, r, m, 8))
bar(.695, .0085, .755, TAIL, .012); bar(.665, .0035, .72, TAIL, .014)
for s in (1, -1):
    for k in range(5):
        y = s*(.70-.035*k); h = front(y, .64, -1); parts.append(prism('tb', [(y-.010,.625),(y+.010,.625),(y+.013*1,.65),(y-.007,.65)], 'x', h[0].x+.004, h[0].x+.02, TAIL, .001))
# exhausts
for y in (-.11, .11):
    a = np.linspace(0, 2*math.pi, 32, endpoint=False); ring = []
    for x, r in ((-2.20,.058),(-2.40,.062),(-2.405,.058),(-2.40,.052),(-2.2,.050)): ring.append([(x, y+r*math.cos(t), .475+r*math.sin(t)) for t in a])
    V = sum(ring, []); F = [(i*32+k, i*32+(k+1) % 32, i*32+32+(k+1) % 32, i*32+32+k) for i in range(4) for k in range(32)] + [tuple(range(128, 160))]
    o = mesh_obj('ex', V, F, [CHROME, DARK], [0]*96+[1]*33); fix_normals(o); parts.append(o)
# rear wing
def foil(c, th, camber, n=14):
    t = (1-np.cos(np.linspace(0, math.pi, n)))/2; h = th*5*(.2969*np.sqrt(t)-.126*t-.3516*t**2+.2843*t**3-.1036*t**4)*c; m = -camber*4*t*(1-t)*c
    return [(c*a, b) for a, b in zip(t, m+h)] + [(c*a, b) for a, b in list(zip(t, m-h))[-2:0:-1]]
def wing(x0, z0, span, c, ang, m):
    P = foil(c, .11, .06); V = []; ys = np.linspace(-span/2, span/2, 25); n = len(P); ca, sa = math.cos(ang), math.sin(ang)
    for y in ys:
        k = 1-.18*abs(y/(span/2))**3; dz = -.035*abs(y/(span/2))**2.5
        for a, b in P: a *= k; V.append((x0-a*ca-b*sa*0, y, z0+a*sa+b*ca+dz))
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(24) for j in range(n)] + [tuple(range(n)), tuple(range(24*n, 25*n))]
    o = mesh_obj('wing', V, F, [m]); fix_normals(o); shade_auto(o, 40); parts.append(o)
wing(-1.93, 1.115, 1.72, .30, .16, CARBON)
for s in (1, -1):
    parts.append(prism('end', [(-1.88,1.02),(-2.24,1.03),(-2.27,1.19),(-2.18,1.20),(-1.92,1.12)], 'y', s*.862, s*.874, PAINT, .003))
    parts.append(prism('strut', [(-1.76,.84),(-1.93,.84),(-2.06,1.09),(-2.06,1.15),(-2.0,1.165),(-1.95,1.10)], 'y', s*.40, s*.415, CARBON, .003))
# mirrors
for s in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14); o = bpy.context.object
    o.scale = (.075, .105, .052); o.location = (.62, s*.985, .875); o.rotation_euler = (0, .12, s*-.1); bpy.ops.object.transform_apply()
    o.data.materials.append(PAINT); o.data.materials.append(GLASS)
    for p in o.data.polygons: p.use_smooth = True
    for v in o.data.vertices:
        if v.co.x < .59: v.co.x = .59
    for p in o.data.polygons:
        if all(o.data.vertices[i].co.x < .5901 for i in p.vertices): p.material_index = 1; p.use_smooth = False
    o.name = 'mirror'; parts.append(o)
    parts.append(tube('stalk', [(.66, s*.74, .775), (.65, s*.84, .82), (.64, s*.93, .858)], [.016, .011, .012], CARBON, 8))
# arch lips
for x, r in ((FA, RF+.038), (RA, RR+.042)):
    for s in (1, -1):
        pts = []
        for t in np.linspace(-.42, math.pi+.42, 48):
            c, n = side(x+(r+.004)*math.cos(t), .345+(r+.004)*math.sin(t), s)
            if c: pts.append(tuple(c + n*.001))
        if len(pts) > 5: parts.append(tube('lip', pts, .0085, CARBON, 6))
# roof scoop, wiper, badge-free nose blade


# ---------------------------------------------------------------- wheel (axis Y, outer side +Y)
def lathe(prof, m, seg=64, closed=True, name='lathe'):
    n = len(prof); V = []; F = []
    for k in range(seg):
        a = k/seg*2*math.pi; V += [(r*math.cos(a), y, r*math.sin(a)) for r, y in prof]
    for k in range(seg):
        q = (k+1) % seg
        for i in range(n if closed else n-1): F.append((k*n+i, k*n+(i+1) % n, q*n+(i+1) % n, q*n+i))
    o = mesh_obj(name, V, F, [m]); fix_normals(o); shade_auto(o, 38); return o
def wheel(R, W):
    w = []; h = W/2; r = R-.075
    w.append(lathe([(r,-h+.02),(r+.03,-h),(R-.018,-h+.004),(R-.003,-h+.03),(R,-h+.05)] + sum([[(R,y-.005),(R-.007,y-.004),(R-.007,y+.004),(R,y+.005)] for y in np.linspace(-h+.09, h-.09, 4)], []) + [(R,h-.05),(R-.003,h-.03),(R-.018,h-.004),(r+.03,h),(r,h-.02)], TYRE, 72, True, 'tyre'))
    w.append(lathe([(r+.002,h-.02),(r+.004,h-.008),(r-.010,h-.006),(r-.016,h-.022),(r-.030,h-.045),(r-.034,-h+.03),(r+.002,-h+.02)], RIM, 72, False, 'barrel'))
    ns = 10
    for k in range(ns):                                   # split double spokes
        for d in (-1, 1):
            a0 = k/ns*2*math.pi + d*.05; a1 = k/ns*2*math.pi + d*.155; V = []
            for t in np.linspace(0, 1, 7):
                rr = .045+(r-.012-.045)*t; a = a0+(a1-a0)*t**1.4; wd = .013-.004*t; y = h-.062+.045*t**1.8; dp = .034-.014*t
                c = np.array([math.cos(a), math.sin(a)]); q = np.array([-c[1], c[0]])
                for u, yy in ((-1, y-.006), (-.45, y), (.45, y), (1, y-.006), (.9, y-dp), (-.9, y-dp)):
                    p = c*rr+q*u*wd; V.append((p[0], yy, p[1]))
            F = [(i*6+j, i*6+(j+1) % 6, i*6+6+(j+1) % 6, i*6+6+j) for i in range(6) for j in range(6)]
            o = mesh_obj('spoke', V, F, [RIM]); fix_normals(o); shade_auto(o, 30); w.append(o)
    w.append(lathe([(0,h-.052),(.028,h-.052),(.034,h-.056),(.034,h-.066),(.062,h-.066),(.064,h-.10),(0,h-.10)], RIM, 32, False, 'hub'))
    w.append(lathe([(0,h-.047),(.02,h-.047),(.022,h-.053)], CALIPER, 24, False, 'cap'))
    w.append(lathe([(.09,h-.125),(r-.05,h-.125),(r-.05,h-.155),(.09,h-.155)], DISC, 56, True, 'disc'))
    return join(w, 'w')
WF = wheel(RF, .26); WF.name = 'WheelF'; WRr = wheel(RR, .32); WRr.name = 'WheelR'
cal = []
for x, r, h in ((FA, RF, .13), (RA, RR, .16)):
    for s in (1, -1):
        rr = r-.075; a = np.linspace(-.42, .42, 9) + (math.pi if x > 0 else 0)
        P = [((rr-.028)*math.cos(t), (rr-.028)*math.sin(t)) for t in a] + [((rr-.105)*math.cos(t), (rr-.105)*math.sin(t)) for t in a[::-1]]
        yc = .985-.13-.14 if x > 0 else 1.0-.16-.14
        cal.append(prism('Caliper', [(x+p[0], .345+p[1]) for p in P], 'y', s*(yc+.01+h-.0), s*(yc+h-.075), CALIPER, .006))
parts += cal

# ---------------------------------------------------------------- clean shading after booleans
def finish(o):
    me = o.data; me.calc_loop_triangles()
    vn = np.array([v.normal[:] for v in me.vertices]); out = np.zeros((len(me.loops), 3))
    cn = np.array([c.vector[:] for c in me.corner_normals])
    pi = [i for i, m in enumerate(me.materials) if m.name in ('Paint', 'Carbon')]
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if p.material_index in pi:
                h = REFT.find_nearest(co); f = RP[h[2]]; w = 1/(np.linalg.norm(RCO[list(f)]-np.array(h[0]), axis=1)+1e-5)
                n = (RVN[list(f)]*w[:, None]).sum(0); n /= np.linalg.norm(n)
                out[li] = n
            else: out[li] = p.normal[:]
    me.normals_split_custom_set(out.tolist())
finish(B)
bpy.data.objects.remove(ref)
CAR = join([B]+parts, 'Body')
# bake ambient occlusion to vertex colours (Cycles)
if not PREVIEW:
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 48
    bpy.ops.mesh.primitive_plane_add(size=20); ground = bpy.context.object; ground.data.materials.append(DARK)
    wh = []
    for W, x, y in ((WF, FA, .985-.13), (WRr, RA, 1.0-.16)):
        for sg in (1, -1):
            q = W.copy(); bpy.context.collection.objects.link(q); q.location = (x, sg*y, .345 if x > 0 else .36); q.rotation_euler = (0, 0, 0 if sg > 0 else math.pi); wh.append(q)
    WF.hide_render = WRr.hide_render = True
    s.render.bake.target = 'VERTEX_COLORS'
    wd = bpy.data.worlds.new('a'); s.world = wd; wd.light_settings.distance = 1.2
    for o in (CAR,):
        a = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a; active(o); bpy.ops.object.bake(type='AO')
    for q in wh: bpy.data.objects.remove(q)
    bpy.data.objects.remove(ground); WF.hide_render = WRr.hide_render = False
    tri = sum(len(p.vertices)-2 for p in CAR.data.polygons); print('tris', tri, [sum(len(p.vertices)-2 for p in w.data.polygons) for w in (WF, WRr)])
    export(os.path.join(RAW, 'car.glb'), [CAR, WF, WRr])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAW, 'car.blend'))
# preview
for W, x, y in ((WF, FA, .985-.13), (WRr, RA, 1.0-.16)):
    for sg in (1, -1):
        q = W.copy(); bpy.context.collection.objects.link(q); q.location = (x, sg*y, .345 if x > 0 else .36); q.rotation_euler = (0, 0, 0 if sg > 0 else math.pi)
    W.hide_render = True
bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; g.data.materials.append(mat('gr', (.12, .12, .12), 0, .35))
studio()
d = os.environ.get('SHOTS', RAW)
shot(d+'/car_f.png', (5.2, 3.6, 1.35), (.1, 0, .5), 55)
shot(d+'/car_r.png', (-5.0, 3.4, 1.7), (-.1, 0, .5), 55)
shot(d+'/car_s.png', (0, 8, 1.0), (0, 0, .5), 58)
