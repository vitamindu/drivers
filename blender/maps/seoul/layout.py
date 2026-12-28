"""Seoul layout shared by all scripts of this map: centre line, height field, light visibility, lamp bake.
Blender axes: X east, Y north, Z up. Laps run counter-clockwise; lateral + = left. The Han flows west through the middle."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
OUT = ASSETS; TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True)
SUN_EL, SUN_AZ = math.radians(7), math.radians(196)      # afterglow in the west-south-west, straight ahead on the river road
HALF, WALL = 11.5, 12.25
# ------------------------------------------------------------------ centre line: polygon corners with fillet radius
CORNERS = [(-735,-430,72), (745,-430,64), (470,325,300), (512,592,62), (215,572,600), (-150,602,74), (-36,405,150), (-128,142,104), (-430,151,900), (-735,142,66)]
HEIGHTS = [(-560,-430,11), (0,-430,11.4), (620,-430,11), (735,-400,11.4), (700,-300,12.5), (650,-165,16.5), (590,-10,18.6), (540,130,16.5), (480,290,12.6), (505,500,13.2), (440,590,13.6), (215,573,16.5), (60,585,23), (-60,590,28.5), (-90,540,32), (-50,450,36.5), (-50,330,40.5), (-85,250,38.5), (-130,170,34), (-250,142,28.5), (-430,151,19), (-600,142,14), (-700,130,14.4), (-735,60,16), (-735,-20,17.5), (-735,-130,16), (-735,-300,11.6)]
START = (-470, -430)
def _fillet():
    V = np.array(CORNERS, float); n = len(V); out = []
    for i in range(n):
        p, a, b, r = V[i, :2], V[i-1, :2], V[(i+1) % n, :2], V[i, 2]; u, w = (p-a)/np.linalg.norm(p-a), (b-p)/np.linalg.norm(b-p)
        th = math.acos(np.clip(u@w, -1, 1)); tl = r*math.tan(th/2); s = np.sign(u[0]*w[1]-u[1]*w[0]); c = p-u*tl+np.array([-u[1], u[0]])*s*r; a0 = math.atan2(*(p-u*tl-c)[::-1])
        out += [c+r*np.array([math.cos(a0+s*th*k), math.sin(a0+s*th*k)]) for k in np.linspace(0, 1, 40)]
    return np.array(out)
def _resample(q, ds):
    q = np.vstack([q, q[:1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = int(round(L[-1]/ds)); s = np.arange(n)*L[-1]/n
    return np.stack([np.interp(s, L, q[:, i]) for i in range(q.shape[1])], 1), L[-1]/n
_q, _ = _resample(_fillet(), .5); _q = gaussian_filter1d(_q, 36, axis=0, mode='wrap')
_q = np.roll(_q, -np.argmin(np.hypot(_q[:, 0]-START[0], _q[:, 1]-START[1])), 0); _p, DS = _resample(_q, 2.); N = len(_p); S = np.arange(N)*DS
_h = sorted((float(S[np.argmin(np.hypot(_p[:, 0]-x, _p[:, 1]-y))]), z) for x, y, z in HEIGHTS); _k = np.array([(s+o, z) for o in (-N*DS, 0, N*DS) for s, z in _h])
_z = gaussian_filter1d(PchipInterpolator(_k[:, 0], _k[:, 1])(S), 24, mode='wrap'); P = np.c_[_p, _z]
T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); LN = np.stack([-T[:, 1], T[:, 0], 0*T[:, 0]], 1); LN /= np.linalg.norm(LN, axis=1, keepdims=True)
ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(((np.roll(ang, -1)-np.roll(ang, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS), 4, mode='wrap')
bank = gaussian_filter1d(np.clip(-K*12, -.07, .07), 12, mode='wrap')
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
TOWER = (-104, 306)                                       # N Seoul Tower on the summit, right over the tunnel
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
def near_i(cond): i = np.where(cond)[0]; return int(i[0]), int(i[-1])
idx = np.arange(N); tree = cKDTree(P[:, :2]); _rv = river(P[:, 0], P[:, 1])
tu = near_i((np.hypot(P[:, 0]+60, P[:, 1]-300) < 200) & (P[:, 1] < 396) & (P[:, 1] > 216) & (P[:, 0] > -200))
br = near_i((_rv < 30) & (P[:, 0] > 300)); br2 = near_i((_rv < 16) & (P[:, 0] < -650) & (P[:, 1] < 118))       # Banpo-style bridge; white arch bridge
TUN = (idx >= tu[0]) & (idx <= tu[1]); BR1 = (idx >= br[0]) & (idx <= br[1]); BR2 = (idx >= br2[0]) & (idx <= br2[1]); BRI = BR1 | BR2
OI = np.where(~(TUN | BRI))[0]; opent = cKDTree(P[OI][:, :2])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def sec(x, y): return int(tree.query((x, y))[1])
I_SE, I_GATE, I_HILL, I_RIV, I_SW = [sec(*c[:2]) for c in (CORNERS[1], CORNERS[3], CORNERS[5], CORNERS[9], CORNERS[0])]
# paved (urban) stretches per side, as sample masks: +1 left, -1 right
def _span(a, b): m = np.zeros(N, bool); m[a:b] = True; return m
URB = {1: _span(0, br[0]-6) | _span(br[1]+10, I_GATE+190) | _span(br2[1]+22, N), -1: _span(0, br[0]-6) | _span(br[1]+10, I_GATE+178) | _span(br2[1]+22, N)}
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y)
    d, i = opent.query(X, distance_upper_bound=400); ok = np.isfinite(d); i = OI[np.where(ok, i, 0)]
    la = latof(x, y, i); u = np.where(la > 0, URB[1][i], URB[-1][i]); d = np.where(u, np.maximum(0, d-46), d)           # flat city blocks beside the paved stretches
    rz = P[i, 2]+bank[i]*np.clip(la, -13, 13)*np.where(np.abs(la) > 40, 0, 1); rough = 1+.35*fbm(x, y, 1/28, 4, 33); ledge = fbm(x, y, 1/17, 3, 63); c = np.where(u, .62, .38)
    up = rz-c+np.maximum(0, d-15.5)*.85*rough+np.maximum(0, d-36)*1.1+np.clip((d-19)/10, 0, 1)*2.6*ledge
    dn = rz-c-np.maximum(0, d-15)*.60*rough
    h = np.where(ok, np.clip(h, dn, np.maximum(up, dn)), h)
    d2, j = tree.query(X, distance_upper_bound=60); ok2 = np.isfinite(d2); j = np.where(ok2, j, 0); along = np.minimum(j-tu[0], tu[1]-j)*DS
    in_t = ok2 & TUN[j]; h = np.where(in_t, np.maximum(h, P[j, 2]+10.6+np.minimum(along, 60)*.95*rough+np.clip(along/12, 0, 1)*1.6*ledge-np.maximum(0, np.abs(latof(x, y, j))-14.8)*1.1), h)
    onb = ok2 & BRI[j] & (d2 < 20); h = np.where(onb, np.minimum(h, P[j, 2]-1.2), h); return h.reshape(sh)
CELL = 5.; x0, x1, y0, y1 = -1120, 1130, -820, 1000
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
def at(i, lat, z): i = i % N; return P[i]+LN[i]*lat+np.array([0, 0, z+bank[i]*np.clip(lat, -13, 13)])
def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0]); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
# ------------------------------------------------------------------ street lamps (props.py puts the poles, bake() the light)
def _lamps():
    L = []
    for i in range(8, N-4, 15):                           # one lamp every 30 m, sides alternating
        if TUN[max(0, i-3):i+4].any(): continue
        L.append((i, 1 if (i//15) % 2 else -1))
    return L
LAMPS = _lamps(); LH = 9.6
_L = [(*at(i, s*11.4, LH-.3), 2.6, 9.) for i, s in LAMPS]          # x, y, z, strength, falloff radius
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
    g = np.gradient(P[:, 2], DS); print('N', N, 'length', N*DS, 'min R', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'grade', g.min(), g.max(), 'tunnel', tu, (tu[1]-tu[0])*DS, 'bridges', br, (br[1]-br[0])*DS, br2, (br2[1]-br2[0])*DS, 'idx SE GATE HILL RIV SW', I_SE, I_GATE, I_HILL, I_RIV, I_SW)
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
