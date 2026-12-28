"""Instanced street furniture, vehicles, boats and signs: prototypes -> out/london/props.glb, placement -> props.json {kind: [[x,y,z,yaw,scale,sun],...]} (three.js axes); vegetation -> scatter.bin.
Prototypes stand on the ground at the origin and face three.js +Z (Blender -Y). All of them share the street atlas. Run after world.py."""
from kit import *
from scipy.interpolate import LinearNDInterpolator
r = np.random.default_rng(5); reset(); Z_ = np.load(os.path.join(RAW, 'terrain.npz')); surf = LinearNDInterpolator(Z_['pts'], Z_['z']); CJ = json.load(open(os.path.join(RAW, 'city.json'))); INFO, KEEPOUT, LAWNS = CJ['info'], np.array(CJ['keepout']), CJ; OCC[:] = np.load(os.path.join(RAW, 'occ.npy'))
gz = lambda x, y: float(surf(np.array([[x, y]]))[0]); STR = tmat('Street', 'street', False, .45, True); PROTO, J = {}, {}; I = near_i
class Geo:
    def __init__(s): s.V, s.F, s.U, s.S = [], [], [], []
    def poly(s, V, U_, smooth=False): k = len(s.V); s.V += [tuple(map(float, v)) for v in V]; s.U += [tuple(u) for u in U_]; s.F.append(tuple(range(k, k+len(V)))); s.S.append(smooth)
    def sw(s, V, c, smooth=False): s.poly(V, [SW[c]]*len(V), smooth)
    def box(s, c, h, col, taper=1., rot=0., faces=(0, 1, 2, 3, 4, 5)):
        ca, sa = math.cos(rot), math.sin(rot); q = [(c[0]+a*k*h[0]*ca-b*k*h[1]*sa, c[1]+a*k*h[0]*sa+b*k*h[1]*ca, c[2]+z*h[2]) for z, k in ((-1, 1), (1, taper)) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for e in faces: s.sw([q[i] for i in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))[e]], col)
    def rev(s, c, prof, col, n=8, uv=None, ax=2):
        """revolve [(r, h)] about an axis; col may be a list per segment"""
        f = lambda q, h, a: (lambda v: tuple(np.array(c)+(v if ax == 2 else v[[2, 0, 1]] if ax == 0 else v[[0, 2, 1]])))(np.array([q*math.cos(a), q*math.sin(a), h]))
        for i, ((r0, h0), (r1, h1)) in enumerate(zip(prof, prof[1:])):
            for k in range(n):
                a, b = 2*math.pi*k/n, 2*math.pi*(k+1)/n; V = [f(r0, h0, a), f(r0, h0, b), f(r1, h1, b), f(r1, h1, a)]; V = V[:3] if r1 < 1e-4 else [V[0], V[2], V[3]] if r0 < 1e-4 else V; s.sw(V, col if isinstance(col, str) else col[i], True)
    def rod(s, a, b, w, col, n=4):
        a, b = Vector(a), Vector(b); t = (b-a).normalized(); u = t.orthogonal().normalized(); v = t.cross(u); R_ = [[tuple(p+(u*math.cos(q)+v*math.sin(q))*w) for q in np.linspace(0, 2*math.pi, n+1)] for p in (a, b)]; [s.sw([R_[0][k], R_[0][k+1], R_[1][k+1], R_[1][k]], col, True) for k in range(n)]
    def panel(s, x0_, x1_, z0, z1, y, uv, back=None):
        """board facing -Y; uv in atlas units"""
        a, b, c, d = [k/16 for k in uv]; e = .0008; s.poly([(x0_, y, z0), (x1_, y, z0), (x1_, y, z1), (x0_, y, z1)], [(a+e, b+e), (c-e, b+e), (c-e, d-e), (a+e, d-e)]); back and s.sw([(x1_, y+.03, z0), (x0_, y+.03, z0), (x0_, y+.03, z1), (x1_, y+.03, z1)], back)
    def done(s, name, ao=.7):
        o = mesh_obj(name, s.V, s.F, [STR], smooth=False); me = o.data; me.polygons.foreach_set('use_smooth', s.S); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(s.U, np.float32)[li].ravel())
        a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); z = np.array(s.V)[:, 2]; c = np.ones((len(z), 4), np.float32); c[:, 1] = ao+(1-ao)*np.clip(z/.8, 0, 1); a.data.foreach_set('color', c.ravel()); me.color_attributes.active_color_index = 0
        if any(s.S): bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if all(f.smooth for f in v.link_faces)], dist=1e-4); bm.to_mesh(me); bm.free()
        PROTO[name] = o; J[name] = []
