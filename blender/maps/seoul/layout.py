"""Seoul layout shared by all scripts of this map: centre line, height field, light visibility, lamp bake.
Blender axes: X east, Y north, Z up. Laps run counter-clockwise; lateral + = left. The Han flows west through the middle."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
OUT = ASSETS; TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True)
SUN_EL, SUN_AZ = math.radians(7), math.radians(196)      # afterglow in the west-south-west, straight ahead on the river road
HALF, WALL = 17., 17.75; EDGE = HALF+2.1; CLEAR = HALF+1.3      # half road, wall line, end of the asphalt / bank, clear zone
# ------------------------------------------------------------------ centre line: turning circles joined by their common tangents
#            centre x, y, radius (+ left, - right), road height at the middle of the turn
CIRC = dict(
    se1=(20,-466,-66,11), se2=(134,-494,54,11.2), se3=(276,-496,-84,12.4), se4=(408,-398,60,11.4), se5=(374,-262,-70,13), brA=(200,-32,212,18), brB=(638,140,-240,17.6),        # Gangnam blocks, rainbow bridge
    bou=(306,232,84,13), kwa=(222,372,-50,12.4), gate=(300,532,88,13.2), gat2=(292,556,56,13.8), buk1=(166,590,-52,18.5), buk2=(62,576,47,24.5), buk3=(-42,618,-58,31.5),             # boulevard, palace gate, Bukchon esses
    nam1=(-160,602,52,40.5), nam2=(-92,460,-46,49), nam3=(-214,350,58,45), tun=(-120,60,-215,37), riv0=(-20,176,-50,28), riv1=(-190,-76,225,17.5),                                     # Namsan hairpins, tunnel, river road
    han=(-372,-22,142,17), ap1=(-336,-226,-54,11.6), ap2=(-400,-330,50,11), ap3=(-365,-290,110,11))                                                                               # curved arch bridge, apartments
START = (-255, -400)
def _path():
    C = list(CIRC.items()); n = len(C); D = []
    for i in range(n):                                     # tangent from circle i to circle i+1
        (xa, ya, ra, _), (xb, yb, rb, _) = C[i][1], C[(i+1) % n][1]; v = np.array([xb-xa, yb-ya], float); k = rb-ra; L = math.sqrt(max(v@v-k*k, 1)); a = math.atan2(v[1], v[0])-math.atan2(k, L); D.append((a, L))
    out = []; info = []
    for i in range(n):
        name, (x, y, r, z) = C[i]; a0, a1 = D[i-1][0], D[i][0]; t = ((a1-a0)*np.sign(r)) % (2*math.pi); t = t if t < 5.8 else t-2*math.pi; th = a0+np.sign(r)*np.linspace(0, t, 60); q = np.c_[x+r*np.sin(th), y-r*np.cos(th)]; out.append(q); info.append((name, q[30], z, math.degrees(t)*np.sign(r), D[i][1]))
    return np.concatenate(out), info
def _resample(q, ds):
    q = np.vstack([q, q[:1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = int(round(L[-1]/ds)); s = np.arange(n)*L[-1]/n
    return np.stack([np.interp(s, L, q[:, i]) for i in range(q.shape[1])], 1), L[-1]/n
_q, _ = _resample(_path()[0], .5); _q = gaussian_filter1d(_q, 36, axis=0, mode='wrap')
_q = np.roll(_q, -np.argmin(np.hypot(_q[:, 0]-START[0], _q[:, 1]-START[1])), 0); _p, DS = _resample(_q, 2.); N = len(_p); S = np.arange(N)*DS
_h = sorted((float(S[np.argmin(np.hypot(_p[:, 0]-x, _p[:, 1]-y))]), z) for _, (x, y), z, _, _ in _path()[1]); _k = np.array([(s+o, z) for o in (-N*DS, 0, N*DS) for s, z in _h])
_z = gaussian_filter1d(PchipInterpolator(_k[:, 0], _k[:, 1])(S), 24, mode='wrap'); P = np.c_[_p, _z]
T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); LN = np.stack([-T[:, 1], T[:, 0], 0*T[:, 0]], 1); LN /= np.linalg.norm(LN, axis=1, keepdims=True)
ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(((np.roll(ang, -1)-np.roll(ang, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS), 4, mode='wrap')
bank = gaussian_filter1d(np.clip(-K*7, -.06, .06), 12, mode='wrap')
# ------------------------------------------------------------------ height field
def perlin(x, y, seed):
    r = np.random.default_rng(seed); p = r.permutation(512); p = np.r_[p, p]; a = r.random(512)*2*np.pi; gx, gy = np.cos(a), np.sin(a)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); xf, yf = x-xi, y-yi; u, v = [f*f*f*(f*(f*6-15)+10) for f in (xf, yf)]
    h = lambda i, j: p[(p[(xi+i) & 511]+yi+j) & 511]
    g = lambda i, j: gx[h(i, j)]*(xf-i)+gy[h(i, j)]*(yf-j)
    return ((g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v)*1.5
def fbm(x, y, f, o, seed, ridged=False, gain=.5):
    s = 0; a = 1; n = 0
    for i in range(o):
        k = perlin(x*f+i*17.3, y*f-i*9.1, seed+i); s = s + a*((1-np.abs(k)*2) if ridged else k); n += a; a *= gain; f *= 2.03
    return s/n
G2 = lambda x, y, cx, cy, sx, sy: np.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
TOWER = (-98, 344)                                        # N Seoul Tower on the summit, between the switchbacks
TOPZ = 106.
def river(x, y):
    """distance to the river's shore line, negative in the water"""
    far = np.maximum(np.abs(x-0)-900, 0); yc = -18+10*np.sin(x/260)+.00022*far**2*np.sign(-x)*.5+.10*far; return np.abs(y-yc)-(122+6*np.sin(x/170+1)+.03*far)
