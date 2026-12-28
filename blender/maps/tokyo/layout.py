"""Tokyo Bay layout: centre line, zones, height field, frames. Blender axes: X east, Y north, Z up. Lateral + = left.
Lap: neon straight (start, heading west to the tower) -> scramble corner -> side-street flick -> hairpin around Tokyo Tower -> temple hill switchbacks -> curved hill tunnel
-> port S -> curved suspension bridge -> elevated expressway sweeper over the harbour -> ramp hairpin -> neon straight. Every lateral number is derived from HALF."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
MOON_EL, MOON_AZ = math.radians(34), math.radians(205)     # moon over the bay, south-south-west
HALF, WALL = 17., 17.75; W0 = HALF-11.5                    # W0 = how much wider than the first version of the road
EDGE = HALF+2.1; BAR = HALF+.95; CLEAR = HALF+1.3          # end of the asphalt, barrier face, nothing solid closer than this
# corner points (x, y, fillet radius); lap order
CORNERS = [(95,440,50), (95,622,60), (-95,640,85), (-245,530,100), (-522,538,96), (-522,343,96), (-262,343,58), (-222,205,54), (-410,232,170), (-596,192,50), (-600,78,48), (-450,72,130), (-292,112,56), (-262,-12,56), (-420,-8,170), (-600,-45,92), (-600,-262,100), (-405,-185,82), (-255,-290,82), (-85,-190,95), (120,-292,170), (400,-190,230), (585,-245,150), (755,-165,140), (735,38,140), (535,122,50), (560,236,54), (704,232,96), (704,440,96)]
HEIGHTS = [(430,440,6.), (95,520,6.), (-110,630,7.5), (-400,538,6.), (-618,440,6.), (-400,343,6.), (-240,280,6.5), (-410,222,12.), (-625,140,16.5), (-450,80,20.5), (-235,40,24.), (-420,-10,24.5), (-575,-70,20.5), (-610,-170,13.5), (-510,-225,6.8), (-405,-205,4.8), (-255,-270,4.4), (-85,-205,5.5), (90,-262,14.), (250,-245,20.), (400,-200,21.5), (600,-225,18.5), (740,-60,16.5), (660,70,20.), (580,110,18.5), (505,180,14.5), (610,236,10.5), (708,330,7.), (640,440,6.)]
START = (395, 440)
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
_q, _ = _resample(_fillet(), .5); _q = gaussian_filter1d(_q, 34, axis=0, mode='wrap')
_q = np.roll(_q, -np.argmin(np.hypot(_q[:, 0]-START[0], _q[:, 1]-START[1])), 0); _p, DS = _resample(_q, 2.); N = len(_p); S = np.arange(N)*DS; idx = np.arange(N)
_h = sorted((float(S[np.argmin(np.hypot(_p[:, 0]-x, _p[:, 1]-y))]), z) for x, y, z in HEIGHTS); _k = np.array([(s+o, z) for o in (-N*DS, 0, N*DS) for s, z in _h])
P = np.c_[_p, gaussian_filter1d(PchipInterpolator(_k[:, 0], _k[:, 1])(S), 22, mode='wrap')]
T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); LN = np.stack([-T[:, 1], T[:, 0], 0*T[:, 0]], 1); LN /= np.linalg.norm(LN, axis=1, keepdims=True); TH = np.c_[LN[:, 1], -LN[:, 0], 0*S]
ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(((np.roll(ang, -1)-np.roll(ang, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS), 4, mode='wrap')
bank = gaussian_filter1d(np.clip(-K*9, -.06, .06), 12, mode='wrap')
def perlin(x, y, seed):
    r = np.random.default_rng(seed); p = r.permutation(512); p = np.r_[p, p]; a = r.random(512)*2*np.pi; gx, gy = np.cos(a), np.sin(a)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); xf, yf = x-xi, y-yi; u, v = [f*f*f*(f*(f*6-15)+10) for f in (xf, yf)]; h = lambda i, j: p[(p[(xi+i) & 511]+yi+j) & 511]
    g = lambda i, j: gx[h(i, j)]*(xf-i)+gy[h(i, j)]*(yf-j); return ((g(0,0)*(1-u)+g(1,0)*u)*(1-v)+(g(0,1)*(1-u)+g(1,1)*u)*v)*1.5
def fbm(x, y, f, o, seed, gain=.5):
    s = 0; a = 1; n = 0
    for i in range(o): s = s+a*perlin(x*f+i*17.3, y*f-i*9.1, seed+i); n += a; a *= gain; f *= 2.03
    return s/n
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
G2 = lambda x, y, cx, cy, sx, sy: np.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
# ------------------------------------------------------------------ land and water: quay lines are straight, the shore is a wall
INLET = (92, 588, 70)                                      # west quay x, east quay x, head y of the harbour basin the bridge spans
QUAY_Y = -322.                                             # quay edge south of the waterfront road
def shore(x, y):
    """signed distance to the water's edge, + = land"""
    x, y = np.asarray(x, float), np.asarray(y, float); south = y-QUAY_Y; dx = np.maximum(INLET[0]-x, x-INLET[1]); basin = np.maximum(dx, y-INLET[2]); a = np.minimum(south, basin)
    isl = 190-np.hypot((x+250)/2.6, y+1500); return np.maximum(a, isl)