U4 = lambda x, y, w, h: [(x/16+.001, y/16+.001), ((x+w)/16-.001, y/16+.001), ((x+w)/16-.001, (y+h)/16-.001), (x/16+.001, (y+h)/16-.001)]
# ---- red double-decker, front towards -Y
G = Geo(); L, W_, z0, z1, c = 5.4, 1.27, .32, 4.38, .22
for sg in (1, -1):
    X = sg*W_; q = [(X, L, z0), (X, -L, z0), (X, -L, z1-c), (X, L, z1-c)]; G.poly(q, U4(0, 2.5, 8, 2.85)); G.sw([(X, L, z1-c), (X, -L, z1-c), (X-sg*c, -L, z1), (X-sg*c, L, z1)], 'red')
    for y in (-3.45, 3.3): G.rev((sg*1.02, y, .5), [(.0, sg*.27), (.30, sg*.27), (.5, sg*.25), (.5, -sg*.1)], ['lead', 'rubber', 'rubber'], 10, ax=0)
G.sw([(-W_+c, -L, z1), (W_-c, -L, z1), (W_-c, L, z1), (-W_+c, L, z1)], 'white')
for y, x_, sg in ((-L, 8, 1), (L, 10, -1)): G.poly([(-sg*W_, y, z0), (sg*W_, y, z0), (sg*W_, y, z1-c), (sg*(W_-c), y, z1), (-sg*(W_-c), y, z1), (-sg*W_, y, z1-c)], [((x_+a*2)/16, (2.5+b*3)/16) for a, b in ((.01, .01), (.99, .01), (.99, .94), (.92, .99), (.08, .99), (.01, .94))])
G.box((0, 0, .3), (1.1, 5.2, .06), 'rubber'); [G.rod((s_*1.25, -5.3, 3.0), (s_*1.5, -5.55, 2.5), .03, 'iron') for s_ in (-1, 1)]; [G.box((s_*1.52, -5.58, 2.35), (.1, .05, .22), 'iron') for s_ in (-1, 1)]; G.done('bus', .5)
# ---- black cab
G = Geo(); prof = [(2.3, .28), (2.3, .95), (1.9, 1.12), (1.25, 1.76), (-.75, 1.82), (-1.3, 1.16), (-2.22, .98), (-2.3, .55), (-2.3, .28)]
for sg in (1, -1):
    w = lambda z: .92 if z < 1.2 else .74; G.poly([(sg*w(z), y, z) for y, z in prof], [((4+(2.3-y)/4.6*4)/16, (5.5+min(.99, z/1.9)*1.5)/16) for y, z in prof]); [G.rev((sg*.72, y, .33), [(0, sg*.22), (.2, sg*.22), (.33, sg*.2), (.33, -sg*.05)], ['lead', 'rubber', 'rubber'], 10, ax=0) for y in (-1.32, 1.32)]
wd = lambda z: .92 if z < 1.2 else .74
for (ya, za), (yb, zb) in zip(prof, prof[1:]):
    if abs(ya) == 2.3 and abs(yb) == 2.3 and zb < 1 and za < 1 and ya != yb: continue
    q = [(-wd(za), ya, za), (-wd(zb), yb, zb), (wd(zb), yb, zb), (wd(za), ya, za)]
    if (ya, za) == (2.3, .28): G.poly([(.92, 2.3, .28), (-.92, 2.3, .28), (-.92, 2.3, .95), (.92, 2.3, .95)], U4(5.75, 7.05, 1.75, .75))
    elif ya == -2.3: G.poly([(-.92, -2.3, .28), (.92, -2.3, .28), (.92, -2.25, .98), (-.92, -2.25, .98)], U4(4, 7.05, 1.75, .75))
    else: G.sw(q[::-1], 'glass' if (za-1.14)*(zb-1.14) < 0 else 'iron')