def natural(x, y):
    d = river(x, y); south = y < -18; R = np.hypot(x, y)
    city = np.where(south, 10.7+sm(500, 2200, -y)*14, 11.4+1.9*sm(120, 480, y)+3*sm(600, 900, y))
    park = 3.4+1.1*sm(18, 40, d); bank_ = np.where(south, sm(46, 62, d), sm(8, 30, d)); h = np.where(south, park*(1-bank_)+city*bank_, 1.2+(city-1.2)*bank_)
    h = np.where(d < 9, -6+ (np.where(south, 3.4, 1.4)+6)*sm(-7, 9, d), h)
    r2 = fbm(x, y, 1/130, 5, 21); hill = 108*G2(x, y, -95, 312, 215, 118)+34*G2(x, y, -330, 330, 210, 120)+26*G2(x, y, -110, 470, 190, 110); hill *= (1+.22*r2)*sm(6, 70, d)
    h = h+hill
    h = h+30*G2(x, y, -60, 760, 260, 110)*(1+.3*r2)                                       # Bukchon slope behind the hanok village
    hill2 = np.clip(fbm(x, y, 1/900, 6, 3, True, .48), 0, 1)
    gran = np.clip(fbm(x, y, 1/780, 7, 41, True, .52), 0, 1)
    # Bukhansan: granite massif in the north, framed by the palace boulevard; softer hills elsewhere
    nor = sm(1150, 2500, y)*(1-sm(3800, 5600, np.hypot(x-400, y-1500)))
    pk = 560*G2(x, y, 620, 2850, 420, 360)+470*G2(x, y, 1150, 3150, 420, 420)+430*G2(x, y, 60, 3000, 460, 380)+380*G2(x, y, -800, 3100, 620, 480)+330*G2(x, y, 1900, 2900, 640, 520)+260*G2(x, y, -1900, 2800, 800, 600)
    h = h+nor*(pk*(.45+.85*gran**1.1)+110*hill2)
    h = h+sm(1900, 4200, -y)*(120+330*hill2**1.4)+(sm(2600, 5000, x)+sm(2600, 5000, -x))*sm(500, 1200, np.abs(d))*(40+300*hill2**1.4)
    return h
