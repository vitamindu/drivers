"""Costa Serena layout shared by world.py / props.py / landmarks.py: centre line, height field, light visibility.
Blender axes: X east, Y north, Z up. Track samples run counter-clockwise from the start line; lateral + = left."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
OUT = os.path.join(ROOT, 'public', 'assets'); os.makedirs(OUT, exist_ok=True)
SUN_EL, SUN_AZ = math.radians(9), math.radians(215)
# ------------------------------------------------------------------ centre line: polygon corners with fillet radius
HALF, WALL = 11.5, 12.25                                 # drivable half width, max lateral of a car centre line check
CORNERS = [(-925,-322,66), (-30,-322,800), (500,-232,260), (788,-300,60), (772,160,135), (400,45,140), (150,318,150), (-330,345,300), (-625,155,130), (-935,225,100), (-968,-15,420)]
HEIGHTS = [(-700,-322,12), (-100,-322,12.5), (140,-295,17), (290,-268,20.5), (440,-245,21.5), (640,-262,22), (780,-285,24), (775,0,37), (715,115,43), (470,60,52), (300,150,60), (100,322,64), (-140,331,63), (-330,335,58), (-600,170,43), (-800,195,34), (-950,60,25), (-945,-190,15), (-860,-322,12)]
START = (-690, -322)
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
_q, _ = _resample(_fillet(), .5); _q = gaussian_filter1d(_q, 36, axis=0, mode='wrap')            # 18 m smoothing = clothoid-like corner entry
_q = np.roll(_q, -np.argmin(np.hypot(_q[:, 0]-START[0], _q[:, 1]-START[1])), 0); _p, DS = _resample(_q, 2.); N = len(_p); S = np.arange(N)*DS
_h = sorted((float(S[np.argmin(np.hypot(_p[:, 0]-x, _p[:, 1]-y))]), z) for x, y, z in HEIGHTS); _k = np.array([(s+o, z) for o in (-N*DS, 0, N*DS) for s, z in _h])
_z = gaussian_filter1d(PchipInterpolator(_k[:, 0], _k[:, 1])(S), 28, mode='wrap'); P = np.c_[_p, _z]
T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); LN = np.stack([-T[:, 1], T[:, 0], 0*T[:, 0]], 1); LN /= np.linalg.norm(LN, axis=1, keepdims=True)
ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(((np.roll(ang, -1)-np.roll(ang, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS), 4, mode='wrap')
bank = gaussian_filter1d(np.clip(-K*14, -.09, .09), 12, mode='wrap')      # tan(roll); + = left side up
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
def coast(x): return -372 + 24*np.sin(x/150+1) + 12*np.sin(x/61) + 285*np.exp(-((x-292)/122)**2) - 70*np.exp(-((x-850)/80)**2)
def inland(x, y):
    wob = 14*fbm(x, y, 1/90, 3, 50)*(1-.85*G2(x, y, 292, -110, 130, 90)); a = y-coast(x)+wob; b = 868+30*np.sin(y/120)-x+wob; k = 45
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
QUAY = (292, -84)                                         # harbour front (bay head)
def natural(x, y):
    d = inland(x, y); far = sm(700, 2600, np.hypot(x, y-200))
    hills = np.clip(fbm(x, y, 1/620, 7, 3, True, .47), 0, 1)**1.35
    rock = fbm(x, y, 1/40, 3, 9)
    h = np.where(d < 0, -14*np.clip(-d/55, 0, 1), 0)
    ax, ay = x+400, y-300; al = -.839*ax-.545*ay; pe = .545*ax-.839*ay; vista = .86*np.exp(-(pe/(70+al.clip(0)*.12))**2)*sm(120, 300, al)*(1-sm(900, 1200, al)); hills = hills*(1-vista)      # valley opening the sunset view from the tunnel exit
    h = h + 9*sm(0, 22, d)*(1+.5*rock) + sm(30, 620, d)*(26*(1-.5*vista)+hills*(185+430*far)) + 6*fbm(x, y, 1/70, 5, 21)*sm(5, 80, d)
    crag = np.clip(fbm(x, y, 1/105, 4, 121, True, .55), 0, 1); h = h + 30*(crag**2)*(1-vista)*sm(60, 190, d)*(.35+.65*sm(-.15, .25, fbm(x, y, 1/260, 2, 131)))      # rocky ribs
    h = h + 128*G2(x, y, -160, 345, 165, 130)             # tunnel mountain
    h = h + (56+9*fbm(x, y, 1/45, 3, 88))*G2(x, y, 585, -78, 92, 98)*sm(4, 60, d)   # village hill on the cape
    h = h + 9*G2(x, y, 838, -352, 36, 40)*sm(0, 14, d)    # lighthouse rock
    q = G2(x, y, QUAY[0], QUAY[1]+16, 105, 34)**.7; q = sm(.35, .8, q)*sm(-4, 6, d); return h*(1-q)+q*np.minimum(h, 2.6+.12*np.maximum(d, 0))
def near_i(cond): i = np.where(cond)[0]; return int(i[0]), int(i[-1])
idx = np.arange(N); tree = cKDTree(P[:, :2]); nat_c = natural(P[:, 0], P[:, 1])
tu = near_i((P[:, 1] > 270) & (P[:, 0] < 55) & (P[:, 0] > -388))
_b = np.where((inland(P[:, 0], P[:, 1]) < 7) & (P[:, 1] < -200) & (np.abs(P[:, 0]-292) < 220))[0]; br = (int(_b[0]-4), int(_b[-1]+4))
TUN = (idx >= tu[0]) & (idx <= tu[1]); BRI = (idx >= br[0]) & (idx <= br[1])
OI = np.where(~(TUN | BRI))[0]; opent = cKDTree(P[OI][:, :2])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y)
    d, i = opent.query(X, distance_upper_bound=400); ok = np.isfinite(d); i = OI[np.where(ok, i, 0)]
    la = latof(x, y, i); d0 = d; pad = (la > 0) & ((i > N-22) | (i < 58)); d = np.where(pad, np.maximum(0, d-25.5), d)     # flat paddock left of the start line
    rz = P[i, 2]+bank[i]*np.clip(la, -13, 13); rough = 1+.45*fbm(x, y, 1/28, 4, 33); ledge = fbm(x, y, 1/17, 3, 63)
    up = rz-.38+np.maximum(0, d-15.5)*.95*rough+np.maximum(0, d-36)*1.1+np.clip((d-19)/10, 0, 1)*3.2*ledge; hh = np.clip(up-rz, 0, 400); up = up+np.clip((d-18)/12, 0, 1)*(1.5*np.sin(hh*.72+5*ledge+3*fbm(x, y, 1/60, 2, 91))+.9*np.sin(hh*1.63+x*.03))    # strata / benches
    dn = rz-.38-np.maximum(0, d-15)*.62*rough
    h = np.where(ok, np.clip(h, dn, np.maximum(up, dn)), h)
    d2, j = tree.query(X, distance_upper_bound=60); ok2 = np.isfinite(d2); j = np.where(ok2, j, 0); along = np.minimum(j-tu[0], tu[1]-j)*DS
    in_t = ok2 & TUN[j]; h = np.where(in_t, np.maximum(h, P[j, 2]+10.6+np.minimum(along, 60)*.95*rough+np.clip(along/12, 0, 1)*1.6*ledge-np.maximum(0, np.abs(latof(x, y, j))-14.8)*1.1), h)
    onb = ok2 & BRI[j] & (d2 < 20); h = np.where(onb, np.minimum(h, P[j, 2]-.7), h)
    return h.reshape(sh)
CELL = 5.; x0, x1, y0, y1 = -1260, 1060, -640, 800
gx = np.arange(x0, x1+.1, CELL); gy = np.arange(y0, y1+.1, CELL); FC = 60.; fx = np.arange(-5400, 5401, FC)
_H = _FH = None
def fields():
    global _H, _FH
    if _H is None: GX, GY = np.meshgrid(gx, gy, indexing='ij'); _H = ground(GX, GY); FX, FY = np.meshgrid(fx, fx, indexing='ij'); _FH = natural(FX, FY)
    return _H, _FH
sd = np.array([math.cos(SUN_AZ), math.sin(SUN_AZ)]); tanel = math.tan(SUN_EL)
def smp(A, x, y): return map_coordinates(A, [(np.asarray(x)-x0)/CELL, (np.asarray(y)-y0)/CELL], order=1, mode='nearest')
def hsample(x, y):
    H, FH = fields(); a = smp(H, x, y); inn = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    b = map_coordinates(FH, [(x-fx[0])/FC, (y-fx[0])/FC], order=1, mode='nearest'); return np.where(inn, a, b)
def sunvis(x, y, z):
    x, y, z = [np.atleast_1d(np.asarray(v, float)) for v in (x, y, z)]; v = np.ones_like(x); d = 6.
    while d < 1900:
        hh = hsample(x+sd[0]*d, y+sd[1]*d); v = np.minimum(v, np.clip(.5+(z+.8+d*tanel-hh)/(d*.035+.4), 0, 1)); d *= 1.07; d += 1.5
    return v
def at(i, lat, z): i = i % N; return P[i]+LN[i]*lat+np.array([0, 0, z+bank[i]*np.clip(lat, -13, 13)])
def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0]); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
if __name__ == '__main__':
    g = np.gradient(P[:, 2], DS); print('N', N, 'length', N*DS, 'min R', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'grade', g.min(), g.max(), 'tunnel', tu, (tu[1]-tu[0])*DS, 'bridge', br, (br[1]-br[0])*DS)
    for sg in (1, -1):
        for a, b in runs(sg*K > 1/500): print('corner', 'L' if sg > 0 else 'R', a, b, 'R', round(1/np.abs(K[a:b]).max()), 'pos', P[(a+b)//2].round())
    from scipy.spatial.distance import cdist
    D = cdist(P[::5, :2], P[::5, :2]); I = np.arange(len(D)); sep = np.abs(I[:, None]-I); sep = np.minimum(sep, len(D)-sep); print('min self distance', D[sep > 30].min())