def level(x, y): return 3.3+2.5*sm(-240, 40, np.asarray(y, float)+0*np.asarray(x))
TTOWER = (-427., 440.); SKYTREE = (1500., 1700.); TWIN = (-25., 292.); WHEEL = (5., -62.); PAGODA = (-676., 188.); HALL = (-690., 92.)
HP = np.array([(-420, 0), (-330, 0), (-292, 3), (-240, 5), (-215, 8), (-180, 20), (-130, 36), (-80, 33), (-40, 25), (-10, 20.5), (35, 19), (75, 16.5), (140, 12), (190, 8.5), (222, 6.5), (290, 1.5), (335, 0), (900, 0)], float); _hp = PchipInterpolator(HP[:, 0], HP[:, 1])      # temple hill: height above the plain by y
def natural(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); X = sm(-105, -235, x)*sm(-1050, -760, x)*sm(-318, -270, y); d = shore(x, y); hill = X*(_hp(np.clip(y, -420, 900))+17*G2(x, y, -600, -135, 85, 60)); flat = np.maximum(G2(x, y, *PAGODA, 26, 26), G2(x, y, *HALL, 30, 30))**.5
    hill = hill*(1-sm(-45, -105, y)*sm(-480, -385, x))
    h = level(x, y)+hill*(1+.22*fbm(x, y, 1/60, 4, 5)*(1-flat)); return np.where(d > 1.5, h, np.where(d < 0, -7., -7+(h+7)*np.clip(d/1.5, 0, 1)))
near_i = lambda c: (lambda i: (int(i[0]), int(i[-1])))(np.where(c)[0]); near = lambda x, y: int(np.argmin(np.hypot(P[:, 0]-x, P[:, 1]-y)))
tu = (near(-558, -47), near(-522, -208)); br = near_i((P[:, 0] > INLET[0]-6) & (P[:, 0] < INLET[1]+6) & (P[:, 1] < -150))
TUN = (idx >= tu[0]) & (idx <= tu[1]); BRI = (idx >= br[0]) & (idx <= br[1]); I_RAMP = near(-70, -205); RISE = np.where(TUN | BRI | (idx < I_RAMP), 0, P[:, 2]-level(P[:, 0], P[:, 1]))
VIA = (RISE > 4.6) & ~TUN & ~BRI; SKIRT = (RISE > 1.0) & ~VIA & ~BRI                                  # girders on piers / ramp between retaining walls
GRADE = ~(TUN | BRI | VIA | SKIRT)
tree = cKDTree(P[:, :2]); OI = np.where(GRADE)[0]; opent = cKDTree(P[OI][:, :2])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def ground(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); sh = x.shape; x = x.ravel(); y = y.ravel(); X = np.stack([x, y], 1); h = natural(x, y); d, i = opent.query(X, distance_upper_bound=120); ok = np.isfinite(d) & (shore(x, y) > 0); i = OI[np.where(ok, i, 0)]
    la = latof(x, y, i); rz = P[i, 2]+bank[i]*np.clip(la, -EDGE, EDGE)-.38; h = np.where(ok, rz+(h-rz)*sm(EDGE+1.5, EDGE+30, d), h)
    d2, j = tree.query(X); at_ = TUN[j] & (d2 < 24+W0); along = np.minimum(j-tu[0], tu[1]-j)*DS; h = np.where(at_, np.maximum(h, P[j, 2]+13.2+np.minimum(along, 40)*.3-np.maximum(0, d2-15-W0)*1.0), h); el = (VIA | SKIRT)[j] & (d2 < 66); return np.where(el & (shore(x, y) > 0), np.minimum(h, level(x, y)), h).reshape(sh)
