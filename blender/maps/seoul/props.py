"""Instanced street furniture for Seoul: prototypes -> out/seoul/props.glb, placement -> props.json; plants -> scatter.bin.
Prototypes stand at the origin and face three.js +Z (Blender -Y). Run after world.py."""
from layout import *
import json
from scipy.interpolate import LinearNDInterpolator
r = np.random.default_rng(5); reset(); PROTO = {}; J = {}; Z_ = np.load(os.path.join(RAW, 'terrain.npz')); surf = LinearNDInterpolator(Z_['pts'], Z_['z']); LM = json.load(open(os.path.join(RAW, 'landmarks.json'))); KO = np.array(LM['keepout']); import layout; layout._L[:] = [tuple(l) for l in LM['lights']]; layout._kd = None
# ---- one palette texture for everything opaque, one for everything glowing
PAL = dict(steel=(.42,.43,.44,.35,.9), dark=(.025,.026,.03,.5,.2), white=(.74,.73,.70,.4,0), grey=(.30,.31,.32,.6,0), orange=(.75,.20,.02,.25,.1), silver=(.45,.46,.48,.25,.6), black=(.012,.012,.014,.2,.3), blue=(.02,.10,.42,.3,0), green=(.03,.28,.08,.3,0), red=(.42,.02,.02,.35,0), glass=(.02,.03,.04,.06,.2), rubber=(.018,.018,.019,.9,0), skin=(.48,.27,.17,.7,0), navy=(.02,.03,.08,.8,0), beige=(.42,.36,.27,.8,0), wood=(.24,.12,.06,.7,0), yellow=(.70,.42,.02,.5,0), leaf=(.05,.11,.03,.9,0))
GLOW = dict(lamp=(1,.74,.42), head=(1,.93,.78), tail=(.8,.02,.01), ad=(.55,.75,1), adw=(1,.95,.85), led=(1,.45,.05), wind=(1,.86,.66), gsig=(.05,1,.35))
def pal(name, items, px=8, n=8):
    A = np.ones((2, n*px, n*px, 4), np.float32); sr = lambda x: np.where(np.asarray(x) < .0031308, 12.92*np.asarray(x), 1.055*np.asarray(x)**(1/2.4)-.055)
    for i, v in enumerate(items): y, x = i//n*px, i % n*px; A[0, y:y+px, x:x+px, :3] = sr(v[:3]); A[1, y:y+px, x:x+px, :3] = (1, v[3], v[4]) if len(v) > 3 else (1, .5, 0)
    out = []
    for q, k in zip(A, 'cm'): im = bpy.data.images.new(f'{name}_{k}', n*px, n*px); im.colorspace_settings.name = 'sRGB' if k == 'c' else 'Non-Color'; im.pixels.foreach_set(q.ravel()); im.update(); im.pack(); out.append(im)
    return out
