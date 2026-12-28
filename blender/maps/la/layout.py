"""Los Angeles layout shared by world.py / props.py / landmarks.py: centre line, height field, light visibility.
Blender axes: X east, Y north, Z up. Track samples run counter-clockwise from the start line; lateral + = left."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
OUT = ASSETS; os.makedirs(OUT, exist_ok=True)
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
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def coast(x): return -372 + 24*np.sin(x/150+1) + 12*np.sin(x/61) + 285*np.exp(-((x-292)/122)**2) - 70*np.exp(-((x-850)/80)**2) - (128+10*np.sin(x/97))*sm(84, -30, x)      # wide city beach west of the bay
def inland(x, y):
    wob = 14*fbm(x, y, 1/90, 3, 50)*(1-.85*G2(x, y, 292, -110, 130, 90))*(1-.6*sm(84, -30, x)); a = y-coast(x)+wob; b = 868+30*np.sin(y/120)-x+wob; k = 45
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
QUAY = (292, -84)                                         # marina (bay head)
DOWNTOWN = (-2250, -190)                                  # skyline in the basin west of the hills
SIGN_C = np.array([568., -66.]); SIGN_D = np.array([-.9713, -.2380]); SIGN_U = np.array([-SIGN_D[1], SIGN_D[0]])       # hill centre, viewing direction, reading direction (left to right seen from the start straight)
OBS = (-118., 292., 150.)                                   # observatory terrace: x, y, height
def beachy(x, y): return sm(90, 20, x)*sm(-338, -352, y)
def natural(x, y):
    d = inland(x, y); far = sm(900, 3000, np.hypot(x, y-200))
    hills = np.clip(fbm(x, y, 1/620, 7, 3, True, .47), 0, 1)**1.35
    rock = fbm(x, y, 1/40, 3, 9); h = np.where(d < 0, -14*np.clip(-d/55, 0, 1), 0)
    ax, ay = x+430, y-290; al = -.90*ax-.436*ay; pe = .436*ax-.90*ay; vista = .95*np.exp(-(pe/(75+al.clip(0)*.30))**2)*sm(40, 260, al)      # valley from the tunnel exit to the basin
    basin = np.maximum(G2(x, y, DOWNTOWN[0], DOWNTOWN[1]-60, 1000, 620), vista*sm(500, 900, al)); basin = sm(.25, .75, basin); inner = np.exp(-((x+640)/300)**4-((y+110)/190)**4)      # flats: city basin, inside of the western corners
    amp = (1-vista)*(1-basin)*(1-.75*inner)
    h = h+9*sm(0, 22, d)*(1+.5*rock)+sm(30, 620, d)*(26*(1-.7*basin)+hills*(165+470*far)*amp)+6*fbm(x, y, 1/70, 5, 21)*sm(5, 80, d)*(1-.8*basin)
    spur = np.clip(fbm(x, y, 1/150, 4, 121, True, .5), 0, 1); h = h+26*spur**1.5*amp*sm(60, 190, d)                     # spurs and ravines
    h = h+112*G2(x, y, -160, 345, 190, 140)               # tunnel mountain
    k = (y+322)/np.maximum(x+700, 1); h = np.where((x > -690) & (y > -322), np.minimum(h, 11+.165*np.maximum(y+322, 0)+400*np.maximum(sm(.27, .42, k), sm(390, 600, x))), h)      # keep the sign in sight from the start straight
    q = np.stack([x-SIGN_C[0], y-SIGN_C[1]], -1); u, v = q@SIGN_D, q@SIGN_U; r = np.hypot(np.maximum(np.abs(u+12)-8, 0), np.maximum(np.abs(v-6)-74, 0))      # sign hill: ridge with an even 34 degree face, so that the letters stand in front of brown chaparral
    c = 158+16*fbm(x, y, 1/95, 3, 61)-.66*r-13*np.abs(fbm(x, y, 1/60, 4, 88))*sm(8, 60, r); c = np.where(r < 260, c, -99); h = np.where(d > 0, np.maximum(h, h+(np.logaddexp((c-h)/7, 0)*7)*sm(4, 60, d)), h)
    b_ = beachy(x, y); h = h*(1-b_)+b_*np.where(d < 0, h, 3.1*np.clip(d/70, 0, 1)**.8+.25*rock)
    q = G2(x, y, QUAY[0], QUAY[1]+16, 105, 34)**.7; q = sm(.35, .8, q)*sm(-4, 6, d); return h*(1-q)+q*np.minimum(h, 2.6+.12*np.maximum(d, 0))
idx = np.arange(N); tree = cKDTree(P[:, :2]); tu, br = (1311, 1534), (396, 553)          # tunnel and bridge are part of the circuit: fixed
TUN = (idx >= tu[0]) & (idx <= tu[1]); BRI = (idx >= br[0]) & (idx <= br[1])
OI = np.where(~(TUN | BRI))[0]; opent = cKDTree(P[OI][:, :2])
def ramp(a, b, r=6): return np.clip(np.minimum(((idx-a) % N), ((b-idx) % N))/r, 0, 1)*(((idx-a) % N) <= ((b-a) % N))
PADL = np.maximum.reduce([30*ramp(N-92, 372, 8), 30*ramp(1935, 2052), 24*ramp(838, 852, 5), 22*ramp(1592, 1640)])        # flat building land beside the road (metres beyond the verge), left and right
PADR = np.maximum.reduce([9*ramp(N-60, 378), 26*ramp(94, 140), 30*ramp(236, 268), 9*ramp(560, 676), 24*ramp(1712, 1745), 26*ramp(1885, 2000)])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y)
    d, i = opent.query(X, distance_upper_bound=400); ok = np.isfinite(d); i = OI[np.where(ok, i, 0)]
    la = latof(x, y, i); d = np.maximum(np.minimum(d, 15), d-np.where(la > 0, PADL[i], PADR[i]))
    rz = P[i, 2]+bank[i]*np.clip(la, -13, 13); rough = 1+.30*fbm(x, y, 1/28, 4, 33); ledge = fbm(x, y, 1/17, 3, 63)
    up = rz-.38+np.maximum(0, d-16)*.60*rough+np.maximum(0, d-44)*.42+np.clip((d-19)/10, 0, 1)*2.2*ledge
    dn = rz-.38-np.maximum(0, d-15)*.62*rough
    h = np.where(ok, np.clip(h, dn, np.maximum(up, dn)), h)
    ox, oy = np.abs(x-OBS[0]), np.abs(y-OBS[1]); od = np.hypot(np.maximum(0, ox-52), np.maximum(0, oy-24)); w = 1-sm(0, 42, od); h = h*(1-w)+OBS[2]*w                             # observatory terrace
    d2, j = tree.query(X, distance_upper_bound=60); ok2 = np.isfinite(d2); j = np.where(ok2, j, 0); along = np.minimum(j-tu[0], tu[1]-j)*DS
    in_t = ok2 & TUN[j]; h = np.where(in_t, np.maximum(h, P[j, 2]+10.6+1.9*np.clip(along/6, 0, 1)+np.minimum(along, 70)*.66*rough+np.clip(along/14, 0, 1)*(3.2*ledge+5*fbm(x, y, 1/45, 3, 12))-6*np.logaddexp(0, (np.abs(latof(x, y, j))-16)/8)), h)
    onb = ok2 & BRI[j] & (d2 < 20); h = np.where(onb, np.minimum(h, P[j, 2]-4.2), h)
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
