"""Los Angeles layout shared by world.py / props.py / landmarks.py: centre line, height field, light visibility.
Blender axes: X east, Y north, Z up. Track samples run counter-clockwise from the start line; lateral + = left."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
OUT = ASSETS; os.makedirs(OUT, exist_ok=True)
SUN_EL, SUN_AZ = math.radians(9), math.radians(215)
# ------------------------------------------------------------------ centre line: polygon corners with fillet radius
HALF, WALL = 17., 17.75; W_ = HALF-11.5                   # drivable half width, limit of the car centre; W_ = how much wider than the first version of this map
EDGE = HALF+2.1                                          # outer edge of the road mesh
CORNERS = [(-354,-322,58), (-286,-442,62), (-128,-388,82), (12,-440,80), (128,-340,170), (298,-303,480), (446,-216,120), (640,-292,150), (876,-272,58), (850,-150,58), (640,-190,170), (452,-138,54), (470,-14,60), (640,-52,190), (780,0,62), (740,112,66), (560,70,130), (372,92,90), (372,330,128), (108,330,128),
    (108,52,105), (-170,70,140), (-264,-56,60), (-384,84,64), (-486,-80,60), (-616,0,75), (-676,162,72), (-906,146,96), (-862,-60,92), (-952,-186,72), (-898,-322,62)]
HEIGHTS = [(-700,-322,12), (-420,-322,12), (-262,-430,7.5), (-60,-410,7), (100,-345,14), (290,-270,20), (440,-232,22), (640,-280,31), (860,-240,41), (640,-180,49), (462,-90,61), (640,-45,74), (770,30,86), (560,78,92), (380,110,90), (380,250,94), (240,325,97), (110,250,93), (100,80,85), (-120,66,74), (-268,-30,62), (-385,60,54), (-498,-55,45), (-640,20,37), (-720,150,32), (-930,140,26), (-910,-60,19), (-985,-190,13), (-860,-322,11.5)]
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
bank = gaussian_filter1d(np.clip(-K*9, -.06, .06), 12, mode='wrap')      # tan(roll); + = left side up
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
BAY, BW = 262, 108                                        # centre and width of the bay under the arch bridge
def coast(x): return -372 + 24*np.sin(x/150+1) + 12*np.sin(x/61) + 285*np.exp(-((x-BAY)/BW)**2) - 90*np.exp(-((x-850)/150)**2) - (128+10*np.sin(x/97))*sm(150, 70, x)      # wide city beach west of the bay
def inland(x, y):
    wob = 14*fbm(x, y, 1/90, 3, 50)*(1-.85*G2(x, y, BAY, -110, 130, 90))*(1-.6*sm(150, 70, x)); a = y-coast(x)+wob; b = 1230+30*np.sin(y/120)-x+wob; k = 45
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
QUAY = (BAY, -84)                                         # marina (bay head)
DOWNTOWN = (-2250, -190)                                  # skyline in the basin west of the hills
SIGN_C = np.array([985., 112.]); SIGN_D = np.array([-.921, -.390]); SIGN_U = np.array([-SIGN_D[1], SIGN_D[0]])       # hill centre, viewing direction, reading direction (left to right seen from the bridge and from the climb)
OBS = (240., 196., 121.)                                  # observatory terrace: x, y, height (knoll inside the long sweeper)
def sight(x, y):
    """highest allowed terrain so that the sign stays visible from the start straight"""
    k = (y+322)/np.maximum(x+700, 1); d = np.hypot(x+690, y+322); return np.where((x > -640) & (x < 800) & (k > .06), 15+.062*d+400*sm(.33, .42, k), 1e3)
_ey = [(P[np.argmin(np.hypot(P[:, 0]-a, P[:, 1]-b))], z) for a, b, z in ((195, -325, 118), (255, -310, 118), (315, -298, 118), (560, -33, 127), (640, -45, 127), (700, -25, 127), (800, -275, 127))]
def clear(x, y):
    """height under the lines of sight from the bridge, the second hairpin exit and the climb to the foot of the letters"""
    c = np.full(np.shape(x), 1e3)
    for e, z in _ey:
        v = SIGN_C-e[:2]; L = np.hypot(*v); v = v/L; a = (x-e[0])*v[0]+(y-e[1])*v[1]; b = np.abs(-(x-e[0])*v[1]+(y-e[1])*v[0]); w = 128*np.clip(a/L, 0, 1)
        c = np.minimum(c, np.where((a > 15) & (a < L-75), e[2]+2+(z-e[2]-2)*a/(L-60)+400*sm(w, w*1.25+6, b), 1e3))
    return c
def beachy(x, y): return sm(150, 90, x)*sm(-338, -352, y)
def natural(x, y):
    d = inland(x, y); far = sm(900, 3000, np.hypot(x, y-200))
    hills = np.clip(fbm(x, y, 1/620, 7, 3, True, .47), 0, 1)**1.35
    rock = fbm(x, y, 1/40, 3, 9); h = np.where(d < 0, -14*np.clip(-d/55, 0, 1), 0)
    ax, ay = x+560, y-60; al = -.99*ax-.14*ay; pe = .14*ax-.99*ay; vista = .95*np.exp(-(pe/(75+al.clip(0)*.30))**2)*sm(40, 260, al)      # valley from the canyon to the basin: view of downtown
    basin = np.maximum(G2(x, y, DOWNTOWN[0], DOWNTOWN[1]-60, 1000, 620), vista*sm(500, 900, al)); basin = sm(.25, .75, basin); inner = np.exp(-((x+640)/300)**4-((y+110)/190)**4)      # flats: city basin, inside of the western corners
    amp = (1-vista)*(1-basin)*(1-.75*inner)*(1-.75*G2(x, y, 620, -120, 260, 230))
    h = h+9*sm(0, 22, d)*(1+.5*rock)+sm(30, 620, d)*(26*(1-.7*basin)+hills*(165+470*far)*amp)+6*fbm(x, y, 1/70, 5, 21)*sm(5, 80, d)*(1-.8*basin)
    spur = np.clip(fbm(x, y, 1/150, 4, 121, True, .5), 0, 1); h = h+26*spur**1.5*amp*sm(60, 190, d)                     # spurs and ravines
    h = h+88*G2(x, y, 40, 62, 150, 85)                    # tunnel mountain
    h = np.minimum(h, sight(x, y)+4*fbm(x, y, 1/60, 4, 17)-2)
    q = np.stack([x-SIGN_C[0], y-SIGN_C[1]], -1); u, v = q@SIGN_D, q@SIGN_U; r = np.hypot(np.maximum(np.abs(u+12)-8, 0), np.maximum(np.abs(v)-104, 0))      # sign hill: ridge with an even 33 degree face, so that the letters stand in front of brown chaparral
    c = 178+16*fbm(x, y, 1/95, 3, 61)-.63*r-13*np.abs(fbm(x, y, 1/60, 4, 88))*sm(8, 60, r); c = np.where(r < 300, c, -99); h = np.where(d > 0, np.maximum(h, h+(np.logaddexp((c-h)/7, 0)*7)*sm(4, 60, d)), h)
    h = np.minimum(h, clear(x, y)); b_ = beachy(x, y); h = h*(1-b_)+b_*np.where(d < 0, h, 3.1*np.clip(d/70, 0, 1)**.8+.25*rock)
    q = G2(x, y, QUAY[0], QUAY[1]+16, 95, 34)**.7; q = sm(.35, .8, q)*sm(-4, 6, d); return h*(1-q)+q*np.minimum(h, 2.6+.12*np.maximum(d, 0))
idx = np.arange(N); tree = cKDTree(P[:, :2])
def near(x, y): return int(tree.query((x, y))[1])          # sample next to a point on the map
_w = np.where((inland(P[:, 0], P[:, 1]) < 12) & (np.abs(P[:, 0]-BAY) < 170))[0]; tu, br = (near(108, 128), near(-138, 70)), (int(_w[0])-5, int(_w[-1])+5)
TUN = (idx >= tu[0]) & (idx <= tu[1]); BRI = (idx >= br[0]) & (idx <= br[1])
CH = [q for q in np.array_split(np.arange(N), 28) for q in [q[~(TUN | BRI)[q]]] if len(q)]; CHT = [cKDTree(P[q][:, :2]) for q in CH]      # the open road in short pieces: every piece shapes the ground around it
def ramp(a, b, r=6): return np.clip(np.minimum(((idx-a) % N), ((b-idx) % N))/r, 0, 1)*(((idx-a) % N) <= ((b-a) % N))
BLV = (near(-822, -322)-N, near(-396, -322)); MOT = near(-560, -322); GAS = near(-560, -36); OVER = near(-908, -124); CITY = (near(-872, -40), near(-930, -290))      # boulevard, motel, petrol station, freeway bridge, city blocks of the descent
PADL = np.maximum.reduce([30*ramp(BLV[0], BLV[1]+4, 8), 58*ramp(BLV[1]-4, BLV[1]+44, 10), 30*ramp(CITY[0]-24, OVER+18)])        # flat building land beside the road (metres beyond the verge), left and right
PADR = np.maximum.reduce([9*ramp(BLV[0], BLV[1]), 30*ramp(MOT-4, MOT+24), 26*ramp(GAS-16, GAS+18), 28*ramp(CITY[0]+6, CITY[1]+22)])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y)
    rough = 1+.30*fbm(x, y, 1/28, 4, 33); ledge = fbm(x, y, 1/17, 3, 63); up = np.full(len(x), 1e4); dn = np.full(len(x), -1e4); bd = np.full(len(x), 1e4); bu = up.copy(); bn = dn.copy(); wz = np.zeros(len(x)); ws = np.zeros(len(x))
    for q, t in zip(CH, CHT):                             # between two legs of the climb the slope must fit both
        d0, i = t.query(X); i = q[i]; la = latof(x, y, i); d = d0-W_; w = 1/np.maximum(d0, 12)**3; rz = P[i, 2]+bank[i]*np.clip(la, -EDGE, EDGE); wz += w*rz; ws += w
        d = np.maximum(np.minimum(d, 15), d-np.where(la > 0, PADL[i], PADR[i])); u = rz-.38+np.maximum(0, d-16)*.60*rough+np.maximum(0, d-44)*.42+np.clip((d-19)/10, 0, 1)*2.2*ledge; n = rz-.38-np.maximum(0, d-15)*.62*rough
        ok = d0 < 400; up = np.where(ok, np.minimum(up, u), up); dn = np.where(ok, np.maximum(dn, n), dn); k = ok & (d0 < bd); bu = np.where(k, u, bu); bn = np.where(k, n, bn); bd = np.where(k, d0, bd)
    k = .75*sm(130, 45, bd)*G2(x, y, 640, -90, 330, 260); h = h*(1-k)+k*(wz/ws+2.5*ledge*sm(24, 50, bd)); up = np.maximum(up, dn); h = np.clip(h, dn, up); h = np.clip(np.minimum(h, clear(x, y)), bn, np.maximum(bu, bn))
    ox, oy = np.abs(x-OBS[0]), np.abs(y-OBS[1]); od = np.hypot(np.maximum(0, ox-52), np.maximum(0, oy-24)); w = 1-sm(0, 40, od); h = h*(1-w)+OBS[2]*w                             # observatory terrace
    d2, j = tree.query(X, distance_upper_bound=64); ok2 = np.isfinite(d2); j = np.where(ok2, j, 0); along = np.minimum(j-tu[0], tu[1]-j)*DS
    in_t = ok2 & TUN[j]; h = np.where(in_t, np.maximum(h, P[j, 2]+13.4+1.9*np.clip(along/6, 0, 1)+np.minimum(along, 70)*.66*rough+np.clip(along/14, 0, 1)*(3.2*ledge+5*fbm(x, y, 1/45, 3, 12))-6*np.logaddexp(0, (np.abs(latof(x, y, j))-16-W_)/8)), h)
    onb = ok2 & BRI[j] & (d2 < 20+W_); h = np.where(onb, np.minimum(h, P[j, 2]-4.2), h)
    return h.reshape(sh)
CELL = 5.; x0, x1, y0, y1 = -1260, 1300, -640, 800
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
def at(i, lat, z): i = i % N; return P[i]+LN[i]*lat+np.array([0, 0, z+bank[i]*np.clip(lat, -EDGE, EDGE)])
def wide(i, lat, z): return at(i, lat+math.copysign(W_, lat)*(abs(lat) > 10), z)      # roadside things were placed for the first, narrower road: move them out with the edge
def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0]); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
if __name__ == '__main__':
    g = np.gradient(P[:, 2], DS); print('N', N, 'length', N*DS, 'min R', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'grade', g.min(), g.max(), 'tunnel', tu, (tu[1]-tu[0])*DS, 'bridge', br, (br[1]-br[0])*DS)
    for sg in (1, -1):
        for a, b in runs(sg*K > 1/500): print('corner', 'L' if sg > 0 else 'R', a, b, 'R', round(1/np.abs(K[a:b]).max()), 'pos', P[(a+b)//2].round())
    from scipy.spatial.distance import cdist
    D = cdist(P[::5, :2], P[::5, :2]); I = np.arange(len(D)); sep = np.abs(I[:, None]-I); sep = np.minimum(sep, len(D)-sep); print('min self distance', D[sep > 30].min())