PM = mat('PropPalette', rough=.6); PM.use_backface_culling = True; nt = PM.node_tree; b = nt.nodes['Principled BSDF']; ims = pal('pal', list(PAL.values())); T_ = [nt.nodes.new('ShaderNodeTexImage') for _ in ims]; T_[0].image, T_[1].image = ims; s_ = nt.nodes.new('ShaderNodeSeparateColor'); L = nt.links.new; L(T_[0].outputs[0], b.inputs['Base Color']); L(T_[1].outputs[0], s_.inputs[0]); L(s_.outputs[1], b.inputs['Roughness']); L(s_.outputs[2], b.inputs['Metallic'])
GM = mat('NeonProps', (0, 0, 0), rough=.5); GM.use_backface_culling = True; nt = GM.node_tree; b = nt.nodes['Principled BSDF']; t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = pal('glow', list(GLOW.values()))[0]; nt.links.new(t_.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 5.
KEY = {k: (0, i) for i, k in enumerate(PAL)} | {k: (1, i) for i, k in enumerate(GLOW)}
class Geo:
    def __init__(s): s.V = []; s.F = []; s.U = []; s.M = []
    def add(s, V, F, m): k = len(s.V); g, i = KEY[m]; s.V += [tuple(map(float, v)) for v in V]; s.F += [tuple(k+j for j in f) for f in F]; s.U += [((i % 8+.5)/8, (i//8+.5)/8)]*len(V); s.M += [g]*len(F)
    def box(s, c, h, m, taper=1., skip=()):
        q = [(c[0]+a*k*h[0], c[1]+b*k*h[1], c[2]+z*h[2]) for z, k in ((-1, 1), (1, taper)) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for n, f in enumerate(((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))):
            if n not in skip: s.add([q[i] for i in f], [(0,1,2,3)], m)
    def cyl(s, a, b, r0, r1, m, n=6, cap=False):
        a, b = Vector(a), Vector(b); t = (b-a).normalized(); u = t.orthogonal().normalized(); w = t.cross(u); V = [p+(u*math.cos(k/n*2*math.pi)+w*math.sin(k/n*2*math.pi))*q for p, q in ((a, r0), (b, r1)) for k in range(n)]; s.add(V, [(k, (k+1) % n, (k+1) % n+n, k+n) for k in range(n)]+([tuple(range(n))[::-1], tuple(range(n, 2*n))] if cap else []), m)
    def loft(s, prof, m, cap=True):                        # sections [(y, z0, z1, half width bottom, half width top)]
        V = [p for y, z0, z1, a, b in prof for p in ((-a, y, z0), (a, y, z0), (b, y, z1), (-b, y, z1))]; F = [(i*4+j, i*4+(j+1) % 4, i*4+4+(j+1) % 4, i*4+4+j) for i in range(len(prof)-1) for j in range(4)]; F = [f[::-1] for f in F]+([(0,1,2,3), tuple(len(V)-4+q for q in (3,2,1,0))] if cap else []); s.add(V, F, m)
    def wheel(s, x0, x1, y, r, hub):                       # tyre tread, outer face and rim
        for n, a, b, q, m in ((8, x0, x1, r, 'rubber'), (8, x1+.004*np.sign(x1), x1, r*.62, hub)):
            V = [(x, y+q*math.cos(k/n*2*math.pi), r+q*math.sin(k/n*2*math.pi)) for x in (a, b) for k in range(n)]; f = tuple(range(n, 2*n)) if m == 'rubber' else tuple(range(n)); sd = 1 if x1 > 0 else -1; s.add(V, ([(k, (k+1) % n, (k+1) % n+n, k+n)[::sd] for k in range(n)] if m == 'rubber' else [])+[f[::sd]], m)
    def done(s, name, lamp=.45):
        o = mesh_obj(name, s.V, s.F, [PM, GM] if 1 in s.M else [PM], s.M, smooth=False); me = o.data; li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(s.U, np.float32)[li].ravel()); a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); z = np.array(s.V)[:, 2]; c = np.ones((len(z), 4), np.float32); c[:, 1] = .6+.4*np.clip(z/1.2, 0, 1); c[:, 3] = lamp(np.array(s.V)) if callable(lamp) else lamp; a.data.foreach_set('color', c.ravel()); me.color_attributes.active_color_index = 0; PROTO[name] = o; J[name] = []
# ---- street lamp: tapered pole, arm of 4.4 m towards the road, flat LED head
G = Geo(); G.cyl((0, 0, -.4), (0, 0, .7), .16, .15, 'dark', 8); G.cyl((0, 0, .7), (0, 0, 9.3), .10, .06, 'grey', 8); [G.cyl(a, b_, .05, .045, 'grey', 5) for a, b_ in (((0, 0, 9.1), (0, -2.0, 9.85)), ((0, -2.0, 9.85), (0, -4.0, 9.97)))]; G.box((0, -4.35, 9.96), (.19, .62, .05), 'grey', .85); G.box((0, -4.35, 9.895), (.16, .53, .012), 'lamp'); G.done('streetlamp', lambda V: np.clip(.15+.8*np.exp(-((V[:, 2]-9)/3.5)**2), 0, 1))
# ---- cars and buses, parked or waiting outside the barrier; front towards -Y
def car(name, body, taxi=False, suv=False):
    G = Geo(); h = .16 if suv else 0; G.loft([(-2.25, .38, .62, .80, .74), (-2.05, .22, .74+h, .90, .84), (-.95, .20, .93+h, .92, .86), (1.55, .20, .98+h, .92, .86), (2.1, .24, .94+h, .90, .82), (2.28, .42, .82, .84, .78)], body); G.loft([(-1.02, .92+h, .94+h, .84, .82), (-.30, .92+h, 1.40+h, .84, .64), (.95, .92+h, 1.43+h, .84, .64), (1.72 if not suv else 2.0, .92+h, 1.0+h, .82, .78)], 'glass'); G.box((0, .33, 1.415+h), (.62, .62, .022), body, .96)
    for y in (-1.38, 1.40): [G.wheel(x*.72, x*.935, y, .33, 'silver') for x in (-1, 1)]
    [G.box((x*.62, -2.17, .62), (.17, .06, .06), 'head') or G.box((x*.66, 2.24, .76), (.16, .05, .06), 'tail') for x in (-1, 1)]; G.box((0, -2.25, .46), (.35, .03, .08), 'black')
    if taxi: G.box((0, .2, 1.52+h), (.28, .12, .09), 'led')
    G.done(name)
car('taxi', 'orange', True); car('sedan', 'black'); car('sedan2', 'white'); car('suv', 'silver', suv=True)
def bus(name, body):
    G = Geo(); G.box((0, 0, 1.75), (1.25, 5.8, 1.40), body, skip=(0,)); G.box((0, 0, 2.05), (1.262, 5.4, .52), 'glass', skip=(0, 1)); G.box((0, -5.805, 1.95), (1.12, .02, .78), 'glass'); G.box((0, -5.83, 2.95), (.95, .01, .13), 'led'); G.box((0, 5.82, 2.1), (1.0, .01, .5), 'glass'); G.box((0, 0, 3.22), (1.0, 5.0, .10), 'white'); [G.box((1.268*x, y, 2.05), (.004, .62, .46), 'wind') for x in (-1, 1) for y in (-4., -2.5, -1., .5, 2., 3.5)]
    for y in (-3.6, 3.4): [G.cyl((x*.95, y, .48), (x*1.27, y, .48), .48, .48, 'rubber', 12, True) or G.cyl((x*1.2, y, .48), (x*1.285, y, .48), .28, .28, 'silver', 8, True) for x in (-1, 1)]
    [G.box((x*.95, -5.82, .75), (.18, .02, .09), 'head') or G.box((x*1.05, 5.82, 1.0), (.10, .02, .2), 'tail') for x in (-1, 1)]; G.done(name)
bus('bus_blue', 'blue'); bus('bus_green', 'green')
# ---- bus stop with lit advert, bench, line sign; open side towards -Y
G = Geo(); [G.box((x, .9, 1.25), (.05, .05, 1.25), 'dark') for x in (-3, -1, 1, 3)]; G.box((0, .25, 2.56), (3.3, .95, .06), 'dark'); G.box((0, .1, 2.49), (3.0, .5, .012), 'adw'); G.box((0, .93, 1.35), (3., .012, 1.0), 'glass'); G.box((3.05, .2, 1.3), (.07, .65, 1.05), 'dark'); G.box((3.125, .2, 1.32), (.006, .58, .95), 'ad'); G.box((2.975, .2, 1.32), (.006, .58, .95), 'adw'); G.box((-.4, .55, .45), (1.6, .2, .035), 'wood'); [G.box((x, .55, .22), (.04, .16, .22), 'dark') for x in (-1.8, 1.)]; G.box((-3.5, -.3, 1.5), (.04, .04, 1.5), 'grey'); G.box((-3.5, -.3, 2.75), (.32, .04, .32), 'blue'); G.box((0, -.72, 2.72), (1.3, .03, .16), 'led'); G.done('busstop', .8)
# ---- small things
G = Geo(); G.cyl((0, 0, 0), (0, 0, .85), .08, .075, 'steel', 8, True); G.cyl((0, 0, .70), (0, 0, .78), .083, .083, 'yellow', 8); G.done('bollard', .6)
G = Geo(); G.box((0, 0, .95), (.48, .38, .95), 'red'); G.box((0, -.385, 1.2), (.40, .01, .58), 'adw'); G.box((1.02, 0, .95), (.48, .38, .95), 'blue'); G.box((1.02, -.385, 1.2), (.40, .01, .58), 'ad'); G.done('vending', .7)
G = Geo(); G.cyl((0, 0, -.3), (0, 0, 6.4), .13, .09, 'grey', 8); G.cyl((0, 0, 6.1), (0, -4.6, 6.6), .06, .05, 'grey', 5); G.box((0, -4.0, 6.05), (.62, .14, .20), 'dark'); G.box((.36, -4.0+.15, 6.05), (.13, .012, .13), 'tail'); G.box((-.36, -4.0-.15, 6.05), (.13, .012, .13), 'gsig'); G.done('signal', .5)
G = Geo(); G.box((0, 0, .24), (1.1, .42, .24), 'grey'); [G.box((x, 0, .62), (.30, .30, .22), 'leaf', .75) for x in (-.7, 0, .7)]; G.done('planter', .6)
for k in range(2):                                        # groups of people on the pavement
    G = Geo(); q = np.random.default_rng(k+3)
    for i in range(3):
        x, y = q.uniform(-1.5, 1.5), q.uniform(-.7, .7); h = q.uniform(.92, 1.05); top = ['navy', 'beige', 'white', 'black', 'red', 'grey'][q.integers(6)]; [G.cyl((x+o*.09, y, 0), (x+o*.08, y, .85*h), .06, .08, ['navy', 'black', 'grey'][q.integers(3)], 4) for o in (-1, 1)]; G.box((x, y, 1.14*h), (.17, .11, .30*h), top, 1.12); G.box((x, y, 1.60*h), (.075, .09, .11), 'skin', .85); G.box((x, y+.015, 1.69*h), (.088, .10, .055), 'black', .8); [G.cyl((x+o*.21, y, 1.38*h), (x+o*.25, y-.08, .85*h), .05, .035, top, 4) for o in (-1, 1)]
    G.done(f'people{k}', .65)
# ================================================================== placement
face = lambda f: math.atan2(f[0], -f[1])
kz = lambda i, l: P[i % N, 2]+bank[i % N]*BC(l)          # height of the pavement
def put(k, i, sg, lat, z=None, yaw=None, toward='road', ds=0.):
    i = int(i) % N; p = P[i]+LN[i]*sg*lat+T[i]*ds; f = {'road': -LN[i]*sg, 'along': T[i], 'against': -T[i]}[toward]; zz = kz(i, sg*lat)+.07 if z is None else z; J[k].append([round(float(v), 2) for v in (p[0], zz, -p[1])]+[round(float(face(f) if yaw is None else yaw), 3), 1., .8]); used.append((p[0], p[1]))
used = []
for i, s in LAMPS:
    u = URB[s][i]; g = float(surf(np.array([(P[i]+LN[i]*s*(HALF+3.4))[:2]]))[0]) if not u and not BRI[i] else P[i, 2]+.05
    if BRI[i]: put('streetlamp', i, s, HALF+1.75, kz(i, s*EDGE)-.3)
    else: put('streetlamp', i, s, EDGE+1., min(g, kz(i, s*EDGE)+.05) if g == g and not u else kz(i, s*EDGE))
free = lambda i, s, d=5.: tree.query((P[i % N]+LN[i % N]*s*(EDGE+1.4))[:2])[0] > EDGE+.9 and all(math.dist((P[i % N]+LN[i % N]*s*(EDGE+2.))[:2], q) > d for q in used)
GAN = [(IX['ap2']+4, N, 1), (IX['ap2']+4, N, -1), (0, br[0]-16, 1), (0, br[0]-16, -1), (br[1]+16, IX['gate']+150, 1), (br[1]+16, IX['kwa'], -1), (IX['kwa']+20, IX['gat2']+50, -1)]
for a, b, s in GAN:                                       # kerbside: parked cars in both directions, bus stops, planters
    pal_ = a == IX['kwa']+20
    for i in range(a+10, b-8, 95):
        if pal_ or not free(i, s, 9): continue
        put('busstop', i, s, EDGE+4.7); 
        if r.random() < .75 and free(i+3, s, 7): put(['bus_blue', 'bus_green'][r.integers(2)], i+2, s, EDGE+1.75, toward='along' if s < 0 else 'against')
    for i in range(a+4, b-3, 4):
        if free(i, s, 5.4) and r.random() < (.30 if pal_ else .44): put(['taxi', 'sedan', 'sedan2', 'suv'][r.choice(4, p=[.34, .26, .22, .18])], i, s, EDGE+1.45, toward='along' if s < 0 else 'against')
    for i in range(a+2, b-2, 9):
        q = r.random()
        if q < .42: put(f'people{r.integers(2)}', i, s, EDGE+5.+r.uniform(-.4, .4), yaw=r.uniform(0, 6.3))
        elif q < .52 and not pal_: put('vending', i, s, EDGE+6.2)
        elif q < .70: put('planter', i, s, EDGE+4.3)
for i, s in ((118, -1), (br[1]+14, -1), (IX['kwa']+70, -1)): put('signal', i, s, EDGE+.7, toward='road')
# ================================================================== plants
KIND = ['pine', 'ginkgo', 'zelkova', 'bush', 'grass']; SC = []; kot = cKDTree(KO[:, :2]); H, _ = fields(); slope = np.hypot(*np.gradient(H, CELL)); us = cKDTree(np.array(used))
def plant(k, x, y, z, r1=None): SC.append((KIND.index(k), x, z, -y, r.random() if r1 is None else r1, r.random(), float(sunvis(x, y, z+2)[0])))
for a, b, s in GAN+[(IX['riv1']-60, br2[0]-16, 1), (IX['riv1']-60, br2[0]-16, -1), (br2[1]+16, IX['ap2'], 1), (br2[1]+16, IX['ap2'], -1)]:   # street trees: ginkgo avenue every 14 m
    for i in range(a+3, b-2, 7):
        if tree.query((P[i % N]+LN[i % N]*s*(EDGE+3.6))[:2])[0] < EDGE+3.2: continue
        p = P[i % N]+LN[i % N]*s*(EDGE+3.8); e_ = p[:2]-GATE
        if abs(e_[0]*GDIR[1]-e_[1]*GDIR[0]) < 34 and -90 < e_@GDIR < 0: continue      # keep the view of the palace gate open
        if us.query(p[:2])[0] > 1.5: plant('ginkgo' if (i//7) % 9 else 'zelkova', p[0], p[1], kz(i, s*EDGE)+.05, r.uniform(.15, .55))
blocked = lambda x, y, m: np.array([any(math.hypot(x[a]-KO[b, 0], y[a]-KO[b, 1]) < KO[b, 2]+m for b in L_) for a, L_ in enumerate(kot.query_ball_point(np.stack([x, y], 1), 60))])
cnt = {'pine': 1350, 'ginkgo': 400, 'zelkova': 780, 'bush': 1400, 'grass': 4600}
for k, n in cnt.items():
    got = 0; lo, hi = {'grass': (EDGE+.4, EDGE+18), 'bush': (EDGE+1.8, 74), 'pine': (EDGE+6, 230), 'ginkgo': (EDGE+5, 110), 'zelkova': (EDGE+6, 260)}[k]
    for _ in range(40):
        if got >= n: break
        m = 5000; i = np.where(r.random(m) < .82, r.integers(IX['buk1']-20, IX['riv1']+60, m), r.integers(0, N, m)) % N; la = (lo+(hi-lo)*r.random(m)**1.8)*r.choice([-1, 1], m); x, y = P[i, 0]+LN[i, 0]*la, P[i, 1]+LN[i, 1]*la; d, j = tree.query(np.stack([x, y], 1)); z = surf(np.stack([x, y], 1)); l2 = latof(x, y, j); urb = np.where(l2 > 0, URB[1][j], URB[-1][j]) & (d < WALK+.8) | FLAT[j] & (d < 58); rv = river(x, y); hill = (x > -520) & (x < 190) & (y > 95) & ~FLAT[j]; r_ = r.random(m); dn = fbm(x, y, 1/70, 3, 71)
        ok = np.isfinite(z) & (d > lo-.1) & ~urb & (rv > 7) & ~(TUN[j] & (d < EDGE+13)) & ~(BRI[j] & (d < EDGE+8)); ok &= ~blocked(x, y, 1. if k in ('grass', 'bush') else 3.5); sea = (l2 > 0) & (j > tu[1]-4) & (j < br2[0]+10); ok &= {'pine': hill & (dn > -.12), 'ginkgo': (hill & (dn < .0) & (r_ < .8)) | (~hill & (r_ < .15)), 'zelkova': hill & (dn < .25) | (r_ < .35), 'bush': hill | (r_ < .35), 'grass': d < EDGE+20}[k]
        if k not in ('bush', 'grass'): ok &= ~sea & ((y > 90) | (y < -170))
        w = np.where(ok)[0][:n-got]; [plant(k, x[q], y[q], z[q]) for q in w]; got += len(w)
    print(k, got, flush=True)
FQ = [np.array(q) for q in LM['foot']]; FC = cKDTree([q.mean(0) for q in FQ]); zf_ = lambda q: float(surf(np.array([q]))[0])-.02
def bldg(p, m):                                           # inside or within m of a building
    for i in FC.query_ball_point(p, 75):
        q = FQ[i]; e = np.roll(q, -1, 0)-q; n = np.c_[e[:, 1], -e[:, 0]]/np.linalg.norm(e, axis=1)[:, None]
        if ((p-q)*n).sum(1).max() < m: return True
    return False
GR = []                                                   # groves wherever the pavement of a city block stays free of buildings
for a in range(0, N, 24):
    for sg in (1, -1):
        if FLAT[a] and FLAT[(a+24) % N]: GR.append((a, a+24, sg, 7))
for a, b, sg, n in GR:
    got = []
    for _ in range(120):
        if len(got) >= n: break
        i = int(r.integers(a, b)) % N; q = P[i, :2]+LN[i, :2]*sg*r.uniform(WALK+3, 57); 
        if tree.query(q)[0] < WALK+2 or bldg(q, 3.2) or blocked(q[:1], q[1:], 1.)[0] or any(math.dist(q, g) < 5.5 for g in got) or us.query(q)[0] < 3: continue
        got.append(q); plant(['zelkova', 'ginkgo', 'pine', 'zelkova'][r.integers(4)], q[0], q[1], zf_(q))
        for _k in range(2): w = q+r.uniform(-2.5, 2.5, 2); plant('bush', w[0], w[1], zf_(w)) if tree.query(w)[0] > WALK+1.5 and not bldg(w, 1.4) else 0
for a in np.arange(-700, 640, 26):                        # riverside park on the south bank
    y = -168+r.uniform(-6, 6); z = float(natural(np.array([a]), np.array([y]))[0])
    if tree.query((a, y))[0] > EDGE+8: plant(['zelkova', 'ginkgo', 'pine'][r.integers(3)], a+r.uniform(-8, 8), y, z)
np.array(SC, np.float32).tofile(os.path.join(OUT, 'scatter.bin'))
for o in PROTO.values(): o.data.validate()
ROOTS = []                                                 # the prototype's name goes on an unscaled parent: the loader cancels the named node's own transform, which holds the packer's quantization scale
for k, o in PROTO.items(): o.name = k+'_g'; e = bpy.data.objects.new(k, None); bpy.context.scene.collection.objects.link(e); o.parent = e; ROOTS.append(e)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in [*PROTO.values(), *ROOTS]]
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'props.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
json.dump(J, open(os.path.join(OUT, 'props.json'), 'w'), separators=(',', ':')); tot = 0
for k, o in PROTO.items(): t = sum(len(p.vertices)-2 for p in o.data.polygons); tot += t*len(J[k]); print(f'{k:12s} tris {t:5d} x {len(J[k])}')
print('instanced tris', tot, 'plants', len(SC))