G.box((0, -.55, 1.90), (.28, .10, .08), 'yellow'); G.box((0, 0, .25), (.85, 2.1, .05), 'rubber'); G.done('cab', .5)
# ---- phone box, pillar box
G = Geo(); w = .45
for a in range(4): ca, sa = [(1, 0), (0, 1), (-1, 0), (0, -1)][a]; f = lambda x, y, z: (x*ca-y*sa, x*sa+y*ca, z); G.poly([f(-w, -w, .06), f(w, -w, .06), f(w, -w, 2.42), f(-w, -w, 2.42)], U4(12, 2.5, 1.2, 3)); G.sw([f(-w*.9, -w-.02, 2.42), f(w*.9, -w-.02, 2.42), f(0, -w-.02, 2.66)], 'red')
G.box((0, 0, .03), (.5, .5, .05), 'iron'); G.box((0, 0, 2.44), (.49, .49, .04), 'red'); G.box((0, 0, 2.60), (.44, .44, .12), 'red', .55); G.done('phonebox')
G = Geo(); G.rev((0, 0, 0), [(.27, 0), (.27, .22), (.23, .24), (.23, 1.32), (.29, 1.36), (.29, 1.42), (.2, 1.52), (0, 1.58)], ['iron', 'iron', 'red', 'red', 'red', 'red', 'red'], 12); G.poly([(-.17, -.235, .3), (.17, -.235, .3), (.17, -.235, 1.3), (-.17, -.235, 1.3)], U4(13.4, 2.85, .7, 1.9)); G.done('pillarbox')
# ---- lamps: embankment standard with a globe, triple bridge lamp, street lantern
globe = lambda G, c, q, n=8: G.rev(c, [(q*.35, -q), (q*.86, -q*.5), (q, 0), (q*.86, q*.5), (q*.3, q*.95), (0, q*1.25)], ['globe']*4+['iron'], n)
G = Geo(); G.rev((0, 0, 0), [(.42, 0), (.42, .25), (.30, .3), (.34, .55), (.22, .85), (.13, 1.0), (.10, 1.5), (.075, 3.2), (.15, 3.3), (.08, 3.4), (.2, 3.52)], 'iron', 8); globe(G, (0, 0, 3.82), .30); [G.rev((.2*s_, 0, .62), [(.0, -.2), (.13, -.1), (.13, .1), (.05, .35)], 'iron', 5) for s_ in (-1, 1)]; G.done('lampglobe')
G = Geo(); G.rev((0, 0, 0), [(.3, 0), (.3, .5), (.16, .6), (.12, 1.1), (.09, 3.3), (.16, 3.4), (.07, 3.5), (.07, 4.2)], 'green', 8); globe(G, (0, 0, 4.5), .3); [(G.rod((0, 0, 3.0), (s_*.6, 0, 3.25), .04, 'green'), G.rod((s_*.6, 0, 3.2), (s_*.6, 0, 3.5), .05, 'green'), globe(G, (s_*.6, 0, 3.78), .26, 7)) for s_ in (-1, 1)]; G.done('lamptriple')
G = Geo(); G.rev((0, 0, -.1), [(.2, 0), (.2, .8), (.12, .9), (.08, 1.2), (.06, 5.0), (.12, 5.1), (.05, 5.2)], 'iron', 7); G.rod((-.4, 0, 4.7), (.4, 0, 4.7), .025, 'iron'); G.box((0, 0, 5.45), (.14, .14, .30), 'globe', 1.6); G.box((0, 0, 5.86), (.27, .27, .10), 'iron', .35); G.box((0, 0, 6.02), (.05, .05, .10), 'iron'); G.done('lantern')
# ---- crossing beacon, bollard, bench, station sign and front, stripes of a side-street crossing
G = Geo(); n = 6
for k in range(n): a, b = [2*math.pi*(k+q)/n for q in (0, 1)]; G.poly([(.06*math.cos(a), .06*math.sin(a), 0), (.06*math.cos(b), .06*math.sin(b), 0), (.06*math.cos(b), .06*math.sin(b), 2.4), (.06*math.cos(a), .06*math.sin(a), 2.4)], U4(14.42, 2.5, .46, 3), True)
G.rev((0, 0, 2.62), [(.08, -.22), (.17, -.1), (.17, .1), (.0, .2)], 'yellow', 8); G.done('beacon')
G = Geo(); G.rev((0, 0, 0), [(.13, 0), (.10, .15), (.09, .75), (.13, .8), (.12, .92), (0, 1.0)], 'iron', 6); G.done('bollard')
G = Geo(); [G.box((x, 0, .22), (.04, .25, .22), 'iron') for x in (-.8, .8)]; [G.box((0, y, .46), (.9, .05, .02), 'wood') for y in (-.18, -.06, .06, .18)]; [G.box((0, .26, z), (.9, .02, .05), 'wood') for z in (.62, .78, .92)]; G.done('bench')
G = Geo(); G.rod((0, 0, 0), (0, 0, 3.0), .06, 'iron', 6); G.panel(-1.1, 1.1, 2.6, 4.8, -.07, (8, 5.5, 10.5, 8)); G.sw([(1.1, .07, 2.6), (-1.1, .07, 2.6), (-1.1, .07, 4.8), (1.1, .07, 4.8)], 'white'); G.box((0, 0, 3.7), (1.12, .068, 1.12), 'white', faces=(0, 1, 3, 5)); G.done('stationsign')
G = Geo(); G.box((0, 1.6, 2.2), (6, 1.6, 2.2), 'red', faces=(1, 2, 3, 5)); G.panel(-5.6, 5.6, 3.15, 4.25, -.05, (10.5, 5.5, 16, 6.6)); G.box((0, 0, 4.45), (6.15, .25, .10), 'stone'); [G.box((x, -.06, 1.5), (.25, .10, 1.5), 'stone') for x in (-5.6, -1.9, 1.9, 5.6)]; [G.sw([(a, -.04, .1), (b, -.04, .1), (b, -.04, 2.9), (a, -.04, 2.9)], 'glass') for a, b in ((-5.35, -2.15), (-1.65, 1.65), (2.15, 5.35))]; [G.sw([(a, -.08, 2.2), (b, -.08, 2.2), (b, -.08, 2.32), (a, -.08, 2.32)], 'globe') for a, b in ((-5.35, -2.15), (-1.65, 1.65), (2.15, 5.35))]; G.done('station')
G = Geo(); [G.sw([(-1.6, k*1.0-3.75, .03), (1.6, k*1.0-3.75, .03), (1.6, k*1.0-3.25, .03), (-1.6, k*1.0-3.25, .03)], 'white') for k in range(8)]; G.done('zebra', 1.)
# ---- race signs
for nm, x_ in (('chevron_l', 11.2), ('chevron_r', 12.4)): G = Geo(); G.panel(-.6, .6, .9, 2.7, -.02, (x_, 7.6, x_+1.15, 9.32), 'iron'); [G.rod((s_*.4, .06, 0), (s_*.4, .06, 2.6), .035, 'lead', 5) for s_ in (-1, 1)]; G.done(nm)
for nm, x_ in (('board100', 13.7), ('board50', 14.85)): G = Geo(); G.panel(-.6, .6, 1.5, 2.7, -.02, (x_, 7.6, x_+1.1, 8.7), 'iron'); G.rod((0, .06, 0), (0, .06, 2.6), .045, 'lead', 5); G.done(nm)
for k in range(4): G = Geo(); u = ((k % 2)*8, 9.5+(k//2)*2); G.panel(-3.6, 3.6, .35, 2.15, -.02, (*u, u[0]+8, u[1]+2), 'iron'); [G.box((x, .25, .9), (.04, .24, .9), 'lead', .4) for x in (-3, 0, 3)]; G.done(f'banner{k}')
G = Geo(); X = 14.6
for sg in (1, -1):
    [G.rod((sg*X+a, b, 0), (sg*X+a, b, 8.8), .07, 'iron', 5) for a in (-.4, .4) for b in (-.4, .4)]; G.box((sg*X, 0, .3), (.8, .8, .4), 'granite')
    for k in range(7): z = .5+k*1.18; s_ = 1 if k % 2 else -1; [G.rod(a, b, .035, 'iron', 3) for a, b in (((sg*X-.4*s_, -.4, z), (sg*X+.4*s_, -.4, z+1.18)), ((sg*X-.4*s_, .4, z), (sg*X+.4*s_, .4, z+1.18)), ((sg*X-.4, -.4*s_, z), (sg*X-.4, .4*s_, z+1.18)), ((sg*X+.4, -.4*s_, z), (sg*X+.4, .4*s_, z+1.18)))]
[G.rod((-X-.4, y, z), (X+.4, y, z), .07, 'iron', 5) for y in (-.4, .4) for z in (6.5, 8.8)]; [G.rod((-X+k*1.46, .4, 6.5 if k % 2 else 8.8), (-X+(k+1)*1.46, .4, 8.8 if k % 2 else 6.5), .035, 'iron', 3) for k in range(20)]
G.panel(-13, 13, 6.45, 9.0, -.5, (0, 13.5, 16, 16), 'iron'); G.poly([(13, .5, 6.45), (-13, .5, 6.45), (-13, .5, 9.0), (13, .5, 9.0)], U4(0, 13.5, 16, 2.5))
for k in range(5): x = (k-2)*1.1; G.box((x, -.65, 5.95), (.40, .10, .44), 'iron'); [G.rev((x, -.76, z), [(0, 0), (.16, 0), (.18, -.0)], ['red', 'iron'], 8, ax=1) for z in (5.75, 6.15)]
G.done('gantry', 1.)
G = Geo(); G.rod((0, 0, 0), (0, 0, 7.4), .045, 'white', 6); G.rev((0, 0, 7.4), [(.09, 0), (.09, .1), (0, .18)], 'gold', 5); n = 6; f = lambda i, z: (.05+2.5*i/n, .16*math.sin(i*1.2)*i/n*1.4, 7.2-1.25*z-.10*(i/n)**2)
for i in range(n): G.poly([f(i, 1), f(i+1, 1), f(i+1, 0), f(i, 0)], [((8+3*(i+a)/n)/16, (8.02+1.46*b)/16) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], True)
G.done('flag', 1.)
# ---- spectators: a 4.4 m row
cl = ['iron', 'red', 'blue', 'white', 'teal', 'green', 'lead', 'wood', 'sky']
for v in range(2):
    G = Geo()
    for i in range(8):
        x = (i-3.5)*.56+r.normal(0, .05); y = r.normal(0, .07); h = r.uniform(.9, 1.06); sk = 'stone' if r.random() < .7 else 'wood'; to = cl[r.integers(9)]; G.box((x, y, .45*h), (.14, .09, .45*h), cl[r.choice([0, 0, 2, 6])], .95, faces=(2, 3, 4, 5)); G.box((x, y, 1.17*h), (.17, .11, .28*h), to, 1.2, faces=(1, 2, 3, 4, 5)); G.box((x, y, 1.60*h), (.08, .09, .12), sk, .85, faces=(1, 2, 3, 5)); G.box((x, y+.02, 1.69*h), (.09, .10, .06), ['iron', 'wood', 'yellow', 'red'][r.integers(4)], .8, faces=(1, 2, 3, 4, 5)); up = r.random() < .3
        for q in (-1, 1): G.rod((x+q*.22, y, 1.40*h), (x+q*.24, y-.18, (1.85 if up else 1.02)*h), .045, to, 3)
    G.done(f'crowd{v}')
# ---- river boats, bow towards -Y, waterline at z = 0
def hull(G, L, B_, D, col, deck, sq=.55):
    st = 8; R_ = []
    for i in range(st+1): t = i/st; y = L*(.5-t); b = B_/2*(1-max(0, (t-sq)/(1-sq))**2.2); R_.append([(-b, y, D*(1+.25*t*t)), (-b*.85, y, -.6), (b*.85, y, -.6), (b, y, D*(1+.25*t*t))])
    for a, b in zip(R_, R_[1:]): G.sw([a[0], b[0], b[1], a[1]], col); G.sw([a[2], b[2], b[3], a[3]], col); G.sw([a[3], b[3], b[0], a[0]], deck)
    G.sw(R_[0], col)
G = Geo(); hull(G, 27, 5.6, 1.1, 'white', 'lead'); G.box((0, 1.5, 1.35), (2.45, 9.6, .3), 'blue'); G.box((0, 1.5, 2.25), (2.35, 9.4, .65), 'glass', .97); G.box((0, 1.5, 2.98), (2.55, 9.9, .09), 'white'); [G.box((0, y, 2.25), (2.38, .07, .65), 'white') for y in np.linspace(-7.6, 10.6, 9)]; G.box((0, -4.6, 3.8), (1.4, 1.2, .75), 'white', .85); G.box((0, -5.0, 3.95), (1.35, 1.0, .35), 'glass', .9); [G.box((0, y, 3.35), (1.9, .18, .06), 'red') for y in np.linspace(-1.5, 9.5, 9)]; G.rod((0, -4.4, 4.5), (0, -4.4, 7), .05, 'white'); G.done('cruiser', 1.)
G = Geo(); hull(G, 34, 6.6, 1.3, 'iron', 'wood', .8); G.box((0, 0, 1.5), (2.7, 11, .35), 'teal'); [G.box((0, y, 2.0), (2.5, 1.7, .5), c) for y, c in ((-7.5, 'red'), (-3.6, 'yellow'), (.3, 'blue'), (4.2, 'red'))]; G.box((0, 13.4, 2.7), (1.9, 1.8, 1.4), 'white', .9); G.box((0, 13.1, 3.5), (1.85, 1.7, .4), 'glass', .92); G.done('barge', 1.)
print('prototypes', {k: sum(len(p.vertices)-2 for p in o.data.polygons) for k, o in PROTO.items()}, flush=True)
# ================================================================== placement
def put(k, x, y, z, yaw, sc=1., sun=None): J[k].append([round(float(x), 2), round(float(z), 2), round(float(-y), 2), round(float(yaw), 3), round(float(sc), 3), round(float(sunvis(x, y, z+1.5)[0]) if sun is None else sun, 2)])
face = lambda f: math.atan2(f[0], -f[1])                    # yaw that turns the front towards f
free = ~(TUN | CUT | BRI | BRI2)
def side(k, i, l, f, dz=0., sc=1., z=None, chk=0.):
    """prop at sample i, lateral l, facing direction f = 'in' | 'out' | 'on' (with traffic) | 'back' (towards the driver)"""
    i = int(i) % N; p = P[i]+LN[i]*l; s = np.sign(l)
    if k not in ('station', 'zebra') and osmp([p[0]], [p[1]])[0] > -40 or z is None and float(wet(p[0], p[1])) > -.3: return
    put(k, p[0], p[1], (gz(*p[:2]) if z is None else z)+dz, face({'in': -LN[i]*s, 'out': LN[i]*s, 'on': T[i], 'back': -T[i]}[f] if isinstance(f, str) else f), sc)
rng_ = lambda a, b, st: range(I(*a), I(*b)+(N if I(*b) < I(*a) else 0), st); put('gantry', *P[2], face(-T[2]))
for i in rng_((-385, 116), (312, 120), 13): j = i % N; q = at(j, -12.88, 1.10); put('lampglobe', *q, face(LN[j]))                 # globes on the river parapet
for i in rng_((652, 98), (652, -98), 14):
    if abs(P[i, 1]) > 52 or abs(P[i, 1]) < 26: [put('lamptriple', *at(i, s*13.4, -.1), face(T[i])) for s in (1, -1)]
for i in rng_((-640, -96), (-640, 98), 15): [put('lamptriple', *at(i, s*13.4, -.1), face(T[i])) for s in (1, -1)]
for i in range(0, N, 16):
    if not free[i]: continue
    for s in (1, -1):
        if s < 0 and (i >= I(-398, 118) or i <= I(316, 121)): continue
        if free[(i+(8 if s < 0 else 0)) % N]: side('lantern', i+(8 if s < 0 else 0), s*14.1, 'in')
def fleet(a, b, l, st, seq, f='on', jit=.4):
    for n, i in enumerate(rng_(a, b, st)): side(seq[n % len(seq)], i, l+r.normal(0, .06), f, chk=1)
fleet((-160, 104), (300, 119), 15.9, 9, ['cab', 'bus', 'cab', 'cab', 'phonebox', 'cab', 'bus'], 'on'); fleet((350, 145), (470, 240), 16., 9, ['cab', 'bus', 'cab']); fleet((500, 262), (600, 267), 16., 9, ['bus', 'cab', 'cab']); fleet((-660, 236), (-835, 390), -16., 10, ['bus', 'cab', 'cab', 'bus', 'cab'], 'back'); fleet((-840, 530), (-700, 622), 16., 9, ['cab', 'cab', 'bus']); fleet((-690, 623), (-545, 626), 16., 9, ['bus', 'cab', 'cab', 'cab'])
fleet((-690, 623), (-545, 626), -15.6, 10, ['cab', 'cab', 'bus', 'cab'], 'back'); fleet((520, -238), (330, -180), 16., 10, ['cab', 'bus', 'cab']); fleet((60, -164), (-540, -183), 17., 11, ['bus', 'cab', 'cab', 'cab', 'bus', 'cab', 'cab']); fleet((-470, 268), (-470, 205), 15.8, 9, ['cab', 'cab', 'bus'])
for a, l in (((-60, 101), 15.2), ((140, 109), 19.5), ((-820, 560), 18.2), ((-640, 624), -17.4), ((-700, 285), -19), ((430, -227), 19), ((-90, -174), 19), ((-470, 230), 18.6), ((620, 262), 20), ((-560, 626), 18.2)): i = I(*a); [side('phonebox', i+k*1, l+(k*0), 'in') for k in range(0, 3 if abs(l) > 18 else 1)]; side('pillarbox', i+5, l, 'in')
for a, l in (((-20, 101), 20.6), ((-250, -178), 21.5), ((-742, 612), 19)): i = I(*a); side('stationsign', i-6, l-3.6*np.sign(l), 'back')
side('station', I(100, 106), 21.2, 'in'); side('station', I(-160, -176), 23.0, 'in')
for a, s in (((-64, 101), 1), ((152, 109), 1), ((330, 128), 1), ((-770, 330), -1), ((-545, 625), 1), ((-320, -181), 1), ((300, -163), -1), ((-470, 195), -1)):      # side-street crossings with beacons
    i = I(*a); side('zebra', i, s*17.6, 'in', .02); [side('beacon', i+q, s*14.6, 'in') for q in (-2, 2)]
for i in rng_((-20, 101), (290, 118), 21): side('bench', i, 19.4, 'in')
for i in rng_((230, -153), (-560, -183), 19): side('bench', i, -17.8, 'out')
for i in rng_((-668, 252), (-852, 425), 17): side('bench', i+4, 16.6, 'in')
for a, b, l in (((-840, 540), (-560, 626), 14.6), ((-730, 621), (-560, 626), -14.6)): [side('bollard', i, l, 'in') for i in rng_(a, b, 2)]
for sg in (1, -1):                                          # chevrons on the outside of the corners
    for a, b in runs((sg*K > 1/190) & free): R_ = 1/np.abs(K[a:b]).max(); [side('chevron_l' if sg > 0 else 'chevron_r', i, -sg*13.35, -T[i]*.8+LN[i]*sg*.42) for i in range(a, b, 5 if R_ < 120 else 9) if sg < 0 or I(316, 121)+1 < i < I(-398, 118)-15]
for (a, k0) in (((634, 245), 0), ((-622, -163), 0), ((-489, 607), 0), ((616, -206), 0)):
    i0 = I(*a); c = [q for q in runs(np.abs(K) > 1/190) if q[0]-5 <= i0 <= q[1]+5][0][0]
    for k, m in (('board100', 50), ('board50', 25)): [side(k, c-m, s*13.75, 'back') if free[c-m] else put(k, *at(c-m, s*13.75, 0), face(-T[c-m])) for s in (1, -1)]
def fence(a, b, l, st, k0=0, m=4): [side(f'banner{(n+k0) % m}', i, l, 'in') for n, i in enumerate(rng_(a, b, st))]
fence((-345, 112), (-215, 106), 13.75, 4); fence((-840, 540), (-790, 605), 13.75, 4, 1); fence((560, -232), (480, -232), 13.75, 5, 2); fence((-600, -181), (-642, -140), 13.75, 4, 1); fence((640, 250), (652, 205), 13.75, 4)
for i in rng_((-330, 112), (-230, 106), 6): side('flag', i, 15.3, 'back')
for i in rng_((-840, 520), (-545, 626), 15): side('flag', i, 15., 'back')
for a, b, l in (((-335, 112), (-230, 106), 15.7), ((-845, 500), (-770, 612), 15.4), ((-660, 624), (-560, 626), 15.4), ((-600, -181), (-641, -140), 15.6), ((628, 255), (651, 215), 15.6), ((-690, 270), (-740, 320), -15.0)): [side(f'crowd{r.integers(2)}', i, l+r.uniform(0, .8), 'in') for i in rng_(a, b, 3) if r.random() < .75]
for x, y, yaw, k in ((-420, 30, 1.57, 'cruiser'), (-210, -30, -1.57, 'cruiser'), (60, 45, 1.62, 'barge'), (190, -40, 1.5, 'cruiser'), (380, 30, -1.5, 'barge'), (470, -60, 1.57, 'cruiser'), (900, 10, 1.6, 'cruiser'), (-880, -20, 1.5, 'cruiser'), (-1050, 40, 1.4, 'barge'), (330, 78, 1.57, 'cruiser'), (-30, -78, 1.57, 'cruiser'), (120, 15, -1.5, 'cruiser'), (-560, -55, 1.6, 'barge')): put(k, x, y, 0, yaw, 1., 1.)
# ---- vegetation
KIND = json.load(open(os.path.join(ASSETS, 'track.json')))['kinds']; SC = []; LAWN = {k: np.array(v) for k, v in LAWNS.items() if k not in ('info', 'keepout')}
def inpoly(x, y, q):
    c = False
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)): c ^= ((ay > y) != (by > y)) and (x < (bx-ax)*(y-ay)/(by-ay+1e-12)+ax)
    return c