def at(i, lat, z=0.):
    """world position for sample index (scalar or array), lateral and height above the banked road surface"""
    i = np.asarray(i) % N; lat = np.asarray(lat, float); z = np.asarray(z, float); return P[i]+LN[i]*lat[..., None]+np.stack([0*lat, 0*lat, z+bank[i]*np.clip(lat, -EDGE, EDGE)], -1)
yawT = YAWT = np.arctan2(T[:, 1], T[:, 0])
def runs(m): d = np.diff(np.r_[0, m.astype(int), 0]); return [(int(a), int(b)) for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
# zones by sample
I_CROSS = near(130, 443); I_RAIL = near(262, 440); I_T2 = near(80, 610); I_T4 = near(-262, 533); I_TOWER = near(-520, 440); I_T6 = near(-245, 275); I_TORII = near(-400, 229); I_T7 = near(-600, 140); I_T8 = near(-280, 40); I_SW = near(600, -230); I_T17 = near(545, 160); I_NEON = near(640, 432)
L_ = lambda l: math.copysign(abs(l)+W0, l)                 # lateral of the first 23 m road -> same place beside the wide one
if __name__ == '__main__':
    g = np.gradient(P[:, 2], DS); print('N', N, 'length', round(N*DS), 'min R', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'grade', g.min(), g.max(), 'tunnel', tu, (tu[1]-tu[0])*DS, 'bridge', br, (br[1]-br[0])*DS); print('via', runs(VIA), 'skirt', runs(SKIRT), 'grade', runs(GRADE)); print('zones', {k: v for k, v in globals().items() if k.startswith('I_')})
    for sg in (1, -1):
        for a, b in runs(sg*K > 1/500): print('corner', 'L' if sg > 0 else 'R', a, b, 'R', round(1/np.abs(K[a:b]).max()), 'pos', P[(a+b)//2].round())
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (1000, 700), (20, 24, 30)); d = ImageDraw.Draw(im); f = lambda x, y: ((x+800)/1.8, (700-y)/1.8); X, Y = np.meshgrid(np.arange(1000)*1.8-800, 700-np.arange(700)*1.8); im = Image.fromarray(np.where((shore(X, Y) < 0)[..., None], (20, 40, 80), np.clip(natural(X, Y)*6, 0, 255)[..., None]).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i in range(N): d.line([f(*P[i, :2]), f(*P[(i+1) % N, :2])], fill=(255, 80, 0) if BRI[i] else (255, 255, 0) if VIA[i] else (0, 255, 255) if TUN[i] else (120, 255, 120) if SKIRT[i] else (255, 255, 255), width=19)
    for i in range(0, N, 100): d.text(f(*P[i, :2]), str(i), fill=(255, 0, 255))
    for p in (TTOWER, TWIN, WHEEL, PAGODA): x, y = f(*p); d.ellipse([x-8, y-8, x+8, y+8], fill=(255, 0, 0))
    im.save(os.environ.get('SHOTS', RAW)+'/layout.png')