def near_i(cond): i = np.where(cond)[0]; return (int(i[0]), int(i[-1])) if len(i) else (3, 9)
idx = np.arange(N); tree = cKDTree(P[:, :2]); _rv = river(P[:, 0], P[:, 1])
IX = {n: int(tree.query(p)[1]) for n, p, *_ in _path()[1]}                # sample at the middle of every named turn
_in = lambda a, b: (idx > IX[a]) & (idx < IX[b])
tu = (IX['tun']-58, IX['tun']+44)
br = near_i((_rv < 26) & _in('se4', 'bou')); br2 = near_i((_rv < 18) & _in('riv1', 'ap1'))       # rainbow bridge; curved arch bridge
TUN = (idx >= tu[0]) & (idx <= tu[1]); BR1 = (idx >= br[0]) & (idx <= br[1]); BR2 = (idx >= br2[0]) & (idx <= br2[1]); BRI = BR1 | BR2
OI = np.where(~(TUN | BRI))[0]; opent = cKDTree(P[OI][:, :2])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def sec(x, y): return int(tree.query((x, y))[1])
# pavement beside the road per side (URB, +1 left, -1 right) and stretches whose whole surroundings are flat city blocks (FLAT)
def _span(a, b): m = np.zeros(N, bool); m[a:b] = True; return m
FLAT = _span(0, br[0]-7) | _span(br[1]+9, IX['buk1']+12) | _span(IX['ap1']-22, N); _u = FLAT | _span(IX['buk1'], IX['nam1']-20)
URB = {1: _u, -1: _u}; WALK, FRONT = EDGE+7., EDGE+7.3               # outer edge of the pavement, building line
BC = lambda l: np.clip(l, -EDGE, EDGE)                    # the bank is applied up to the edge of the asphalt
_CH = [OI[a:a+45] for a in range(0, len(OI), 45)]; _CT = [cKDTree(P[c][:, :2]) for c in _CH]
def roadfield(x, y):
    """road height (with bank) blended over all stretches nearby: exact beside a road, smooth halfway between two"""
    X = np.stack([x, y], 1); W_ = np.zeros(len(x)); Z = np.zeros(len(x))
    for c, t in zip(_CH, _CT):
        d, k = t.query(X, distance_upper_bound=260); ok = np.isfinite(d); i = c[np.where(ok, k, 0)]; w = np.where(ok, np.maximum(d-EDGE, .6)**-2.5, 0); la = latof(x, y, i); W_ += w; Z += w*(P[i, 2]+bank[i]*BC(la)*np.clip((60-np.abs(la))/30, 0, 1))
    return np.where(W_ > 0, Z/np.maximum(W_, 1e-12), 0)
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y)
    d, i = opent.query(X, distance_upper_bound=400); ok = np.isfinite(d); i = OI[np.where(ok, i, 0)]; u = FLAT[i]; ub = URB[1][i]
    rz = roadfield(x, y); d0 = d; d = np.where(u, np.maximum(0, d-55), d); rough = 1+.35*fbm(x, y, 1/28, 4, 33); ledge = fbm(x, y, 1/17, 3, 63); c = np.where(ub, np.where(d0 < WALK+.4, .62, np.where(u, -.03, .25)), .38)
    e = EDGE+2; up = rz-c+np.maximum(0, d-e)*.75*rough+np.maximum(0, d-e-20)*1.1+np.clip((d-e-3)/10, 0, 1)*2.2*ledge; dn = rz-c-np.maximum(0, d-e+.5)*.55*rough
    h = np.where(ok, np.clip(h, dn, np.maximum(up, dn)), h)
    d2, j = tree.query(X, distance_upper_bound=70); ok2 = np.isfinite(d2); j = np.where(ok2, j, 0); along = np.minimum(j-tu[0], tu[1]-j)*DS
    in_t = ok2 & TUN[j]; h = np.where(in_t, np.maximum(h, P[j, 2]+13.4+np.minimum(along, 60)*.95*rough+np.clip(along/12, 0, 1)*1.6*ledge-np.maximum(0, np.abs(latof(x, y, j))-EDGE-1.6)*1.1), h)
    onb = ok2 & BRI[j] & (d2 < EDGE+7); h = np.where(onb, np.minimum(h, P[j, 2]-1.2), h); r0 = np.hypot(x-TOWER[0], y-TOWER[1]); q = np.clip((46-r0)/20, 0, 1); return (h+(TOPZ-h)*q*q*(3-2*q)).reshape(sh)      # level summit for the tower
CELL = 5.; x0, x1, y0, y1 = -900, 900, -820, 940
gx = np.arange(x0, x1+.1, CELL); gy = np.arange(y0, y1+.1, CELL); FC = 60.; fx = np.arange(-5400, 5401, FC)
_H = _FH = None
def fields():
    global _H, _FH
    if _H is None: GX, GY = np.meshgrid(gx, gy, indexing='ij'); _H = ground(GX, GY); FX, FY = np.meshgrid(fx, fx, indexing='ij'); _FH = natural(FX, FY)
    return _H, _FH
sd = np.array([math.cos(SUN_AZ), math.sin(SUN_AZ)]); tanel = math.tan(SUN_EL)
def smp(A, x, y): return map_coordinates(A, [(np.atleast_1d(x)-x0)/CELL, (np.atleast_1d(y)-y0)/CELL], order=1, mode='nearest')
def hsample(x, y):
    H, FH = fields(); a = smp(H, x, y); inn = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    b = map_coordinates(FH, [(x-fx[0])/FC, (y-fx[0])/FC], order=1, mode='nearest'); return np.where(inn, a, b)
