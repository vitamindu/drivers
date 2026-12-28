"""London layout shared by all scripts of this map: centre line, river banks, street level, sun visibility of a building height raster.
Blender axes: X east, Y north, Z up; the lap runs clockwise. Lateral + = left. Water at z = 0."""
from common import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
SUN_EL, SUN_AZ = math.radians(25), math.radians(-52)
HALF, WALL = 17., 17.75                                  # everything beside the road is measured from HALF
W_IN, W_OUT, VERGE = HALF+1., HALF+1.4, HALF+2.1         # barrier face, barrier back, edge of the road slab
TBX, CBX = 520., -400.                                   # x of Tower Bridge and of the clock tower bridge
# (x, y, fillet radius): embankment, castle hill hairpin, castle bend, Tower Bridge, warehouse esses, wheel sweeper, potters hairpin, chicane, clock tower bridge,
# round the column square, park hairpin, crescent, cathedral hairpin, tunnel bend
CORNERS = [(-215,122,55), (160,118,52), (170,318,46), (266,307,45), (274,196,46), (412,276,75), (TBX,192,55), (TBX,-182,58), (428,-272,50), (330,-180,52), (232,-296,50), (146,-243,52), (40,-334,45.5), (40,-122,100), (-160,-122,100), (-160,-335,46), (-256,-335,46), (-256,-205,46), (CBX,-150,50),
    (CBX,178,70), (-342,270,60), (-352,392,58), (-470,398,58), (-512,300,90), (-512,205,47), (-610,205,47), (-610,575,122), (-380,582,90), (-250,482,60), (60,560,48), (100,440,48), (-60,392,90), (-195,398,50), (-268,270,90)]
HEIGHTS = [(-180,122,6.4), (100,118,6.6), (165,200,12), (215,314,21), (268,240,18), (330,232,15.6), (420,264,16), (TBX,130,14.6), (TBX,0,15.4), (TBX,-120,14), (440,-255,9), (330,-195,7.4), (232,-290,9.4), (140,-250,8.2), (45,-310,7), (-60,-122,8.6), (-160,-280,7), (-207,-335,7.4), (-256,-250,8), (CBX,-110,10.4), (CBX,0,11.2), (CBX,110,10.6), (-370,225,13), (-348,330,16), (-410,392,18), (-500,320,14.5), (-560,205,11), (-610,330,15), (-570,540,20), (-420,575,22), (-250,490,20), (-100,520,24), (90,520,28.5), (60,430,27), (-60,395,22), (-190,390,17), (-262,280,9.6), (-240,190,7), (-200,128,6.4)]
START = (-52, 120)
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
_q, _ = _resample(_fillet(), .5); _q = gaussian_filter1d(_q, 26, axis=0, mode='wrap')
_q = np.roll(_q, -np.argmin(np.hypot(_q[:, 0]-START[0], _q[:, 1]-START[1])), 0); _p, DS = _resample(_q, 2.); N = len(_p); S = np.arange(N)*DS
_h = sorted((float(S[np.argmin(np.hypot(_p[:, 0]-x, _p[:, 1]-y))]), z) for x, y, z in HEIGHTS); _k = np.array([(s+o, z) for o in (-N*DS, 0, N*DS) for s, z in _h])
_z = gaussian_filter1d(PchipInterpolator(_k[:, 0], _k[:, 1])(S), 14, mode='wrap'); P = np.c_[_p, _z]
T = np.roll(P, -1, 0)-np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); LN = np.stack([-T[:, 1], T[:, 0], 0*T[:, 0]], 1); LN /= np.linalg.norm(LN, axis=1, keepdims=True)
ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(((np.roll(ang, -1)-np.roll(ang, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS), 4, mode='wrap')
bank = gaussian_filter1d(np.clip(-K*8, -.06, .06), 12, mode='wrap')      # tan(roll); + = left side up
idx = np.arange(N); tree = cKDTree(P[:, :2])
def near_i(x, y): return int(tree.query([x, y])[1])
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
tu = (near_i(-235, 340), near_i(-262, 215)); br = (near_i(TBX, 104), near_i(TBX, -106)); br2 = (near_i(CBX, -103), near_i(CBX, 103))
rng_mask = lambda a, b: (idx >= a) & (idx <= b)
TUN, BRI, BRI2 = rng_mask(*tu), rng_mask(*br), rng_mask(*br2)
# ------------------------------------------------------------------ river
_e = np.where((P[:, 1] > 60) & (P[:, 1] < 135) & (P[:, 0] > -165) & (P[:, 0] < 105))[0]; _e = _e[np.argsort(P[_e, 0])]
_bn = P[_e, :2]-LN[_e, :2]*(HALF+2.25)                         # the embankment wall stands right behind the road
NB = np.vstack([[(-4200,-1500), (-2600,-420), (-1700,20), (-1200,92), (-700,97), (-420,98), (-230,99)], _bn[::6], [(165,99), (300,97), (520,99), (700,99), (1000,92), (1700,-30), (2700,-520), (4200,-1700)]])
SB = np.array([(-4200,-1900), (-2600,-700), (-1700,-210), (-1200,-112), (-700,-99), (-300,-100), (0,-97), (300,-95), (520,-99), (700,-100), (1000,-112), (1700,-250), (2700,-760), (4200,-2000)], float)
_nb, _sb = [PchipInterpolator(b[:, 0], b[:, 1]) for b in (NB, SB)]
nbank = lambda x: np.interp(x, NB[:, 0], NB[:, 1]) if False else _nb(np.clip(x, -4200, 4200)); sbank = lambda x: _sb(np.clip(x, -4200, 4200))
def wet(x, y): return np.minimum(nbank(x)-y, y-sbank(x))       # > 0 in the river
# ------------------------------------------------------------------ street level: follows the road
_i = np.arange(0, N, 4)
CT = np.vstack([P[_i]]+[[(x, y, z)] for x, y, z in ((-700,130,7), (-1000,130,7), (-840,300,12), (-800,560,19), (-1000,400,14), (-700,760,22), (-300,760,24), (100,800,28), (220,560,29), (260,440,24), (380,360,15), (520,400,14), (700,260,14), (900,300,12), (700,-200,9), (900,-300,8), (560,-360,10), (300,-420,9), (-60,-250,7), (0,-450,8), (-300,-450,8), (-460,-250,8), (-700,-300,7), (-900,-130,7), (-430,130,8), (-300,150,8), (370,130,9), (0,250,12), (-60,320,17), (60,330,18))])
_ct = cKDTree(CT[:, :2])
def street(x, y):
    x = np.asarray(x, float); sh = x.shape; q = np.stack([x.ravel(), np.asarray(y, float).ravel()], 1); d, i = _ct.query(q, k=10); w = 1/(d**2+16)**1.5; return ((w*CT[i, 2]).sum(1)/w.sum(1)).reshape(sh)
def at(i, lat, z): i = i % N; return P[i]+LN[i]*lat+np.array([0, 0, z+bank[i]*np.clip(lat, -19, 19)])
def latof(x, y, i): return (x-P[i, 0])*LN[i, 0]+(y-P[i, 1])*LN[i, 1]
def runs(mask):
    d = np.diff(np.r_[0, mask.astype(int), 0]); return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))
