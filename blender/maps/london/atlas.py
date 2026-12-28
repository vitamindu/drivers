"""Facade trim sheets for London, painted as height fields: every band is one storey, 32 m wide and tileable in u, so a wall of any length costs two triangles per storey.
Writes out/london/tex/{stone,brick,mark}_{c,n,r}.png and bands.json {sheet: {band: [v0, v1, height m]}}. c = albedo x AO, n = normal, r = roughness (G) / metal (B)."""
from common import *
import json
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True); PX = 128; WM = 32; W = WM*PX; ONLY = os.environ.get('ONLY', 'stone,brick,mark').split(',')
FD = '/usr/share/fonts/truetype/'; FONT = dict(serif=FD+'liberation/LiberationSerif-Bold.ttf', sans=FD+'liberation/LiberationSans-Bold.ttf', slab=FD+'dejavu/DejaVuSerif-Bold.ttf', soft=FD+'crosextra/Carlito-Bold.ttf', ital=FD+'liberation/LiberationSerif-Italic.ttf')
lin = lambda h: tuple(((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 if int(h[i:i+2], 16) > 10 else int(h[i:i+2], 16)/255/12.92 for i in (0, 2, 4))
def nz(h, w, s, seed):                                     # periodic smooth noise, about -1..1
    q = np.random.default_rng(seed).normal(size=(h, w)).astype(np.float32); q = gaussian_filter(q, s, mode='wrap'); return q/(q.std()*2+1e-9)
class Band:
    """one storey: albedo, height (m), roughness, metal; x wraps around"""
    def __init__(s, hm, col, rough=.85, seed=0):
        s.hm = hm; s.H = 2*round(hm*PX/2); s.r = np.random.default_rng(seed); s.seed = seed; s.c = np.empty((s.H, W, 3), np.float32); s.c[:] = col; s.z = np.zeros((s.H, W), np.float32); s.ro = np.full((s.H, W), rough, np.float32); s.me = np.zeros((s.H, W), np.float32)
        s.y = (np.arange(s.H)[::-1]+.5)[:, None]/PX; s.x = (np.arange(W)+.5)[None]/PX
    def win(s, x0, x1, y0, y1): i = np.arange(math.floor(x0*PX), math.ceil(x1*PX)); j0, j1 = max(0, math.floor((s.hm-y1)*PX)), min(s.H, math.ceil((s.hm-y0)*PX)); return np.ix_(np.arange(j0, j1), i % W), (i+.5)[None]/PX, s.y[j0:j1]
    def put(s, ix, m, z=None, col=None, rough=None, metal=0., rel=False):
        if not m.any(): return
        for A, v in ((s.c, col), (s.ro, rough), (s.me, metal if col is not None else None)):
            if v is not None: t = A[ix]; t[m] = v if not hasattr(v, 'shape') or v.shape[:2] != m.shape else v[m]; A[ix] = t
        if z is not None: z = z[m] if hasattr(z, 'shape') and z.ndim == 2 else z; t = s.z[ix]; t[m] = t[m]+z if rel else z; s.z[ix] = t
    def rect(s, x0, x1, y0, y1, z=None, col=None, rough=None, metal=0., rel=False):
        ix, X, Y = s.win(x0, x1, y0, y1); s.put(ix, (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1), z, col, rough, metal, rel)
    def shape(s, x0, x1, y0, y1, f, z=None, col=None, rough=None, metal=0., rel=False): ix, X, Y = s.win(x0, x1, y0, y1); s.put(ix, f(X, Y) & (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1), z, col, rough, metal, rel)
    def arch(s, x, w, y0, y1, z=None, col=None, rough=None, metal=0., rel=False, point=0.):
        r = w/2; k = 1+point; s.shape(x-r, x+r, y0, y1, lambda X, Y: (Y < y1-r*k) | (((X-x)/r)**2+(np.maximum(Y-(y1-r*k), 0)/(r*k))**2 < 1) if not point else (Y < y1-r*k) | (np.abs(X-x)/r < 1-(np.maximum(Y-(y1-r*k), 0)/(r*k))**1.7), z, col, rough, metal, rel)
    def bricks(s, tone, mortar=(.42, .39, .34), var=.22, x0=0, x1=WM, y0=0, y1=99, bw=.25, bh=.0833, depth=.006, seed=1):
        """tone: list of colours; running bond"""
        r = np.random.default_rng(seed); y1 = min(y1, s.hm); ix, X, Y = s.win(x0, x1, y0, y1); row = np.floor(Y/bh).astype(int); X2 = X+(row % 2)*bw/2; k = np.floor(X2/bw).astype(int) % round(WM/bw); T_ = r.integers(0, len(tone), (200, round(WM/bw))); G = 1+var*r.normal(size=T_.shape); col = np.array(tone, np.float32)[T_[row % 200, k]]*G[row % 200, k][..., None]
        m = ((X2/bw) % 1 < .022/bw*.7) | (np.broadcast_to((Y/bh) % 1, X2.shape) < .17); col = np.where(m[..., None], np.array(mortar, np.float32), col).clip(.01, 1).astype(np.float32); t = np.ones_like(m); s.put(ix, t, None, col); z = s.z[ix]; z[m] -= depth; s.z[ix] = z
    def ashlar(s, bw, bh, col, var=.06, groove=.012, x0=0, x1=WM, y0=0, y1=99, seed=2, wid=.012):
        r = np.random.default_rng(seed); y1 = min(y1, s.hm); ix, X, Y = s.win(x0, x1, y0, y1); row = np.floor((Y-y0)/bh).astype(int); X2 = X+(row % 2)*bw/2; k = np.floor(X2/bw).astype(int) % max(1, round(WM/bw)); G = 1+var*r.normal(size=(64, max(1, round(WM/bw)))); c = (np.array(col, np.float32)*G[row % 64, k][..., None]).astype(np.float32); s.put(ix, np.ones(X2.shape, bool), None, c)
        d = np.minimum(np.minimum((X2/bw) % 1, 1-(X2/bw) % 1)*bw, np.minimum(((Y-y0)/bh) % 1, 1-((Y-y0)/bh) % 1)*bh); z = s.z[ix]; z -= groove*np.clip(1.6-d/wid, 0, 1); s.z[ix] = z; c = s.c[ix]; c *= 1-.28*np.clip(1.3-d/wid, 0, 1)[..., None]; s.c[ix] = c
    def glass(s, x0, x1, y0, y1, z, lit=0., curtain=.6, f=None, tone=(.16, .19, .22)):
        ix, X, Y = s.win(x0, x1, y0, y1); h = np.clip((Y-y0)/(y1-y0), 0, 1); g = (np.array(tone, np.float32)*(.55+.75*h[..., None]+.10*np.sin((X*1.7+Y*2.3+x0*5))[..., None])).astype(np.float32); g = np.broadcast_to(g, (Y.shape[0], X.shape[1], 3)).copy()
        if lit: k = np.exp(-((X-(x0+x1)/2)/(.6*(x1-x0)))**2-((h-.75)/.6)**2)[..., None]; g += lit*k*np.array((.55, .36, .17), np.float32)
        m = np.ones(g.shape[:2], bool) if f is None else np.broadcast_to(f(X, Y), g.shape[:2]).copy(); m &= (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1); s.put(ix, m, z, g, .07, .62)
        q = s.r.random()
        if q < curtain*.55:                               # roller blind
            b = y1-(y1-y0)*s.r.uniform(.2, .6); s.put(ix, m & (Y > b), None, np.array((.40, .37, .31), np.float32)*s.r.uniform(.7, 1.1), .25, .1)
        elif q < curtain:
            w = (x1-x0)*s.r.uniform(.14, .26); s.put(ix, m & ((X < x0+w) | (X > x1-w)), None, np.array([(.40, .38, .34), (.26, .10, .08), (.33, .30, .22)][s.r.integers(3)], np.float32), .3, .1)
    def sash(s, x, w, y0, y1, z=-.16, nx=3, ny=4, frame=(.72, .71, .67), lit=0., curtain=.6, arch=False, bar=.028, f=None):
        """recessed sash window with glazing bars; frame sits proud of the glass"""
        x0, x1 = x-w/2, x+w/2; r = w/2; ff = (lambda X, Y: (Y < y1-r) | ((X-x)**2+(np.maximum(Y-(y1-r), 0))**2 < r*r)) if arch else f
        S_ = lambda a, b, c, d, z_: s.shape(a, b, c, d, ff or (lambda X, Y: X == X), z_, frame, .45); S_(x0, x1, y0, y1, z); fr = .055
        (s.glass if True else 0)(x0+fr, x1-fr, y0+fr, y1-fr, z-.035, lit, curtain, None if not arch else (lambda X, Y: (Y < y1-r) | ((X-x)**2+(np.maximum(Y-(y1-r), 0))**2 < (r-fr)**2)))
        for k in range(1, nx): c = x0+fr+(w-2*fr)*k/nx; S_(c-bar/2, c+bar/2, y0+fr, y1-fr, z-.012)
        for k in range(1, ny): c = y0+fr+(y1-y0-2*fr)*k/ny; b = bar*(1.9 if k*2 == ny else 1); S_(x0+fr, x1-fr, c-b/2, c+b/2, z-.005)
    def text(s, t, x, y, h, col, font='serif', z=None, sx=1., rough=.4, metal=0., maxw=None):
        f = ImageFont.truetype(FONT[font], int(h*PX*1.35)); b = f.getbbox(t); im = Image.new('L', (b[2]-b[0]+8, b[3]-b[1]+8)); ImageDraw.Draw(im).text((4-b[0], 4-b[1]), t, 255, font=f); w = im.width/PX*sx
        if maxw and w > maxw: sx *= maxw/w; w = maxw
        im = im.resize((max(1, int(w*PX)), im.height)); a = np.asarray(im)/255.; ix = np.ix_(np.clip(np.arange(im.height)+round((s.hm-y)*PX-im.height/2), 0, s.H-1), (np.arange(im.width)+round((x-w/2)*PX)) % W); s.c[ix] = s.c[ix]*(1-a[..., None])+np.array(col, np.float32)*a[..., None]
        if z: s.z[ix] += z*(a > .5)
        s.ro[ix] = np.where(a > .5, rough, s.ro[ix]); s.me[ix] = np.where(a > .5, metal, s.me[ix])
    def balusters(s, y0, y1, z, col, step=.25):
        s.rect(0, WM, y0, y1, z-.2, tuple(c*.30 for c in col)); s.rect(0, WM, y1-.13, y1, z+.05, col); s.rect(0, WM, y0, y0+.10, z+.02, col); ix, X, Y = s.win(0, WM, y0+.1, y1-.13); t = np.abs((X/step) % 1-.5)*step; h = (Y-y0)/(y1-y0); s.put(ix, t < .045+.045*np.sin(np.clip(h*1.2, 0, 1)*3.14), z, np.array(col, np.float32))
    def railing(s, y0, y1, z, col=(.018, .019, .021), step=.125):
        ix, X, Y = s.win(0, WM, y0, y1); t = np.abs((X/step) % 1-.5)*step; s.put(ix, (t < .013) & (Y < y1), z, np.array(col, np.float32), .4); s.rect(0, WM, y1-.12, y1-.075, z+.02, col, .4); s.rect(0, WM, y0+.05, y0+.09, z+.02, col, .4)
    def done(s, grime=.5, ao=1., streak=.5):
        """AO from the height field, dirt, half-size output"""
        A = np.ones_like(s.z)
        for sg, k in ((5, 1.6), (22, 1.5), (60, .8)): A *= np.clip(1-k*ao*np.clip(gaussian_filter(s.z, sg, mode=('nearest', 'wrap'))-s.z, 0, None), .30, 1)
        h, sd_ = s.H, s.seed*10+100; n1 = nz(h, W, 60, sd_); n2 = nz(h, W, 5, sd_+1); st = nz(h, W, (70, 3), sd_+2); fine = nz(h, W, 1.2, sd_+3); gl = s.me > .3
        under = gaussian_filter(np.clip(np.roll(gaussian_filter(s.z, 4, mode=('nearest', 'wrap')), 0, 0)-s.z, 0, .2), (30, 6), mode=('nearest', 'wrap')); d = 1+grime*(.10*n1+.05*n2+.035*fine)-streak*np.clip(st, 0, 1.5)*(.07+1.2*under); d = np.where(gl, 1, d); s.c *= (A*np.clip(d, .35, 1.4))[..., None]
        s.ro += np.where(gl, .02*n2, .05*n1); zz = gaussian_filter(s.z+np.where(gl, 0, .0022*fine+.004*n2), .8, mode=('nearest', 'wrap')); gx_, gy_ = np.gradient(zz, axis=1)*PX, -np.gradient(zz, axis=0)*PX; gx_[:, 0] = gx_[:, 1]; nn = np.stack([-gx_*.55, -gy_*.55, np.ones_like(zz)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); hf = lambda a: (a[::2, ::2]+a[1::2, ::2]+a[::2, 1::2]+a[1::2, 1::2])/4
        n = hf(nn); n /= np.linalg.norm(n, axis=-1, keepdims=True); return hf(s.c), n, hf(s.ro), hf(s.me)
BANDS = {}
def sheet(name, bands, npx=1024):
    v = 32.; C, Nn, R_ = [], [], []; BANDS[name] = {}
    for k, b, kw in bands: c, n, ro, me = b.done(**kw); C.append(c); Nn.append(n); R_.append(np.stack([np.ones_like(ro), ro, me], -1)); h = b.H/PX; BANDS[name][k] = [round(max(0, v-h)/32, 5), round(v/32, 5), b.hm]; v -= h; print(name, k, c.shape, 'mean', c.mean((0, 1)).round(3), flush=True)
    C, Nn, R_ = [np.concatenate(a) for a in (C, Nn, R_)]; print(name, C.shape); assert 2048 <= C.shape[0] < 2056, v; C, Nn, R_ = C[:2048], Nn[:2048], R_[:2048]
    srgb = np.where(C <= .0031308, C*12.92, 1.055*np.clip(C, 0, None)**(1/2.4)-.055); u8 = lambda x: Image.fromarray((np.clip(x, 0, 1)*255+.5).astype(np.uint8)); u8(srgb).save(f'{TEX}/{name}_c.png'); u8(Nn*.5+.5).resize((npx, npx), Image.LANCZOS).save(f'{TEX}/{name}_n.png'); u8(R_).resize((npx, npx), Image.BOX).save(f'{TEX}/{name}_r.png'); u8(srgb).resize((1024, 1024)).save(os.environ.get('SHOTS', RAW)+f'/{name}.png')
PORT, CREAM, STUC, IRON = (.60, .555, .465), (.66, .58, .44), (.76, .73, .66), (.018, .019, .021)
def surround(b, x, w, y0, y1, z, col, t=.16, key=True, sill=True):
    b.rect(x-w/2-t, x+w/2+t, y0, y1+t, z, col)
    if key: b.shape(x-.16, x+.16, y1-.02, y1+t+.14, lambda X, Y: np.abs(X-x) < .08+(Y-y1)*.18, z+.07, col)
    if sill: b.rect(x-w/2-t-.06, x+w/2+t+.06, y0-.13, y0, z+.10, col)
def stone():
    r = np.random.default_rng(3); shops = [('HARGREAVE & FINCH', '14301f'), ('Pemberley Tea Co.', '20254a'), ('OAKHURST BOOKS', '5a1518'), ('WREN & SON HATTERS', '1b1c1f')]; L = []
    b = Band(4.5, CREAM, seed=1); b.ashlar(1.6, .5, CREAM, .05, .03, wid=.02)                    # ground floor shops between stone piers, 8 m bays
    for k, (t, c) in enumerate(shops):
        x = k*8+4; b.rect(x-3.3, x+3.3, 0, 3.95, -.10, tuple(.8*v for v in CREAM)); b.rect(x-3.2, x+3.2, 0, 3.85, -.18, lin(c), .35); b.rect(x-3.2, x+3.2, 3.1, 3.75, -.02, lin(c), .3); b.rect(x-3.2, x+3.2, 3.75, 3.85, .06, lin(c), .3); b.text(t, x, 3.42, .34, (.80, .62, .28), ['serif', 'ital', 'slab', 'serif'][k], maxw=5.6, metal=.3)
        for a, w in ((-1.95, 2.2), (1.95, 2.2)): b.glass(x+a-w/2, x+a+w/2, .55, 3.0, -.30, .8, 0); b.rect(x+a-.025, x+a+.025, .55, 3.0, -.24, lin(c), .3); b.rect(x+a-w/2, x+a+w/2, 2.45, 2.5, -.24, lin(c), .3); [b.rect(x+a+q-r.uniform(.08, .2), x+a+q+r.uniform(.08, .2), .62, .62+r.uniform(.3, 1.3), -.30, tuple(r.uniform(.05, .45, 3)), .5) for q in np.linspace(-.85, .85, 5)]
        b.glass(x-.62, x+.62, .1, 2.45, -.55, .9, 0); b.rect(x-.03, x+.03, .1, 2.45, -.5, lin(c), .3); b.glass(x-.62, x+.62, 2.55, 3.0, -.4, .4, 0)
        b.rect(x-4.35, x-3.65, 0, .55, .10, CREAM); b.rect(x-4.35, x-3.65, 3.6, 3.95, .08, CREAM)
    b.rect(0, 32, 4.05, 4.18, .12, CREAM); b.rect(0, 32, 4.18, 4.5, .05, CREAM); b.rect(0, 32, 4.38, 4.5, .22, CREAM); L.append(('shop', b, {}))
    b = Band(4.5, PORT, seed=2); b.ashlar(1.0, .5, PORT, .05, .05, wid=.03)                       # rusticated basement storey, 4 m bays
    for k in range(8):
        x = k*4+2; d = k % 4 == 1; y0 = 0 if d else 1.05; b.arch(x, 1.9, y0, 3.6, -.05, PORT)
        if d: b.arch(x, 1.6, 0, 3.45, -.35, IRON); b.rect(x-.72, x+.72, 0, 2.5, -.30, lin('16261d'), .3); [b.rect(x+q-.24, x+q+.24, a, a+.75, -.26, lin('1b2e24'), .3) for q in (-.36, .36) for a in (.25, 1.25)]; b.rect(x-.8, x+.8, 2.5, 2.62, -.22, PORT); b.glass(x-.7, x+.7, 2.62, 3.4, -.38, .5, 0, lambda X, Y: ((X-x)**2+(Y-2.62)**2 < .72**2) & (np.abs(((np.arctan2(Y-2.62, X-x)/3.1416*6) % 1)-.5) < .45))
        else: b.sash(x, 1.6, 1.05, 3.45, -.28, 3, 4, arch=True); b.rect(x-1.05, x+1.05, .88, 1.05, .12, PORT)
        b.shape(x-.22, x+.22, 3.3, 3.95, lambda X, Y: np.abs(X-x) < .11+(Y-3.3)*.15, .12, PORT)
    b.rect(0, 32, 0, .5, .10, tuple(.8*v for v in PORT)); b.rect(0, 32, 4.1, 4.5, .10, PORT); b.rect(0, 32, 4.38, 4.5, .22, PORT); L.append(('rust', b, {}))
    b = Band(4.5, CREAM, seed=3); b.ashlar(1.0, .45, CREAM, .035, .006)                           # piano nobile with pediments and half columns
    for k in range(8):
        x = k*4+2; y0, y1, w = .95, 3.35, 1.25; surround(b, x, w, y0, y1, .06, CREAM, .2, False, False); b.sash(x, w, y0, y1, -.22, 3, 4, lit=.25*(k == 5)); b.rect(x-1.0, x+1.0, y1+.2, y1+.36, .16, CREAM)
        if k % 2: b.shape(x-1.08, x+1.08, y1+.36, y1+.92, lambda X, Y: Y-y1-.36 < .52*(1-np.abs(X-x)/1.08), .20, CREAM); b.shape(x-.85, x+.85, y1+.42, y1+.80, lambda X, Y: Y-y1-.42 < .36*(1-np.abs(X-x)/.85), .08, CREAM)
        else: b.shape(x-1.08, x+1.08, y1+.36, y1+.86, lambda X, Y: (X-x)**2+(Y-y1+.80)**2 < 1.58**2, .20, CREAM); b.shape(x-.85, x+.85, y1+.42, y1+.80, lambda X, Y: (X-x)**2+(Y-y1+.80)**2 < 1.42**2, .08, CREAM)
        for q in (-1.0, 1.0): b.rect(x+q-.12, x+q+.12, y1-.05, y1+.2, .13, CREAM)
        ix, X, Y = b.win(k*4-.3, k*4+.3, 0, 4.5); t = np.clip(1-((X-k*4)/.27)**2, 0, 1)**.5; b.put(ix, np.broadcast_to(np.abs(X-k*4) < .27, (len(Y), X.shape[1])).copy(), np.broadcast_to(t*.26, (len(Y), X.shape[1])), np.array(CREAM, np.float32)); b.rect(k*4-.36, k*4+.36, 0, .35, .30, CREAM); b.rect(k*4-.36, k*4+.36, 4.1, 4.5, .30, CREAM); b.rect(k*4-.32, k*4+.32, 3.95, 4.02, .28, CREAM)
    for k in range(8): x = k*4+2; ix, X, Y = b.win(x-.85, x+.85, .12, .85); b.rect(x-.95, x+.95, 0, .95, .10, tuple(.4*v for v in CREAM)); b.rect(x-.95, x+.95, .8, .95, .24, CREAM); b.rect(x-.95, x+.95, 0, .12, .2, CREAM); [b.rect(x+q-.05, x+q+.05, .12, .8, .2, CREAM) for q in np.linspace(-.85, .85, 9)]
    L.append(('noble', b, {}))
    b = Band(3.5, CREAM, seed=4); b.ashlar(1.0, .4375, CREAM, .035, .006)
    for k in range(8): x = k*4+2; surround(b, x, 1.2, .75, 2.75, .07, CREAM, .17); b.sash(x, 1.2, .75, 2.75, -.20, 3, 4, lit=.3*(k == 2)); b.rect(k*4-.24, k*4+.24, 0, 3.5, .09, CREAM); b.rect(k*4-.16, k*4+.16, .1, 3.4, .07, CREAM)
    b.rect(0, 32, 0, .10, .10, CREAM); L.append(('upper', b, {}))
    b = Band(3.0, CREAM, seed=5); b.ashlar(1.0, .4, CREAM, .035, .006)                             # attic, dentils and main cornice
    for k in range(8): x = k*4+2; surround(b, x, 1.0, .35, 1.25, .05, CREAM, .13, False); b.sash(x, 1.0, .35, 1.25, -.18, 3, 2); b.rect(k*4-.24, k*4+.24, 0, 1.6, .09, CREAM)
    b.rect(0, 32, 1.6, 1.75, .10, CREAM); b.rect(0, 32, 2.05, 3.0, .20, CREAM); ix, X, Y = b.win(0, 32, 1.98, 2.18); b.put(ix, np.broadcast_to((X/.25) % 1 < .55, (len(Y), W)).copy(), .30, np.array(CREAM, np.float32)); b.rect(0, 32, 2.2, 2.38, .42, CREAM); b.rect(0, 32, 2.38, 2.62, .55, CREAM); b.rect(0, 32, 2.62, 3.0, .22, CREAM); L.append(('attic', b, dict(ao=.7)))
    b = Band(4.0, STUC, seed=6)                                                                   # white stucco terrace ground floor, 8 m houses
    b.ashlar(1.2, .4, STUC, .015, .022, wid=.014)
    for k in range(4):
        x = k*8+1.6; c = lin(['1a1c20', '15324a', '3a1014', '1d3a2a'][k]); b.rect(x-.95, x+.95, 0, 3.05, -.35, tuple(.55*v for v in STUC)); b.rect(x-.55, x+.55, .3, 2.3, -.42, c, .2); [b.rect(x+q-.19, x+q+.19, a, a+e, -.38, c, .2) for q in (-.26, .26) for a, e in ((.45, .55), (1.15, .85))]; b.rect(x-.04, x+.04, 1.3, 1.4, -.35, (.75, .55, .2), .25, .9); b.glass(x-.55, x+.55, 2.4, 2.95, -.42, .5, 0)
        for q in (-.85, .85): ix, X, Y = b.win(x+q-.2, x+q+.2, 0, 3.05); b.put(ix, np.broadcast_to(np.abs(X-x-q) < .17, (len(Y), X.shape[1])).copy(), np.broadcast_to(np.clip(1-((X-x-q)/.18)**2, 0, 1)**.5*.3+.05, (len(Y), X.shape[1])), np.array(STUC, np.float32), .5)
        b.rect(x-1.15, x+1.15, 3.0, 3.35, .38, STUC, .5); b.rect(x-1.25, x+1.25, 3.35, 3.45, .5, STUC, .5); b.rect(x-1.0, x+1.0, 0, .15, .2, (.4, .39, .37)); b.rect(x-.9, x+.9, .15, .3, .05, (.4, .39, .37))
        for q in (4.2, 6.6): surround(b, k*8+q, 1.15, .95, 3.0, .04, STUC, .12, False); b.sash(k*8+q, 1.15, .95, 3.0, -.18, 3, 4)
    b.rect(0, 32, 3.6, 3.8, .12, STUC); b.rect(0, 32, 3.8, 4.0, .26, STUC); L.append(('stucco0', b, dict(grime=.35)))
    b = Band(3.5, STUC, seed=7)
    for k in range(12): x = (k+.5)*32/12; surround(b, x, 1.1, .35, 2.75, .05, STUC, .14, False, False); b.sash(x, 1.1, .35, 2.75, -.18, 3, 4, lit=.3*(k == 7)); b.rect(x-.85, x+.85, 2.95, 3.08, .16, STUC)
    b.rect(0, 32, 0, .12, .40, STUC); b.railing(.12, 1.0, .36); b.rect(0, 32, 3.42, 3.5, .08, STUC); L.append(('stucco1', b, dict(grime=.35, ao=.6)))
    b = Band(2.0, PORT, seed=8); b.ashlar(1.0, .4, PORT, .06, .010); L.append(('plain', b, {}))
    b = Band(2.5, (.10, .11, .125), .55, 9); b.bricks([(.095, .105, .125), (.12, .125, .14), (.08, .085, .10), (.13, .13, .135)], (.03, .03, .035), .12, bw=.25, bh=.125, depth=.012)
    for k in range(8): x = k*4+2; b.rect(x-.95, x+.95, .1, 2.15, .3, tuple(.85*v for v in STUC)); b.rect(x-1.05, x+1.05, 2.0, 2.2, .42, (.15, .16, .17), .5); b.sash(x, 1.2, .35, 1.85, .16, 2, 4)
    L.append(('mansard', b, dict(ao=.8))); sheet('stone', L)
RED, STOCK, DARK = [(.30, .085, .05), (.36, .11, .06), (.26, .07, .045), (.33, .10, .07)], [(.42, .32, .19), (.36, .27, .165), (.46, .36, .22), (.30, .225, .15), (.39, .28, .16)], [(.17, .105, .075), (.21, .13, .09), (.14, .09, .07), (.24, .15, .10)]
WHITE = (.70, .68, .62)
def flat_arch(b, x, w, y, h, tone):
    b.shape(x-w/2-.2, x+w/2+.2, y, y+h, lambda X, Y: np.abs(X-x) < w/2+.02+(Y-y)*.35, .012, tone); [b.shape(x-w/2-.2, x+w/2+.2, y, y+h, lambda X, Y, k=k: np.abs((X-x)-k*(1+(Y-y)*.35/(w/2))) < .006, .0, tuple(.6*v for v in tone)) for k in np.linspace(-w/2, w/2, 12)]
def brick():
    r = np.random.default_rng(8); L = []
    b = Band(4.0, RED[0], seed=11); b.bricks(RED, seed=3)                                          # red brick mansion block, ground floor
    for a in (0, .8, 1.6, 2.4, 3.2): b.rect(0, 32, a, a+.24 if a else .5, .03, WHITE)
    for k in range(8):
        x = k*4+2
        if k % 4 == 1: b.arch(x, 2.3, 0, 3.5, .10, WHITE); b.arch(x, 1.7, 0, 3.2, -.35, (.05, .03, .02)); b.rect(x-.75, x+.75, 0, 2.3, -.32, lin('2a1a12'), .3); b.glass(x-.55, x-.08, .9, 2.1, -.36, .7, 0); b.glass(x+.08, x+.55, .9, 2.1, -.36, .7, 0); b.glass(x-.8, x+.8, 2.4, 3.1, -.36, .6, 0, lambda X, Y: (X-x)**2+(Y-2.35)**2 < .75**2)
        else: surround(b, x, 1.7, .9, 2.95, .06, WHITE, .2, True); b.sash(x-.45, .78, .9, 2.95, -.18, 1, 2); b.sash(x+.45, .78, .9, 2.95, -.18, 1, 2)
    b.rect(0, 32, 3.7, 3.85, .16, WHITE); b.rect(0, 32, 3.85, 4.0, .26, WHITE); L.append(('red0', b, {}))
    b = Band(3.4, RED[0], seed=12); b.bricks(RED, seed=4)
    for a in (0.0, 1.35): b.rect(0, 32, a, a+.2, .025, WHITE)
    for k in range(8): x = k*4+2; surround(b, x, 1.75, .7, 2.55, .06, WHITE, .2, k % 2 == 0); b.sash(x-.46, .8, .7, 2.55, -.18, 1, 2, lit=.25*(k == 3)); b.sash(x+.46, .8, .7, 2.55, -.18, 1, 2); b.rect(k*4-.32, k*4+.32, 0, 3.4, .10, None)
    L.append(('red1', b, {}))
    b = Band(3.4, STOCK[0], seed=13); b.bricks(STOCK, seed=5)
    for k in range(12): x = (k+.5)*32/12; flat_arch(b, x, 1.05, 2.55, .33, (.46, .20, .10)); b.rect(x-.525, x+.525, .65, 2.55, -.11, WHITE); b.sash(x, 1.0, .68, 2.53, -.13, 3, 4, lit=.3*(k in (4, 9))); b.rect(x-.64, x+.64, .54, .66, .08, WHITE)
    L.append(('stock1', b, {}))
    b = Band(4.0, STUC, seed=14); b.bricks(STOCK, y0=3.3, seed=6); b.ashlar(1.2, .41, STUC, .02, .02, y1=3.3, wid=.014)       # stock terrace: stuccoed ground floor
    for k in range(4):
        x = k*8+1.5; c = lin(['7a1012', '14181d', '1c4468', '2c5a3c'][k]); b.arch(x, 1.75, 0, 3.2, .05, WHITE); b.arch(x, 1.4, 0, 3.05, -.22, WHITE); b.rect(x-.5, x+.5, .15, 2.25, -.26, c, .2); [b.rect(x+q-.17, x+q+.17, a, a+e, -.23, c, .2) for q in (-.24, .24) for a, e in ((.35, .6), (1.2, .8))]; b.rect(x-.6, x+.6, 0, .15, .05, (.42, .41, .39)); b.glass(x-.58, x+.58, 2.38, 3.0, -.28, .55, 0, lambda X, Y: ((X-x)**2+(Y-2.38)**2 < .58**2) & (np.abs(((np.arctan2(Y-2.38, X-x)/3.1416*5) % 1)-.5) < .44)); b.rect(x-.05, x+.05, 1.15, 1.21, -.2, (.75, .55, .2), .25, .9)
        for q in (4.0, 6.65): b.rect(k*8+q-.6, k*8+q+.6, .95, 2.9, -.10, WHITE); b.sash(k*8+q, 1.1, .97, 2.88, -.13, 3, 4); b.rect(k*8+q-.7, k*8+q+.7, .82, .95, .08, WHITE)
    b.rect(0, 32, 3.2, 3.36, .10, STUC); L.append(('stock0', b, dict(grime=.4)))
    b = Band(4.0, DARK[0], seed=15); b.bricks(STOCK, y0=0, seed=7)                                 # pub and small shops, 8 m units
    for k, (t, c, g, f) in enumerate((('THE GILDED HERON', '0f2a20', 'd9b25a', 'serif'), ('Marlowe & Pike', '7a1518', 'f0e2c0', 'ital'), ('CORNERSTONE COFFEE', '1c2a3c', 'f2efe6', 'sans'), ("Tolliver's Fish Bar", '1f5a78', 'ffffff', 'slab'))):
        x = k*8+4; c = lin(c); g = lin(g); b.rect(x-3.75, x+3.75, 0, 3.75, .06, c, .35); b.rect(x-3.75, x+3.75, 2.95, 3.55, .10, c, .3); b.rect(x-3.8, x+3.8, 3.55, 3.75, .24, c, .3); b.text(t, x, 3.24, .36, g, f, maxw=6.4)
        for a, w in ((-2.55, 1.9), (.0, 1.9), (2.55, 1.9)):
            if a == 2.55 or (k == 0 and a == -2.55): b.rect(x+a-.6, x+a+.6, .05, 2.75, -.2, tuple(.7*v for v in c), .3); b.glass(x+a-.42, x+a+.42, .95, 2.15, -.24, .8, 0); b.glass(x+a-.5, x+a+.5, 2.3, 2.7, -.24, .6, 0)
            else:
                b.glass(x+a-w/2, x+a+w/2, .75, 2.75, -.08, .9, 0); [b.rect(x+a+q-.03, x+a+q+.03, .75, 2.75, .0, c, .3) for q in ((-.32, .32) if k != 2 else (0,))]; b.rect(x+a-w/2, x+a+w/2, 2.15, 2.21, .0, c, .3); b.rect(x+a-w/2, x+a+w/2, .15, .6, .10, c, .3)
        for q in (-3.6, -1.25, 1.25, 3.6): b.rect(x+q-.13, x+q+.13, 0, 2.95, .16, c, .3); b.rect(x+q-.17, x+q+.17, 2.7, 2.95, .22, g if k == 0 else c, .3)
    L.append(('pub', b, {}))
    b = Band(3.6, DARK[0], seed=16); b.bricks(DARK, (.30, .27, .23), seed=8)                       # riverside warehouse
    for k in range(8):
        x = k*4+2; door = k % 4 == 2; w, y0 = (1.9, .0) if door else (1.7, .75); b.arch(x, w+.5, y0, 3.12, .03, (.33, .16, .09)); b.arch(x, w, y0, 2.9, -.25, IRON)
        b.sash(x, w-.06, y0+.02, 2.87, -.24, 4, 5, (.03, .05, .06) if k % 2 else (.10, .11, .11), .35*(k in (1, 6)), .3, True)
        if door: b.rect(x-1.15, x+1.15, 0, .16, .4, (.05, .06, .07), .5); b.railing(.16, 1.05, .34)
        else: b.rect(x-w/2-.2, x+w/2+.2, y0-.16, y0, .10, (.45, .42, .36))
        if k % 2 == 0: b.shape(k*4-.2, k*4+.2, 1.6, 2.0, lambda X, Y: np.maximum(np.abs(X-k*4), np.abs(Y-1.8)) < .17-.0*X, .05, IRON, .5)
    L.append(('ware', b, {}))
    b = Band(3.2, (.55, .50, .42), seed=17); b.bricks([(.50, .42, .32), (.55, .46, .35), (.47, .39, .30)], (.45, .42, .37), .08, seed=9)      # modern riverside flats
    for k in range(8):
        x = k*4+2; b.rect(x-1.55, x+1.55, .0, 2.75, -.45, (.10, .105, .11)); [b.glass(x+q-.72, x+q+.72, .12, 2.65, -.5, .35*(r.random() < .3), .5) for q in (-.77, .77)]
        if k % 2: b.rect(x-1.7, x+1.7, -.1, .16, .5, (.35, .35, .35)); ix, X, Y = b.win(x-1.65, x+1.65, .16, 1.15); b.put(ix, np.ones((len(Y), X.shape[1]), bool), .45, np.broadcast_to(np.array((.20, .25, .27), np.float32), (len(Y), X.shape[1], 3))*(1+.2*(Y[..., None]-.6)), .08, .5); b.rect(x-1.7, x+1.7, 1.12, 1.18, .5, (.5, .5, .5), .3, .8)
    b.rect(0, 32, 2.95, 3.2, .03, (.42, .41, .39)); L.append(('flats', b, dict(ao=.6)))
    b = Band(2.0, STOCK[0], seed=18); b.bricks(STOCK[:4]+[DARK[1]], seed=10); L.append(('plain', b, dict(grime=.9)))
    b = Band(1.2, WHITE, seed=19); b.rect(0, 32, 0, .25, .05, WHITE); ix, X, Y = b.win(0, 32, .25, .45); b.put(ix, np.broadcast_to((X/.25) % 1 < .55, (len(Y), W)).copy(), .15, np.array(WHITE, np.float32)); b.rect(0, 32, .45, .62, .25, WHITE); b.rect(0, 32, .62, .80, .34, WHITE); b.rect(0, 32, .80, 1.1, .05, WHITE); b.rect(0, 32, 1.1, 1.2, .16, WHITE); L.append(('cornice', b, dict(ao=.8)))
    b = Band(3.2, (.44, .43, .41), seed=20)                                                          # post-war office
    for k in range(16): x = k*2+1; b.rect(x-.85, x+.85, .85, 2.85, -.12, (.12, .13, .13)); b.glass(x-.8, x+.8, .9, 2.8, -.16, .25*(r.random() < .25), .6); b.rect(x-.8, x+.8, .1, .8, .02, (.38, .40, .41), .6); b.rect(k*2-.12, k*2+.12, 0, 3.2, .16, (.52, .51, .48))
    L.append(('office', b, {})); sheet('brick', L)
HONEY, RAG, GRAN = (.50, .405, .255), (.40, .37, .315), (.34, .335, .325)
def lancet(b, x, w, y0, y1, z, col, lit=0., mul=1):
    """pointed window with mullions and simple tracery"""
    b.arch(x, w+.24, y0-.05, y1+.18, .05, col, point=.35); b.arch(x, w, y0, y1, z, tuple(.35*v for v in col), point=.35); r = w/2; k = 1.35; f = lambda X, Y: (Y < y1-r*k) | (np.abs(X-x)/r < .94-(np.maximum(Y-(y1-r*k), 0)/(r*k))**1.7); b.glass(x-r+.05, x+r-.05, y0+.05, y1, z-.04, lit, 0, f, (.12, .135, .15))
    for q in np.linspace(-r, r, mul+2)[1:-1]: b.shape(x+q-.05, x+q+.05, y0, y1, f, z+.07, col)
    for q in (.38, .72): b.shape(x-r, x+r, y0+(y1-y0)*q-.045, y0+(y1-y0)*q+.045, f, z+.06, col)
def mark():
    r = np.random.default_rng(5); L = []
    b = Band(5.0, HONEY, seed=21); b.ashlar(.8, .35, HONEY, .05, .008)                              # palace: perpendicular bays, 4 m
    for k in range(8):
        x = k*4+2; [lancet(b, x+q, 1.05, .75, 4.0, -.22, HONEY, .0, 1) for q in (-.72, .72)]; b.rect(x-1.45, x+1.45, 4.25, 4.33, .10, HONEY); [b.shape(x+q-.2, x+q+.2, 4.4, 4.8, lambda X, Y, q=q: (X-x-q)**2+(Y-4.6)**2 < .15**2, -.08, tuple(.5*v for v in HONEY)) for q in (-1.05, -.35, .35, 1.05)]; [b.rect(x+q-.12, x+q+.12, .12, .55, -.05, tuple(.65*v for v in HONEY)) for q in np.linspace(-1.2, 1.2, 7)]
        b.rect(k*4-.38, k*4+.38, 0, 5, .30, HONEY); [b.arch(k*4+q, .22, a, a+1.35, .22, tuple(.7*v for v in HONEY), point=.4) for q in (-.17, .17) for a in (.3, 1.95, 3.5)]
    b.rect(0, 32, 4.86, 5, .16, HONEY); L.append(('gothic', b, dict(ao=.8)))
    b = Band(2.5, HONEY, seed=22); [b.arch(k*.8+.4, .56, .35, 1.75, -.10, tuple(.62*v for v in HONEY), point=.4) for k in range(40)]; [b.rect(k*.8+.36, k*.8+.44, .35, 1.7, -.03, HONEY) for k in range(40)]; b.rect(0, 32, 0, .2, .08, HONEY); b.rect(0, 32, 1.95, 2.1, .10, HONEY); [b.shape(k*.8, k*.8+.8, 2.1, 2.5, lambda X, Y, k=k: (X-k*.8-.4)**2+(Y-2.3)**2 < .13**2, -.07, tuple(.5*v for v in HONEY)) for k in range(40)]; L.append(('tracery', b, {}))
    b = Band(4.0, RAG, seed=23); rr = np.random.default_rng(1)                                      # castle ragstone rubble: irregular courses
    y = 0.; 
    while y < 4: h = rr.uniform(.14, .34); h = 4-y if 4-y-h < .14 else h; b.ashlar(rr.choice([.4, .5, .64, .8]), h, tuple(np.array(RAG)*rr.uniform(.82, 1.16)), .17, .035, y0=y, y1=y+h, seed=int(y*100), wid=.02); y += h
    b.z += .03*nz(b.H, W, 9, 5); b.c *= (1+.12*nz(b.H, W, 14, 6))[..., None]; b.ro[:] = .95; L.append(('rag', b, dict(grime=1.2)))
    b = Band(3.0, GRAN, seed=24); b.ashlar(1.6, .6, GRAN, .08, .03, y1=3.0, wid=.022); b.c *= (1+.07*nz(b.H, W, 1.6, 8))[..., None]; b.ro[:] = .7; L.append(('granite', b, dict(grime=1.)))
    TB = (.47, .445, .39); b = Band(5.0, TB, seed=25); b.ashlar(1.0, .5, TB, .08, .014)             # bridge towers: cornish granite with mullioned windows
    for k in range(8): x = k*4+2; b.rect(x-1.15, x+1.15, .8, 4.0, .05, (.56, .54, .49)); [b.rect(x+q-.3, x+q+.3, .95, 2.3, -.25, (.1, .1, .1)) for q in (-.7, 0, .7)]; [b.glass(x+q-.27, x+q+.27, .98, 2.27, -.28, 0, 0) for q in (-.7, 0, .7)]; [b.arch(x+q, .6, 2.42, 3.85, -.25, (.1, .1, .1), point=.3) for q in (-.7, 0, .7)]; [b.arch(x+q, .54, 2.45, 3.82, -.28, (.10, .12, .14), .1, .6, point=.3) for q in (-.7, 0, .7)]; b.rect(x-1.3, x+1.3, 4.05, 4.2, .16, (.56, .54, .49))
    b.rect(0, 32, 0, .25, .14, (.56, .54, .49)); b.rect(0, 32, 4.75, 5, .2, (.56, .54, .49)); L.append(('tower', b, {}))
    def curtain(seed, tone, mull, f):
        b = Band(4.0, mull, .4, seed); rr = np.random.default_rng(seed)
        for k in range(24): x = k*32/24; b.glass(x+.03, x+32/24-.03, .62, 4.0, -.05, .12*(rr.random() < .15), .25, None, tuple(np.array(tone)*rr.uniform(.85, 1.15))); b.rect(x+.03, x+32/24-.03, .05, .60, -.04, tuple(np.array(tone)*.55), .12, .5)
        f(b); return b
    L.append(('glass', curtain(26, (.20, .29, .34), (.30, .32, .33), lambda b: [b.rect(k*32/24-.035, k*32/24+.035, 0, 4, .10, (.42, .44, .45), .35, .7) for k in range(24)]), dict(grime=.2, ao=.4, streak=.1)))
    def dia(b):
        ix, X, Y = b.win(0, 32, 0, 4); a, c = (X/4+Y/4) % 1, (X/4-Y/4) % 1; dk = (np.floor(X/4+Y/4)+0*Y) % 4 == 0; t = b.c[ix]; t[dk] *= .42; b.c[ix] = t; b.put(ix, (np.abs(a-.5) > .462) | (np.abs(c-.5) > .462), .12, np.array((.62, .64, .64), np.float32), .35, .4)
    L.append(('diagrid', curtain(27, (.17, .27, .28), (.3, .32, .33), dia), dict(grime=.2, ao=.4, streak=.1)))
    b = Band(2.0, (.20, .235, .235), .5, 28); [b.rect(k*.8-.03, k*.8+.03, 0, 2, .05, (.23, .27, .265), .5) for k in range(40)]; b.rect(0, 32, 0, .05, .03, (.23, .27, .265)); L.append(('lead', b, dict(grime=1.3)))
    P2 = (.62, .60, .55); b = Band(2.5, P2, seed=29); b.ashlar(1.25, .5, P2, .05, .012); L.append(('portland', b, dict(grime=1.)))
    sheet('mark', L)
if __name__ == '__main__':
    fj = f'{TEX}/bands.json'; BANDS = json.load(open(fj)) if os.path.exists(fj) else {}
    for n in ONLY: {'stone': stone, 'brick': brick, 'mark': mark}[n](); json.dump(BANDS, open(fj, 'w'))
