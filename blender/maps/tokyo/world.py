"""Tokyo static world: terrain, road, barriers, tunnel, expressway, suspension bridge; city.py adds buildings and landmarks. Writes world.glb, track.json, place.json (props, lamps)."""
from geo import *
from scipy.spatial import Delaunay
import time; t0 = time.time(); reset(); materials(); G = Geo(); rng = np.random.default_rng(7); PLACE = {}
def place(k, x, y, z, yaw=0., sc=1.): PLACE.setdefault(k, []).append((float(x), float(y), float(z), float(yaw), float(sc)))
yawT = YAWT; tri2 = lambda A, B, C: np.stack([A, B, C, A], 1)
# ------------------------------------------------------------------ ground: sparse Delaunay surface, dense only on the park hill and along the quays
pts = []; zs = []
def row(i, lats): 
    for l, dz in lats:
        for sg in (1, -1):
            p = P[i, :2]+LN[i, :2]*l*sg
            if tree.query(p)[0] > l-.4 and shore(*p) > 2: pts.append(p); zs.append(P[i, 2]+bank[i]*np.clip(l*sg, -13, 13)+dz if dz is not None else np.nan)
STOP = {tu[0]-1, tu[0], tu[1], tu[1]+1}
for i in sorted({i for i in range(0, N, 4)}-{s+d for s in STOP for d in (-1, 0, 1)} | STOP):
    if GRADE[i] or TUN[i]: row(i, ((0, -.6), (8, -.6), (13.65, -.16), (16, -.38)) if not TUN[i] else ((0, None), (8, None), (13.65, None), (17, None)))
def add(a, b, c, d, s, cond):
    X, Y = np.meshgrid(np.arange(a, b, s), np.arange(c, d, s*.866), indexing='ij'); X = X+(np.arange(X.shape[1]) % 2)*s/2; q = np.stack([X.ravel(), Y.ravel()], 1)+rng.uniform(-.2, .2, (X.size, 2))*s; q = q[cond(q[:, 0], q[:, 1], tree.query(q)[0]) & (shore(q[:, 0], q[:, 1]) > 3)]; q = q[cKDTree(np.array(pts)).query(q)[0] > s*.6]; pts.extend(q); zs.extend([np.nan]*len(q))