# ------------------------------------------------------------------ sun visibility against a height raster of the buildings (world.py fills it)
CELL = 2.; x0, x1, y0, y1 = -1200, 1000, -640, 960; gx = np.arange(x0, x1, CELL); gy = np.arange(y0, y1, CELL)
OCC = np.full((len(gx), len(gy)), -50., np.float32); sd = np.array([math.cos(SUN_AZ), math.sin(SUN_AZ)]); tanel = math.tan(SUN_EL)
def occ_poly(q, h):
    """register a convex footprint (ccw or cw) with top height h"""
    q = np.asarray(q, float)[:, :2]; a, b = q.min(0), q.max(0); i0, j0 = [max(0, int((v-o)/CELL)) for v, o in zip(a, (x0, y0))]; i1, j1 = [int((v-o)/CELL)+2 for v, o in zip(b, (x0, y0))]
    X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1], indexing='ij')
    if not X.size: return
    e = np.roll(q, -1, 0)-q; s = np.stack([e[k, 0]*(Y-q[k, 1])-e[k, 1]*(X-q[k, 0]) for k in range(len(q))]); m = (s >= 0).all(0) | (s <= 0).all(0); O = OCC[i0:i1, j0:j1]; O[m] = np.maximum(O[m], h)
def osmp(x, y): return map_coordinates(OCC, [(np.asarray(x)-x0)/CELL, (np.asarray(y)-y0)/CELL], order=1, mode='constant', cval=-50)
def sunvis(x, y, z, start=3.):
    x, y, z = [np.atleast_1d(np.asarray(v, float)) for v in (x, y, z)]; v = np.ones(len(x)); d = start
    while d < 420: v = np.minimum(v, np.clip(.5+(z+d*tanel-osmp(x+sd[0]*d, y+sd[1]*d))/(d*.03+.5), 0, 1)); d = d*1.03+1.2
    return v
if __name__ == '__main__':
    g = np.gradient(P[:, 2], DS); print('N', N, 'length', round(N*DS), 'min R', 1/np.abs(K).max(), 'z', P[:, 2].min(), P[:, 2].max(), 'grade', g.min(), g.max(), 'tunnel', tu, 'bridge', br, 'bridge2', br2)
    for sg in (1, -1):
        for a, b in runs(sg*K > 1/500): print('corner', 'L' if sg > 0 else 'R', a, b, 'R', round(1/np.abs(K[a:b]).max()), 'pos', P[(a+b)//2].round())
    from scipy.spatial.distance import cdist
    D = cdist(P[::5, :2], P[::5, :2]); I = np.arange(len(D)); sep = np.abs(I[:, None]-I); sep = np.minimum(sep, len(D)-sep); print('min self distance', D[sep > 30].min())
    from PIL import Image, ImageDraw
    k = .8; im = Image.new('RGB', (int((x1-x0)*k), int((y1-y0)*k)), (190, 190, 180)); d = ImageDraw.Draw(im); X, Y = np.meshgrid(gx[::1], gy[::1], indexing='ij'); a = np.where((wet(X, Y) > 0)[..., None], (70, 110, 150), np.stack([120+street(X, Y)*6]*3, -1)).clip(0, 255).astype(np.uint8); im.paste(Image.fromarray(a.transpose(1, 0, 2)[::-1]).resize(im.size)); pt = lambda i: ((P[i % N, 0]-x0)*k, (y1-P[i % N, 1])*k)
    for i in range(N): d.line([pt(i), pt(i+1)], fill=(255, 60, 40) if TUN[i] else (255, 160, 0) if BRI[i] or BRI2[i] else (255, 255, 255), width=int(2*HALF*k))
    for i in range(0, N, 100): d.text(pt(i), str(i), fill=(0, 0, 0))
    im.save(os.environ.get('SHOTS', RAW)+'/map.png')