def sunvis(x, y, z):
    x, y, z = [np.atleast_1d(np.asarray(v, float)) for v in (x, y, z)]; v = np.ones_like(x); d = 6.
    while d < 1500:
        hh = hsample(x+sd[0]*d, y+sd[1]*d); v = np.minimum(v, np.clip(.5+(z+.8+d*tanel-hh)/(d*.06+.4), 0, 1)); d *= 1.09; d += 2
    return v
def at(i, lat, z): i = i % N; return P[i]+LN[i]*lat+np.array([0, 0, z+bank[i]*BC(lat)])
def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0]); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
# ------------------------------------------------------------------ landmark plots, shared by city.py and landmarks.py
def _gate():                                              # palace gate: straight ahead of the bridge, where the road is farthest away on all sides
    i = br[1]+12; p, d = P[i, :2], T[i, :2]/np.linalg.norm(T[i, :2]); t = np.arange(60, 330, 2.); f = tree.query(p+d*t[:, None])[0]; b = np.where((f[1:-1] >= f[:-2]) & (f[1:-1] >= f[2:]) & (t[1:-1] > 90))[0]; return p+d*t[b[0]+1], d
GATE, GDIR = _gate(); HALLP = np.array([478., 482.]); GOLD = np.array([-172., -232.])
# ------------------------------------------------------------------ street lamps (props.py puts the poles, bake() the light)
def _lamps():
    L = []
    for i in range(8, N-4, 13):                           # one lamp every 26 m, sides alternating
        if TUN[max(0, i-3):i+4].any(): continue
        L.append((i, 1 if (i//13) % 2 else -1))
    return L
LAMPS = _lamps(); LH = 9.6
_L = [(*at(i, s*(HALF-.3), LH-.3), 3.1, 10.) for i, s in LAMPS]          # x, y, z, strength, falloff radius
_kd = None
def add_light(x, y, z, k, r):
    global _kd; _L.append((x, y, z, k, r)); _kd = None
def bake(V, Nn=None):
    """artificial light 0..1 at the points V (n,3); Nn optional normals"""
    global _kd
    A = np.array(_L); V = np.asarray(V, float)
    if _kd is None: _kd = cKDTree(A[:, :3])
    d, j = _kd.query(V, k=min(10, len(A)), distance_upper_bound=42); ok = np.isfinite(d); j = np.where(ok, j, 0); d = np.where(ok, d, 1e6)
    e = A[j, 3]/(1+(d/A[j, 4])**2)**2*1.9
    if Nn is not None: c = np.einsum('nkd,nd->nk', A[j, :3]-V[:, None], np.asarray(Nn))/np.maximum(d, .1); e = e*np.clip(.35+.75*c, .12, 1)
    s = e.sum(1); return s/(1+.55*s)
if __name__ == '__main__':
    print('N', N, 'length', round(N*DS), 'tunnel', tu, round((tu[1]-tu[0])*DS), 'bridges', br, round((br[1]-br[0])*DS), br2, round((br2[1]-br2[0])*DS), IX)
    for sg in (1, -1):
        for a, b in runs(sg*K > 1/500): print('corner', 'L' if sg > 0 else 'R', a, b, 'R', round(1/np.abs(K[a:b]).max()), 'pos', P[(a+b)//2].round())
    from scipy.spatial.distance import cdist
    D = cdist(P[::5, :2], P[::5, :2]); I = np.arange(len(D)); sep = np.abs(I[:, None]-I); sep = np.minimum(sep, len(D)-sep); print('min self distance', D[sep > 30].min())
    H, _ = fields(); print('terrain at tunnel mid', smp(H, *P[(tu[0]+tu[1])//2, :2]), 'tower', natural(np.array([TOWER[0]]), np.array([TOWER[1]])), 'max', H.max())
    from PIL import Image, ImageDraw
    g = np.gradient(H, CELL); sh = np.clip(.6+(g[0]*.7-g[1]*.7)*.5, 0, 1); im = np.stack([sh*190, sh*185, sh*160], -1); im[H < 0] = (30, 70, 110); im = Image.fromarray(im.astype(np.uint8).transpose(1, 0, 2)[::-1]).resize((len(gx)*3, len(gy)*3)); d = ImageDraw.Draw(im)
    pt = lambda i: ((P[i % N, 0]-x0)/CELL*3, (y1-P[i % N, 1])/CELL*3)
    for i in range(N): d.line([pt(i), pt(i+1)], fill=(255, 60, 40) if TUN[i] else (60, 220, 255) if BRI[i] else (255, 255, 255), width=4)
    for i in range(0, N, 100): d.text(pt(i), str(i), fill=(255, 255, 0))
    im.save(os.environ.get('SHOTS', RAW)+'/map.png')