add(-900, -330, -330, 260, 9, lambda x, y, d: d > 15); add(-1000, 1100, -330, 700, 38, lambda x, y, d: d > 17); add(-1800, 1800, -400, 1600, 150, lambda x, y, d: d > 60); add(-6000, 6000, -400, 6000, 900, lambda x, y, d: d > 400); add(-900, 400, -1800, -1200, 60, lambda x, y, d: d > 100)
ln = lambda a, b, s: np.linspace(a, b, max(2, int(np.hypot(*np.subtract(b, a))/s)))
W_, E_, HD = INLET; SH = [ln((-6000, QUAY_Y), (-900, QUAY_Y), 400), ln((-900, QUAY_Y), (W_, QUAY_Y), 14), ln((W_, QUAY_Y), (W_, HD), 20), ln((W_, HD), (E_, HD), 20), ln((E_, HD), (E_, QUAY_Y), 20), ln((E_, QUAY_Y), (1000, QUAY_Y), 20), ln((1000, QUAY_Y), (6000, QUAY_Y), 400)]; SHN = [(0, 1), (0, 1), (-1, 0), (0, 1), (1, 0), (0, 1), (0, 1)]
for l_, n in zip(SH, SHN): q = l_+np.array(n)*1.6; q = q[cKDTree(np.array(pts)).query(q)[0] > 3]; pts.extend(q); zs.extend([np.nan]*len(q))
a_ = np.linspace(0, 2*math.pi, 60, endpoint=False); q = np.c_[-250+188*2.6*np.cos(a_), -1500+188*np.sin(a_)]; pts.extend(q); zs.extend([3.]*60)
pts = np.array(pts); zs = np.array(zs); m = np.isnan(zs); zs[m] = ground(*pts[m].T); X3 = np.c_[pts, zs]; F = Delaunay(pts).simplices; c = pts[F].mean(1); el = np.linalg.norm(pts[F]-np.roll(pts[F], 1, 1), axis=2).max(1); F = F[(shore(c[:, 0], c[:, 1]) > .2)]; A, B, C = [X3[F[:, k]] for k in range(3)]; fn = np.cross(B-A, C-A); fl = fn[:, 2] < 0; F[fl] = F[fl][:, ::-1]; fn[fl] *= -1
di, ii = tree.query(pts); core = np.abs(latof(pts[:, 0], pts[:, 1], ii)) < 13.8; inT, outT = core & TUN[ii] & (di < 13.8), core & ~TUN[ii] & (di < 13.8); F_ok = ~(inT[F].any(1) & outT[F].any(1)); F, fn = F[F_ok], fn[F_ok]; vn = np.zeros_like(X3); [np.add.at(vn, F[:, k], fn) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1, keepdims=True); from scipy.interpolate import LinearNDInterpolator
surf = LinearNDInterpolator(pts, zs); TZ = lambda x, y: float(surf(np.array([[x, y]]))[0]); print('terrain tris', len(F))
GX, GY = np.arange(-1100, 1201, 4.), np.arange(-700, 1001, 4.); mx, my = np.meshgrid(GX, GY, indexing='ij'); GH = ground(mx, my)
for l_, n in zip(SH, SHN):                                 # quay walls with a kerb
    a, b = l_[:-1], l_[1:]; n = np.array(n, float); s = np.array([n[1], -n[0]]); fwd = (b-a)@s > 0
    a, b = np.where(fwd[:, None], a, b), np.where(fwd[:, None], b, a); g = level(a[:, 0], a[:, 1])+.35; o = np.zeros(len(a)); G.quads('Concrete', np.stack([np.c_[b, o-3], np.c_[a, o-3], np.c_[a, g], np.c_[b, g]], 1)[:, ::-1], np.zeros((len(a), 4, 2)))
    G.quads('Concrete', np.stack([np.c_[a, g], np.c_[a+n*2.2, g], np.c_[b+n*2.2, g], np.c_[b, g]], 1)[:, ::-1], np.zeros((len(a), 4, 2))) if abs(a[0, 0]) < 1500 else 0
# ------------------------------------------------------------------ road
TK = np.clip(1-np.minimum(np.abs(idx-tu[0]), np.abs(idx-tu[1]))/14, 0, 1); SKY = np.where(TUN, .06+.7*TK**1.6, 1.); rows = np.arange(N+1); prof = [(13.6,-.10),(11.7,-.015),(11.2,0),(8.4,0),(5.6,0),(2.8,0),(0,0),(-2.8,0),(-5.6,0),(-8.4,0),(-11.2,0),(-11.7,-.015),(-13.6,-.10)]
def road_cd(i, L):
    p = np.stack([at(i, np.full(len(i), l), z) for l, z in L], 1); q = p.reshape(-1, 3); n = np.tile([0, 0, 1.], (len(q), 1)); j = np.repeat(i % N, len(L)); sk = np.where(TUN[j], SKY[j], np.maximum(.55, G.sky(q, n)**.6)); return np.stack([np.where(TUN[j], 0, G.moon(q, n)), sk, np.abs(K[j])*40, np.where(TUN[j], TK[j]*.3, 1-(1-G.light(q, n))**1.8)], -1).reshape(len(i), len(L), 4)