def plant(k, x, y, s0=.35, s1=.8, lat=0.):
    if tree.query([x, y])[0] < max(lat, 14.5) or float(wet(x, y)) > -2 or osmp([x], [y])[0] > -40 or (np.hypot(KEEPOUT[:, 0]-x, KEEPOUT[:, 1]-y) < KEEPOUT[:, 2]).any(): return
    z = gz(x, y); SC.append((KIND.index(k), x, z, -y, r.uniform(s0, s1), r.random(), float(sunvis(x, y, z+7)[0])*.72 if k != 'shrub' else float(sunvis(x, y, z+1)[0])))
def avenue(k, a, b, l, st, s0=.35, s1=.75, jit=.5):
    for i in rng_(a, b, st):
        i %= N
        if free[i]: p = P[i]+LN[i]*(l+r.normal(0, jit*.4)); plant(k, p[0], p[1], s0, s1)
[plant('lime', *(P[i]+LN[i]*-25)[:2], .3, .8) for i in range(1694, 1800, 6)]; avenue('plane', (-385, 116), (300, 119), 19.2, 8, .15, .5); avenue('plane', (290, -157), (-560, -183), -20, 9, .15, .5); avenue('plane', (290, -157), (-560, -183), -33, 11, .2, .6); avenue('lime', (-560, 300), (-560, 300), 20, 9); avenue('plane', (-668, 252), (-850, 420), 21.5, 7, .3, .7); avenue('plane', (350, 145), (600, 266), -19.8, 9, .0, .35); avenue('lime', (630, -170), (470, -232), -19.8, 7); avenue('lime', (230, -154), (90, -164), 20, 6); avenue('lime', (350, 145), (600, 267), 18.8, 9, .1, .5); avenue('lime', (540, -238), (320, -175), 18.6, 9, .0, .4); avenue('lime', (50, -165), (-550, -183), 20.5, 8, .1, .5)
for k, q in LAWN.items():
    a, b = q.min(0), q.max(0); n = dict(park=70, gardens=16, potters=16, yard=8, bank=12, quay=14, bend=9, corner=6, yard1=2, yard2=2).get(k, 0); m = 0
    for _ in range(n*12):
        x, y = r.uniform(a, b)
        if m < n and inpoly(x, y, q) and all(math.hypot(x-s_[1], -y-s_[3]) > 8 for s_ in SC[-60:]) and (k != 'gardens' or r.random() < .5): l0 = len(SC); plant('plane' if r.random() < .7 else 'lime', x, y, .2, .95); m += len(SC)-l0
    for p, w in zip(q, np.roll(q, -1, 0)):                 # clipped shrubs along the railings
        if k in ('park', 'gardens', 'potters', 'bank', 'yard', 'circus', 'quay', 'corner', 'bend'): [plant('shrub', *(p+(w-p)*t+r.normal(0, .3, 2)+(q.mean(0)-p)/np.linalg.norm(q.mean(0)-p)*2.2), .1, .6) for t in np.arange(0, 1, 2.4/max(1., math.dist(p, w))) if r.random() < .55 and tree.query(p+(w-p)*t)[0] < 60]
sq = INFO['square']; [plant('lime', sq[0]+a, sq[1]+b, .4, .8) for a, b in ((-60, 40), (-60, -40), (62, -60), (20, -64), (-20, -66), (40, 62))]
SC = np.array(SC, np.float32); SC.tofile(os.path.join(ASSETS, 'scatter.bin')); print('scatter', {k: int((SC[:, 0] == i).sum()) for i, k in enumerate(KIND)})
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in PROTO.values()]; bpy.data.images['street_c.png'].file_format = 'WEBP'
bpy.ops.export_scene.gltf(filepath=os.path.join(RAW, 'props.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=84); J = {k: v for k, v in J.items() if v}
json.dump(J, open(os.path.join(ASSETS, 'props.json'), 'w'), separators=(',', ':')); T_ = {k: sum(len(p.vertices)-2 for p in PROTO[k].data.polygons) for k in J}; print({k: (T_[k], len(v)) for k, v in J.items()}); print('instanced tris', sum(T_[k]*len(v) for k, v in J.items()), 'bytes', os.path.getsize(os.path.join(RAW, 'props.glb')))