ROAD_LATER = lambda: [G.strip('Road', rows[a:a+241], prof, uvw=[l for l, _ in prof], cdf=road_cd, tag=str(a//240)) for a in range(0, N, 240)]
# kerbs on corner insides
for sg in (1, -1):
    for a, b in runs((sg*K > 1/170) & (GRADE | SKIRT)):
        i = np.arange(max(0, a-8), min(N, b+8)); pr = [(sg*l, z) for l, z in ((10.75,.004),(11.0,.05),(11.6,.075),(11.75,.0))][::sg*-1]; n0 = len(G.B); G.strip('Curb', i, pr); B_ = G.B[n0]; k = len(pr)-1; B_['cd'] = np.stack([np.ones((len(i)-1, k, 4)), np.broadcast_to(((i[:-1]//1) % 2)[:, None, None], (len(i)-1, k, 4)), np.ones((len(i)-1, k, 4)), np.full((len(i)-1, k, 4), .45)], -1).reshape(-1, 4, 4)
# ------------------------------------------------------------------ barriers
PARK = (idx > 545) & (idx < tu[0]); city_ = GRADE & ~PARK; S2 = lambda a, b, s=2: np.unique(np.r_[np.arange(a, b, s), b])
for a, b in runs(city_ | SKIRT):                            # concrete barrier with a light line along the neon street
    b = min(b, N)
    for sg in (-1, 1): G.strip('Concrete', S2(a, b), [(sg*l, z) for l, z in ((12.45,-.2),(12.45,.10),(12.52,.35),(12.55,.92),(12.80,.92),(12.95,-.2))], flip=sg > 0)
for a, b in runs(PARK):                                     # white Japanese guard rail
    for sg in (-1, 1): G.strip('White', S2(a, b), [(sg*l, z) for l, z in ((12.55,.40),(12.49,.47),(12.55,.56),(12.49,.65),(12.55,.74),(12.62,.72),(12.62,.42))], flip=sg > 0); i = np.arange(a, b, 2); G.box('white', at(i, np.full(len(i), sg*12.72), .25), [[.07, .07, .52]], yawT[i], faces='xXyYZ')
def edge_line(a, b, col, lat=12.5, z=.95, h=.05): [G.strip('NeonPaint', S2(a, b), [(sg*(lat+.05), z), (sg*(lat+.05), z+h), (sg*(lat+.2), z+h)], flip=sg > 0, col=col) for sg in (-1, 1)]
edge_line(20, Z_NEON[1], 'cyan'); edge_line(1855, N, 'cyan')
# ------------------------------------------------------------------ tunnel
u0, u1 = tu[0]-1, tu[1]+1; R_ = 12.95; arch = [(R_, -.2), (R_, 1.05), (R_, 2.6)]+[(R_*math.cos(a), 2.6+5.4*math.sin(a)) for a in np.linspace(0, math.pi, 17)[1:-1]]+[(-R_, 2.6), (-R_, 1.05), (-R_, -.2)]
tcd = lambda i, L: np.stack([np.zeros((len(i), len(L))), np.repeat(SKY[i % N][:, None], len(L), 1), np.ones((len(i), len(L))), np.zeros((len(i), len(L)))], -1); G.strip('TunnelWall', S2(u0, u1), arch, cdf=tcd, smooth=True, flip=False)
i = np.arange(u0+3, u1-2, 6); [G.box('lwarm', at(i, np.full(len(i), sg*6.4), 7.), [[1.3, .16, .05]], yawT[i], m='Lamp', faces='zxXyY', lit=1.) for sg in (1, -1)]
for i, d in ((u0, -1), (u1, 1)):
    t_ = np.r_[T[i, :2], 0]*d; w = lambda q, f: np.array([at(i, l, z)+t_*f for l, z in q]); W2 = 21.; top = [(W2,3.6),(W2,9.6),(15,10.8),(8,11.4),(0,11.6),(-8,11.4),(-15,10.8),(-W2,9.6),(-W2,3.6)]; ring = [(l*1.09, z if z < 2.7 else 2.6+(z-2.6)*1.2) for l, z in arch]; prj = []
    for l, z in ring:
        a = math.atan2(z-1.2, l); s_ = W2/max(abs(math.cos(a)), 1e-6); s_ = min([s_]+[t2[0] for (l0, z0), (l1, z1) in zip(top[1:], top[2:-1]) for t2 in [np.linalg.solve([[math.cos(a), l0-l1], [math.sin(a), z0-z1]], [l0, z0-1.2])] if -1e-6 <= t2[1] <= 1+1e-6 and t2[0] > 0]); prj.append((s_*math.cos(a), 1.2+s_*math.sin(a)) if z > 1.3 else (math.copysign(W2, l), -1.5 if z < 0 else z))
    def band(a, b, fa, fb, m='Concrete', col=None, lit=None):
        A_, B_ = w(a, fa), w(b, fb); V = np.stack([A_[:-1], A_[1:], B_[1:], B_[:-1]], 1); G.quads(m, V if d > 0 else V[:, ::-1], np.zeros((len(V), 4, 2)), col, lit=lit)
    band(ring[::-1], prj[::-1], .5, .5, lit=.35); band(arch[::-1], ring[::-1], .95, .95, lit=.8); band(ring[::-1], ring[::-1], .5, .95); band(arch, arch, .95, 0); cor = [(-W2,-1.5)]+top[::-1]+[(W2,-1.5)]; cap = [(l*1.02, z+.5) for l, z in cor]; band(cor, cap, .75, .75); band(cap, cap, .75, -3); band(cor[::-1], cor[::-1], .75, .5)
    r2 = [(l*1.02, z if z < 2.7 else 2.6+(z-2.6)*1.02) for l, z in arch][2:-2]; r3 = [(l*1.012, z+.14) for l, z in r2]; band(r2[::-1], r3[::-1], .97, .97, 'NeonPaint', 'orng')
    G.lamp(at(i, np.array([-16., 16.]), 7.)+t_*6, .9, 9)
# ------------------------------------------------------------------ expressway: girder deck on T piers, parapet, sound walls, sodium lamps
EL = [(r[0], r[1]) for r in runs(VIA | BRI)][0]; e0, e1 = EL
for a, b in runs(VIA):
    a_, b_ = max(a-1, 0), b; G.strip('Concrete', S2(a_, b_, 4), [(-13.7,-.10),(-13.7,-.95),(-7.2,-1.25),(-6.2,-2.9),(6.2,-2.9),(7.2,-1.25),(13.7,-.95),(13.7,-.10)][::-1], flip=False)
    for sg in (-1, 1): G.strip('Concrete', S2(a_, b_), [(sg*l, z) for l, z in ((12.50,-.2),(12.50,.95),(12.85,.95),(13.7,.95),(13.7,-.1))], flip=sg > 0)
    i = np.arange(a+6, b-3, 18); g = np.array([max(TZ(*P[k, :2]) if shore(*P[k, :2]) > 2 else -3, -3) for k in i]); top_ = P[i, 2]-2.9; G.box('conc', np.c_[P[i, :2], (g-1+top_-2.2)/2], np.c_[np.full(len(i), 1.3), np.full(len(i), 1.9), (top_-2.2-g+1)/2], yawT[i], faces='xXyY'); 
    for sg in (-1, 1): pr = lambda la, z: np.c_[(P[i]+LN[i]*la)[:, :2], top_+z]; q = [pr(0, -2.4), pr(sg*7.6, -1.0), pr(sg*7.6, 0), pr(0, 0)]; [G.quads('NeonPaint', np.stack([x+T[i]*[1.25*f, 1.25*f, 0] for x in (q if f*sg < 0 else q[::-1])], 1), None, 'conc') for f in (-1, 1)]; G.quads('NeonPaint', np.stack([q[0]-T[i]*1.25, q[0]+T[i]*1.25, q[1]+T[i]*1.25, q[1]-T[i]*1.25], 1)[:, ::sg], None, 'conc')
    G.lamp(np.c_[P[i, :2], g+3], .25, 9)
for a, b in runs(SKIRT):                                    # ramp between retaining walls
    for sg in (-1, 1):
        i = S2(a-1 if a else 0, b+1); q = at(i, np.full(len(i), sg*13.6), -.1); bt = q.copy(); bt[:, 2] = level(q[:, 0], q[:, 1])-.6; V = np.stack([bt[:-1], bt[1:], q[1:], q[:-1]], 1); G.quads('Concrete', V if sg < 0 else V[:, ::-1], np.zeros((len(V), 4, 2)))
        G.strip('Concrete', i, [(sg*12.9,.9),(sg*13.6,.0)], flip=sg > 0)
SW = [(1440, 1545, -1), (1470, 1530, 1), (1600, 1660, -1), (1660, 1760, 1), (1745, 1806, -1), (1062, 1120, 1)]     # sound walls: (from, to, side)
for a, b, sg in SW:
    G.strip('NeonPaint', S2(a, b), [(sg*13.10,.95),(sg*13.10,3.0),(sg*12.95,3.9)], flip=sg > 0, col='sound'); G.strip('NeonPaint', S2(a, b), [(sg*13.05,3.9),(sg*13.18,3.0),(sg*13.18,.95)], flip=sg > 0, col='soundG'); i = np.arange(a, b+1, 2); G.box('lgrey', at(i, np.full(len(i), sg*13.08), 2.0), [[.07, .09, 1.05]], yawT[i], faces='xXyY'); G.beam('lgrey', at(i, np.full(len(i), sg*13.02), 3.0), at(i, np.full(len(i), sg*12.9), 3.95), .07, sides=3); G.strip('NeonPaint', S2(a, b), [(sg*13.09,1.25),(sg*13.09,1.42)], flip=sg > 0, col='sod')
for a, b in runs(VIA): edge_line(a, b, 'sod', 12.5, .60, .07)
# ------------------------------------------------------------------ suspension bridge
b0, b1 = br; tri = lambda i: np.r_[T[i, :2], 0]; Y0, Y1 = b0+int((b1-b0)*.20), b0+int((b1-b0)*.80); ZT = 66.; CL = 14.6
for sg in (-1, 1): G.strip('White', S2(b0-1, b1+1), [(sg*l, z) for l, z in ((12.50,-.2),(12.50,.80),(12.80,.86),(13.7,.5),(13.7,-1.0))], flip=sg > 0, tag=None); G.strip('NeonPaint', S2(b0-1, b1+1), [(sg*12.49,.52),(sg*12.49,.60)], flip=sg > 0, col='lcool')
G.strip('Concrete', S2(b0-1, b1+1, 4), [(-13.7,-1.0),(-13.7,-1.4),(13.7,-1.4),(13.7,-1.0)][::-1]); j = np.arange(b0, b1-4, 5)
for sg in (-1, 1):                                          # stiffening truss
    q = lambda k, z: at(k, np.full(len(k), sg*13.3), z); G.beam('brw', q(j, -1.5), q(j+5, -1.5), .28); G.beam('brw', q(j, -5.2), q(j+5, -5.2), .28); G.beam('brw', q(j, -1.5), q(j, -5.2), .16); G.beam('brw', np.where((j//5 % 2)[:, None], q(j, -1.5), q(j, -5.2)), np.where((j//5 % 2)[:, None], q(j+5, -5.2), q(j+5, -1.5)), .16)
G.beam('brw', at(j, np.full(len(j), 13.3), -5.2), at(j, np.full(len(j), -13.3), -5.2), .2)
for y in (Y0, Y1):                                          # portal towers, floodlit white
    c = P[y]; t_ = tri(y); L_ = LN[y]; yw = yawT[y]
    for sg in (-1, 1):
        for z0, z1, h0, h1 in ((-8, 6, 3.4, 3.0), (6, 30, 1.65, 1.5), (30, 50, 1.5, 1.4), (50, ZT+2, 1.4, 1.35)): cc = c[:2]+L_[:2]*sg*(15.9 if z0 > 0 else 15.); G.box('conc' if z0 < 0 else 'brw', [[*cc, (z0+z1)/2]], [[h0+1.2, h0, (z1-z0)/2]], yw, taper=h1/h0, faces='xXyY', lit=np.array([[.95, .95, .75, .75]]) if z0 > 0 else .5)
        G.box('brw', [[*(c[:2]+L_[:2]*sg*15.9), ZT+2.6]], [[1.7, 1.2, .8]], yw, lit=.9); G.box('lred', [[*(c[:2]+L_[:2]*sg*15.9), ZT+3.9]], [[.35, .35, .5]], yw)
    for z in (ZT-2, 43., 31.5): w_ = np.linspace(-1, 1, 9); bz = z-1.1-2.6*np.abs(w_)**3; X_ = c[:2]+L_[:2]*(w_*14.6)[:, None]; [G.quads('NeonPaint', np.stack([np.c_[X_[:-1]+t_[:2]*f*1.5, bz[:-1]], np.c_[X_[1:]+t_[:2]*f*1.5, bz[1:]], np.c_[X_[1:]+t_[:2]*f*1.5, np.full(8, z+1.4)], np.c_[X_[:-1]+t_[:2]*f*1.5, np.full(8, z+1.4)]], 1)[:, ::f], None, 'brw', lit=.9) for f in (1, -1)]; G.quads('NeonPaint', np.stack([np.c_[X_[:-1]-t_[:2]*1.5, bz[:-1]], np.c_[X_[1:]-t_[:2]*1.5, bz[1:]], np.c_[X_[1:]+t_[:2]*1.5, bz[1:]], np.c_[X_[:-1]+t_[:2]*1.5, bz[:-1]]], 1)[:, ::-1], None, 'brw', lit=.9); G.quads('NeonPaint', [[np.r_[X_[0]-t_[:2]*1.5, z+1.4], np.r_[X_[0]+t_[:2]*1.5, z+1.4], np.r_[X_[-1]+t_[:2]*1.5, z+1.4], np.r_[X_[-1]-t_[:2]*1.5, z+1.4]]], None, 'brw')
    G.box('conc', [[c[0], c[1], -2.5]], [[8., 22., 4.5]], yw, taper=.93); G.lamp(np.array([[*(c[:2]+L_[:2]*sg*17), c[2]+3] for sg in (1, -1)]), .8, 10)
def cable_z(k):
    k = np.asarray(k, float); mid = (Y0+Y1)/2; h = (Y1-Y0)/2; low = P[int(mid), 2]+3.2; zc = low+(ZT+1.8-low)*((k-mid)/h)**2; s0 = (Y0-k)/(Y0-b0); s1 = (k-Y1)/(b1-Y1); side = lambda s: (ZT+1.8)*(1-s)+(P[b0, 2]+2.0)*s-9*s*(1-s); return np.where(k < Y0, side(s0), np.where(k > Y1, side(s1), zc))
j = np.arange(b0, b1+1, 5)
for sg in (-1, 1):
    X_ = at(j, np.full(len(j), sg*15.), 0.); X_[:, 2] = cable_z(j); G.beam('brw', X_[:-1], X_[1:], .34, sides=5, lit=.6); k = [q for q in range(len(j)) if min(abs(j[q]-Y0), abs(j[q]-Y1)) > 3 and 0 < q < len(j)-1]; H_ = at(j[k], np.full(len(k), sg*13.9), .3); G.beam('brw', H_, X_[k], .07, sides=3, lit=.5)
    q = np.arange(b0+2, b1-1, 3); L_ = at(q, np.full(len(q), sg*15.), 0.); L_[:, 2] = cable_z(q)+.55; cs = np.array(['lgreen', 'lcool', 'cyan', 'lcool', 'pink', 'lwarm'])[(q//3) % 6 if False else np.minimum((np.abs(q-(b0+b1)/2)/(b1-b0)*2*3).astype(int), 2)*2]; [G.box(c_, L_[cs == c_], [[.26, .26, .26]], 0) for c_ in np.unique(cs)]
for k, sg_ in ((b0-6, -1), (b1+6, 1)): [G.box('conc', [[*(P[k, :2]+LN[k, :2]*sg*17.8), 9.]], [[9, 3.4, 13]], yawT[k], taper=.9) for sg in (-1, 1)]
# ------------------------------------------------------------------ lamps
def lampposts(I_, sides, kind, lat, h, reach, inten, hh):
    for k, i in enumerate(I_):
        for sg in sides(k):
            p = at(i, sg*lat, 0.); place(kind, p[0], p[1], p[2], math.atan2(-LN[i, 1]*sg, -LN[i, 0]*sg)); G.lamp(at(i, sg*(lat-reach), h), inten, hh)
gi = [i for a, b in runs(city_) for i in range(a+4, b-2, 16) if not I_CROSS-9 < i < I_CROSS+9 and abs(i-I_RAIL) > 7]; lampposts(gi, lambda k: (1, -1), 'lamp', 13.35, 8.6, 2.4, .85, 8.5)
lampposts(list(range(542, 596, 15)), lambda k: (1, -1), 'lamp', 13.35, 8.6, 2.4, .85, 8.5); lampposts(list(range(1006, 1058, 16)), lambda k: (1, -1), 'lamp', 13.35, 8.6, 2.4, .85, 8.5); lampposts([i for a, b in runs(VIA) for i in range(a+4, b-2, 15)]+list(range(1812, 1860, 15)), lambda k: (1 if k % 2 else -1,), 'sodium', 13.35, 9.2, 3.0, 1.15, 9.5); lampposts([i for i in range(b0+6, b1-4, 20)], lambda k: (1, -1), 'lampw', 13.35, 8.6, 2.4, .8, 8.5)
import city; city.build(G, place, TZ, rng)
if os.environ.get('DRY'): print('DRY quads', {m: sum(len(b['V']) for b in G.B if b['m'] == m) for m in {b['m'] for b in G.B}}, 'props', {k: len(v) for k, v in PLACE.items()}); sys.exit()
# ------------------------------------------------------------------ bake, export
G.bake_setup(GH, GX, GY, 4.); print('lamps', sum(len(l) for l in G.lamps), 'built', round(time.time()-t0, 1), flush=True); ROAD_LATER()
far = di > 420; near_ = np.where(~far)[0]; tc = np.ones((len(pts), 4)); tc[:, 3] = 0; q = X3[near_]; tc[near_] = np.c_[G.moon(q, vn[near_]), G.sky(q, vn[near_]), np.clip(1-(di[near_]-13)/9, 0, 1)*0+np.where(np.hypot(q[:, 0]+600, q[:, 1]+40) < 330, 0, 1), G.light(q, vn[near_])]; tc[inT, 3] = 0
A = X3[F]; V = np.concatenate([A, A[:, :1]], 1); c = A.mean(1); f_ = tree.query(c[:, :2])[0] > 420; mk = lambda a: np.concatenate([a[F], a[F][:, :1]], 1)
for k in np.unique(np.where(f_, 1000, np.floor((c[:, 0]+1100)/550)*10+np.floor((c[:, 1]+400)/550))): w = np.where(f_, 1000, np.floor((c[:, 0]+1100)/550)*10+np.floor((c[:, 1]+400)/550)) == k; G.quads('Terrain', V[w], np.zeros((int(w.sum()), 4, 2)), tag='F_ground' if k == 1000 else f'g{int(k)}', nrm=mk(vn)[w], cd=mk(tc)[w])
G.export(RAW+'/world.glb'); print('t', round(time.time()-t0, 1))
r3 = lambda a, n=3: [round(float(v), n) for v in a]; q = np.c_[P[:, :2], P[:, 2]+.1]; up = np.tile([0, 0, 1.], (N, 1)); RSV = np.where(TUN, 0, G.moon(q, up)); chev = [[int(i), -sg] for sg in (1, -1) for a, b in runs((sg*K > 1/130) & (GRADE | SKIRT)) for i in range(a, b, 9)]
KINDS = ['ginkgo', 'pine', 'bush', 'grass']; json.dump(dict(place=PLACE, tz=[[float(v) for v in r] for r in X3[~far]]), open(RAW+'/place.json', 'w')); np.save(RAW+'/lights.npy', G.L)
json.dump(dict(name='도쿄', ds=DS, n=N, half=HALF, wall=WALL, tunnelU=round(float(sum(math.dist(a, b) for a, b in zip(arch, arch[1:]))), 4), x=r3(P[:, 0]), y=r3(P[:, 2]), z=r3(-P[:, 1]), k=r3(K, 5), bank=r3(bank, 4), sun=r3(RSV, 2), sky=r3(SKY, 2), tunnel=[int(u0), int(u1)], bridge=[int(b0), int(b1)], chevrons=chev, kinds=KINDS, garage=round(float(city.GARAGE*DS), 1), lamp=r3(gaussian_filter1d(np.where(TUN, .75, np.maximum.reduce([G.light(at(idx, np.full(N, l), .8), np.tile([0, 0, 1.], (N, 1))) for l in (-5., 0., 5.)])), 3, mode='wrap').clip(.12, 1), 2),
    sunDir=r3([math.cos(MOON_AZ)*math.cos(MOON_EL), math.sin(MOON_EL), -math.sin(MOON_AZ)*math.cos(MOON_EL)], 5), env=dict(time='night', lamp=[1., .74, .44], lampI=1.35, neon=[-20, 425, 1885, 1950])), open(ASSETS+'/track.json', 'w'), separators=(',', ':'), ensure_ascii=False)
import scatter
