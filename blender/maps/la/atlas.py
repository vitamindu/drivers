"""Building / sign / ground textures for Los Angeles: modelled in 3D and rendered straight down with Cycles under a uniform white sky (albedo x AO),
with normal, roughness/metal and emission passes. Writes blender/out/la/tex/*.png (embedded as webp in world.glb / props.glb). ONLY=la,tower,sand,star,signs"""
from common import *
from cells import *
from PIL import Image
TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True); ONLY = os.environ.get('ONLY', 'la,tower,sand,star,signs').split(','); SPP = int(os.environ.get('SPP', 48)); HALFRES = float(os.environ.get('K', 1))
P_ = {}; PAL = {}
def setup():
    reset(); P_.clear(); PAL.clear(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.max_bounces = 3; s.cycles.use_denoising = False; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); return s
def rend(s, name, x0, y0, w, h, px, spp=48, strength=1.12, raw=False):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; c.type = 'ORTHO'; c.ortho_scale = max(w, h); o.location = (x0+w/2, y0+h/2, 30); s.render.resolution_x = px; s.render.resolution_y = round(px*h/w); s.cycles.samples = spp; s.view_settings.view_transform = 'Raw' if raw else 'Standard'
    s.world.node_tree.nodes['Background'].inputs[1].default_value = strength; s.render.filepath = f'{TEX}/{name}.png'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); print(name, 'ok', flush=True)
def M(name, a, b=None, rough=.85, metal=0., emit=None, scale=2., detail=8, dist=.0, stops=(.35, .65), bump=0., stretch=(1, 1, 1)):
    """albedo (noise between a and b), with roughness / metal / emission kept for the data passes"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, a, rough=1.); P_[name] = (rough, metal, emit); nt = m.node_tree; L = nt.links.new; p = nt.nodes['Principled BSDF']; p.inputs['Specular IOR Level'].default_value = 0
    if b is not None:
        g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L(g.outputs['Position'], mp.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = dist; L(mp.outputs[0], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = stops; r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color'])
        if bump: bp = nt.nodes.new('ShaderNodeBump'); bp.name = 'BUMP'; bp.inputs['Distance'].default_value = bump; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    return m
def data_pass(kind):
    """rewire all materials: 'e' emission, 'n' normal * .5 + .5, 'mr' (1, rough, metal)"""
    for m in bpy.data.materials:
        if not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes: continue
        nt = m.node_tree; p = nt.nodes['Principled BSDF']; r, me, em = P_.get(m.name, (.8, 0, None)); q = nt.nodes.get('EMI') or nt.nodes.new('ShaderNodeEmission'); q.name = 'EMI'; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        for l in list(q.inputs[0].links): nt.links.remove(l)
        if kind == 'n':
            b = nt.nodes.get('BUMP'); g = nt.nodes.new('ShaderNodeNewGeometry'); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = v.inputs[2].default_value = (.5,)*3; nt.links.new(b.outputs[0] if b else g.outputs['Normal'], v.inputs[0]); nt.links.new(v.outputs[0], q.inputs[0])
        else: q.inputs[0].default_value = (*((em or (0, 0, 0)) if kind == 'e' else (1, r, me)), 1)
        nt.links.new(q.outputs[0], out.inputs[0])
def passes(s, name, x0, y0, w, h, px, spp=SPP, emis=True):
    k = HALFRES; rend(s, name, x0, y0, w, h, int(px*k), spp); data_pass('n'); rend(s, name+'_n', x0, y0, w, h, int(px*k), 8, 0, True); data_pass('mr'); rend(s, name+'_mr', x0, y0, w, h, int(px*k)//2, 4, 0, True)
    if emis: data_pass('e'); rend(s, name+'_e', x0, y0, w, h, int(px*k)//2, 24, 0)
def box(x, y, w, h, z0, z1, m, rot=0, bev=.0):
    V = [(sx*w/2, sy*h/2, z) for z in (z0, z1) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]; c, s_ = math.cos(rot), math.sin(rot); V = [(x+a*c-b*s_, y+a*s_+b*c, z) for a, b, z in V]
    o = mesh_obj('b', V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], [m], smooth=False)
    if bev: d = o.modifiers.new('b', 'BEVEL'); d.width = bev; d.segments = 2
    return o
def R(x0, y0, x1, y1, z0, z1, m, bev=0.): return box((x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0, z0, z1, m, 0, bev)
def poly(pts, z0, z1, m): return prism('p', pts, 'z', z0, z1, m)
def cyl(x, y, r, z0, z1, m, n=28): return poly([(x+r*math.cos(a), y+r*math.sin(a)) for a in np.linspace(0, 2*math.pi, n, endpoint=False)], z0, z1, m)
def arch(x, y, w, h, n=18): r = w/2; return [(x-r, y), (x+r, y)]+[(x+r*math.cos(a), y+h-r+r*math.sin(a)) for a in np.linspace(0, math.pi, n)]
FONTS = {}
def txt(t, x, y, size, m, z=.02, bold=.0, sx=1., shear=0., ext=0., rot=0., align='CENTER'):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.offset = bold; c.shear = shear; c.extrude = ext; c.materials.append(m); o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (sx, 1, 1); o.rotation_euler = (0, 0, rot); return o
def fit(t, x, y, w, size, m, **k):                          # text squeezed to a maximum width
    o = txt(t, x, y, size, m, **k); bpy.context.view_layer.update(); q = o.dimensions.x
    if q > w: o.scale[0] *= w/q
    return o
def neon(pts, m, r=.035, z=.16, closed=False): return tube('n', [(a, b, z) for a, b in pts], r, m, 5, closed)

if 'la' in ONLY:
    s = setup(); r = np.random.default_rng(8)
    glass = M('glass', (.035, .042, .05), rough=.05, metal=.2); frame = M('frame', (.10, .10, .10), rough=.4, metal=.5); alu = M('alu', (.42, .42, .42), rough=.35, metal=.8); dark = M('dark', (.015, .015, .017), rough=.7); gold = M('gold', (.50, .30, .07), (.60, .38, .12), .35, .8, scale=9); wood = M('wood', (.11, .055, .025), (.20, .11, .05), .6, scale=6, detail=5, dist=.3, stretch=(4, .4, 1)); inside = M('inside', (.05, .036, .024), (.17, .11, .06), .08, .1, emit=(.34, .185, .07), scale=1.1); inside2 = M('inside2', (.045, .055, .06), (.13, .15, .16), .08, .1, emit=(.13, .16, .17), scale=1.3); gin = M('gin', (.05, .045, .04), (.10, .08, .06), .12, .2, emit=(.05, .03, .015), scale=.8)
    NE = {k: M(k, SW[k][0], emit=SW[k][3], rough=.4) for k in ('neonp', 'neonr', 'neony', 'neong', 'neonb', 'warm', 'bulb')}; goods = [M(f'g{i}', c, emit=tuple(.5*v for v in c), rough=.4) for i, c in enumerate([(.45, .06, .04), (.05, .20, .34), (.55, .36, .07), (.50, .46, .40), (.08, .25, .14), (.40, .10, .25), (.05, .05, .06), (.55, .22, .06)])]
    def stucco(n, c, d=.82, sc=1.1): return M('st_'+n, tuple(np.array(c)*d), c, .9, scale=sc, detail=10, dist=.4, stops=(.33, .6), bump=.012)
    def shop(x0, x1, y0, y1, n=3, cool=False, fr=None, trans=None, kind=None, z=-.35):
        """recessed shop window with a lit interior, goods and mullions"""
        fr = fr or alu; R(x0, y0, x1, y1, z-.02, z, inside2 if cool else inside); w = x1-x0; h = y1-y0; R(x0, y0+h*.82, x1, y0+h*.86, z, z+.03, NE['warm'])
        kind = r.integers(4) if kind is None else kind
        for i in range(int(w*(2.6 if kind != 1 else 5))):
            x = r.uniform(x0+.12, x1-.12); g = goods[r.integers(8)]
            if kind == 0: hh = r.uniform(.35, .7)*h; box(x, y0+hh/2, .16, hh, z, z+.05, g); cyl(x, y0+hh+.09, .10, z, z+.05, g, 10)                     # mannequins
            elif kind == 1: hh = r.choice([.18, .45, .70])*h; box(x, y0+hh+.12, .15, r.uniform(.15, .28), z, z+.04, g); box((x0+x1)/2, y0+hh-.03, w, .035, z, z+.03, frame)    # shelves
            elif kind == 2: box(x, y0+r.uniform(.25, .75)*h, r.uniform(.25, .5), r.uniform(.3, .6), z, z+.03, g, r.uniform(-.1, .1))                    # posters
            else: hh = .3*h; box(x, y0+hh/2, .36, hh, z, z+.05, g); cyl(x, y0+h*.72, .12, z, z+.05, NE['warm'], 12)                                     # tables under lamps
        for i in range(n+1): R(x0+w*i/n-.035, y0, x0+w*i/n+.035, y1, z, -.02, fr)
        for y in (y0, y1)+((trans,) if trans else ()): R(x0, y-.04, x1, y+.04, z, -.01, fr)
    def door(x, y0, h=2.25, w=1.0, m=None, z=-.55, dbl=False):
        for q in ((-1, 1) if dbl else (0,)): X = x+q*w/2; R(X-w/2, y0, X+w/2, y0+h, z-.02, z, m or frame); R(X-w/2+.11, y0+.28, X+w/2-.11, y0+h-.12, z, z+.01, inside); R(X+w*.28*(1 if q <= 0 else -1)-.02, y0+.85, X+w*.28*(1 if q <= 0 else -1)+.02, y0+1.35, z, z+.08, alu)
        W = w*(2 if dbl else 1); R(x-W/2, y0+h, x+W/2, y0+h+.5, z-.02, z, inside); R(x-W/2, y0+h, x+W/2, y0+h+.07, z, z+.06, frame)
    def wall(c, m, holes=()):
        """wall slab with rectangular holes: horizontal strips between the holes"""
        x, y, w, h = c; ys = sorted({y, y+h, *[v for q in holes for v in (q[1], q[3])]})
        for a, b in zip(ys, ys[1:]):
            hs = sorted((q[0], q[2]) for q in holes if q[1] <= a+1e-6 and q[3] >= b-1e-6); X = x
            for p, q in hs: 
                if p > X: R(X, a, p, b, -1, 0, m)
                X = max(X, q)
            if X < x+w: R(X, a, x+w, b, -1, 0, m)
    def tiles(x0, y0, x1, y1, m, dx=.3, dy=.3, z=.0, gap=.02):
        nx, ny = max(1, round((x1-x0)/dx)), max(1, round((y1-y0)/dy)); dx, dy = (x1-x0)/nx, (y1-y0)/ny; [R(x0+i*dx+gap/2, y0+j*dy+gap/2, x0+(i+1)*dx-gap/2, y0+(j+1)*dy-gap/2, z, z+.015, m[(i+j) % len(m)] if isinstance(m, list) else m) for i in range(nx) for j in range(ny)]
    C = lambda i: CELLS[f's{i}'][:2]
    R(-1, -1, 33, 33, -1.2, -1, dark)
    # 0 streamline moderne: cream with turquoise speed lines
    x, y = C(0); m = stucco('cream', (.72, .64, .50)); tq = M('tq', (.06, .32, .32), (.09, .38, .37), .4, scale=4); H_ = [(x+.5, y+.5, x+3.2, y+2.9), (x+3.5, y, x+4.7, y+2.9), (x+5, y+.5, x+7.5, y+2.9)]; wall((x, y, 8, 6.5), m, H_); shop(*[H_[0][k] for k in (0, 2, 1, 3)], 2); shop(*[H_[2][k] for k in (0, 2, 1, 3)], 2); door(x+4.1, y); [R(x, y+k, x+8, y+k+.09, 0, .10, tq, .02) for k in (3.15, 4.75, 5.0, 5.25)]; R(x, y+5.9, x+8, y+6.5, 0, .22, m, .05); R(x, y+3.05, x+8, y+3.15, 0, .5, m, .04); tiles(x, y, x+.5, y+.5, tq); tiles(x+.5, y+.06, x+3.2, y+.48, tq, z=-.05); tiles(x+5, y+.06, x+7.5, y+.48, tq, z=-.05); [cyl(x+k, y+5.6, .0+.16, 0, .05, tq) for k in (.6, 7.4)]; neon([(x+.1, y+5.82), (x+7.9, y+5.82)], NE['neonb'], .03, .25)
    # 1 zigzag deco: terracotta pink, fluted piers
    x, y = C(1); m = stucco('pinkd', (.66, .36, .27)); hi = stucco('ivory', (.74, .68, .56)); H_ = [(x+1, y+.45, x+3.4, y+3.0), (x+3.6, y, x+5.2, y+3.0), (x+5.4, y+.45, x+7, y+3.0)]; wall((x, y, 8, 6.5), m, H_); shop(x+1, x+3.4, y+.45, y+3, 2, trans=y+2.5); shop(x+5.4, x+7, y+.45, y+3, 2, trans=y+2.5); door(x+4.4, y, w=.75, dbl=True, m=gold)
    for px_ in (x+.45, x+7.55): [R(px_-.40+k*.17, y, px_-.40+k*.17+.10, y+6.5, 0, .16, hi, .02) for k in range(5)]
    for k in range(9): X = x+1.2+k*.7; poly([(X-.35, y+4.6), (X+.35, y+4.6), (X, y+5.25)], 0, .10, hi); poly([(X-.2, y+4.65), (X+.2, y+4.65), (X, y+5.05)], .1, .16, gold)
    R(x+.9, y+5.45, x+7.1, y+5.6, 0, .14, hi, .02); R(x+.9, y+4.4, x+7.1, y+4.55, 0, .14, hi, .02); [R(x+4+k*.36-.06, y+5.6, x+4+k*.36+.06, y+6.5-abs(k)*.12, 0, .22-abs(k)*.02, gold if k % 2 else hi, .015) for k in range(-6, 7)]
    # 2 mid-century: flagstone pier, slanted fascia, big glass
    x, y = C(2); m = stucco('offw', (.70, .68, .63)); og = M('og', (.62, .17, .03), (.68, .22, .05), .5, scale=3); H_ = [(x+2.2, y+.25, x+5.9, y+3.1), (x+6.1, y, x+7.3, y+3.1)]; wall((x, y, 8, 6.5), m, H_); shop(x+2.2, x+5.9, y+.25, y+3.1, 3, True, trans=y+2.45); door(x+6.7, y, w=1.1)
    st = [M(f'fl{i}', tuple(np.array(c)*.75), c, .95, scale=6, bump=.02) for i, c in enumerate([(.38, .29, .20), (.45, .36, .26), (.30, .24, .19), (.42, .28, .18)])]; Y = y
    while Y < y+6.4:
        h = r.uniform(.14, .32); X = x
        while X < x+1.95: w = r.uniform(.25, .8); R(X+.012, Y+.012, min(X+w, x+2.0)-.012, min(Y+h, y+6.5)-.012, 0, r.uniform(.10, .2), st[r.integers(4)], .015); X += w
        Y += h
    poly([(x+2, y+3.3), (x+8, y+3.3), (x+8, y+5.4), (x+2, y+4.9)], 0, .25, og); [R(x+2.05, y+3.35+k*.3, x+8, y+3.37+k*.3, .25, .27, dark) for k in range(1, 6)]; [neon([(x+7.2+.42*math.cos(a), y+5.9+.42*math.sin(a)), (x+7.2-.42*math.cos(a), y+5.9-.42*math.sin(a))], NE['neony'], .02, .1) for a in np.linspace(0, math.pi, 5)[:-1]]
    # 3 Spanish revival: three arches, tile coping
    x, y = C(3); m = stucco('spw', (.76, .70, .60)); tl = M('tl', (.36, .13, .06), (.52, .22, .11), .85, scale=5); R(x, y, x+8, y+6.5, -.5, 0, m)
    for k in range(3):
        X = x+1.45+k*2.55; poly(arch(X, y, 2.1, 3.15), 0, .10, stucco('spw2', (.62, .52, .40))); poly(arch(X, y, 1.8, 3.0), .10, .102, inside); [R(X-.9+.6*j-.03, y, X-.9+.6*j+.03, y+2.4, .1, .16, wood) for j in range(4)]; R(X-.9, y, X+.9, y+.55, .1, .15, wood); R(X-.9, y+2.1, X+.9, y+2.18, .1, .16, wood); R(X-.25, y+1.0, X+.3, y+1.7, .1, .13, goods[k*2]); 
        if k < 2: R(X+1.2, y+2.1, X+1.36, y+2.55, 0, .22, dark); R(X+1.22, y+2.15, X+1.34, y+2.45, .22, .24, NE['bulb'])
    [cyl(x+.14+k*.27, y+5.85, .13, 0, .30, tl, 10) for k in range(30)]; R(x, y+5.95, x+8, y+6.5, 0, .28, tl); R(x, y+5.55, x+8, y+5.7, 0, .16, wood); [R(x+1.45+k*2.55-.4, y+4.0, x+1.45+k*2.55+.4, y+5.1, .0, .02, dark) for k in range(3)]; [R(x+1.45+k*2.55-.4+j*.2-.015, y+4.0, x+1.45+k*2.55-.4+j*.2+.015, y+5.1, .02, .08, frame) for k in range(3) for j in range(5)]
    # 4 brick with steel canopy
    x, y = C(4); bk = [M(f'bk{i}', tuple(np.array(c)*.8), c, .95, scale=8) for i, c in enumerate([(.27, .080, .045), (.33, .105, .06), (.22, .07, .045), (.30, .12, .075)])]; mo = M('mortar', (.26, .22, .18)); H_ = [(x+.7, y+.5, x+4.6, y+2.95), (x+5.1, y, x+6.2, y+2.95), (x+6.5, y+.9, x+7.5, y+2.4)]; wall((x, y, 8, 6.5), mo, H_); shop(x+.7, x+4.6, y+.5, y+2.95, 4, fr=dark, trans=y+2.3); door(x+5.65, y, m=wood); shop(x+6.5, x+7.5, y+.9, y+2.4, 1, fr=dark)
    for j in range(65):
        for i in range(33):
            X = x+(i-.5*(j % 2))*.25; Y = y+j*.1
            if X+.24 > x+8 or X < x-.13 or any(a-.05 < X+.12 < c+.05 and b-.02 < Y+.05 < d+.02 for a, b, c, d in H_): continue
            R(max(X, x)+.006, Y+.007, X+.244, Y+.093, 0, .018, bk[r.integers(4)])
    R(x+.4, y+3.05, x+7.7, y+3.2, 0, .9, dark, .02); R(x, y+6.2, x+8, y+6.5, 0, .2, hi, .03); [box(x+k, y+5.9, .5, .22, 0, .1, bk[2]) for k in np.arange(.5, 8, 1)]; fw = M('fadew', (.42, .30, .24), (.55, .44, .36), .95, scale=7); fit('EST. 1927', x+4, y+4.6, 5, .9, fw, z=.022, bold=.02)
    # 5 black vitrolite, gold lines, neon outline
    x, y = C(5); vb = M('vb', (.018, .018, .022), rough=.12); H_ = [(x+.6, y+.7, x+2.9, y+2.8), (x+3.2, y, x+4.8, y+2.8), (x+5.1, y+.7, x+7.4, y+2.8)]; wall((x, y, 8, 6.5), dark, H_); [tiles(*q, vb, .8, .55, .0, .015) for q in ((x, y, x+.6, y+6.5), (x+7.4, y, x+8, y+6.5), (x+.6, y+2.8, x+7.4, y+6.5), (x+.6, y, x+2.9, y+.7), (x+5.1, y, x+7.4, y+.7), (x+2.9, y, x+3.2, y+2.8), (x+4.8, y, x+5.1, y+2.8))]; shop(x+.6, x+2.9, y+.7, y+2.8, 1, fr=gold, kind=2); shop(x+5.1, x+7.4, y+.7, y+2.8, 1, fr=gold, kind=2); door(x+4, y, w=.75, dbl=True, m=gold)
    [R(x, y+k, x+8, y+k+.05, .015, .06, gold) for k in (3.0, 4.7, 4.85, 6.3)]; neon([(x+.3, y+.2), (x+.3, y+5.6), (x+.9, y+6.1), (x+7.1, y+6.1), (x+7.7, y+5.6), (x+7.7, y+.2)], NE['neonp'], .035); neon([(x+.5, y+.2), (x+.5, y+5.5), (x+1, y+5.9), (x+7, y+5.9), (x+7.5, y+5.5), (x+7.5, y+.2)], NE['neonb'], .03)
    # 6 mustard mid-century with corrugated band and round windows
    x, y = C(6); m = stucco('must', (.62, .40, .10)); H_ = [(x+.4, y+.6, x+2.5, y+2.9), (x+2.8, y+.6, x+4.9, y+2.9), (x+5.3, y, x+6.4, y+2.9)]; wall((x, y, 8, 6.5), m, H_); shop(x+.4, x+2.5, y+.6, y+2.9, 1, kind=1); shop(x+2.8, x+4.9, y+.6, y+2.9, 1, kind=1); door(x+5.85, y); [cyl(x+7.25, y+k, .34, 0, .05, alu) and cyl(x+7.25, y+k, .27, .05, .055, inside) for k in (1.2, 2.2)]; cw = M('cw', (.66, .64, .58), rough=.5); [R(x+k, y+3.2, x+k+.10, y+4.9, 0, .12, cw, .03) for k in np.arange(0, 7.95, .16)]; R(x, y+4.9, x+8, y+5.0, 0, .3, og); R(x, y+3.1, x+8, y+3.2, 0, .3, og)
    # 7 limestone bank: tall bays, bronze
    x, y = C(7); m = stucco('lime', (.62, .56, .46), sc=2); H_ = [(x+.9+k*2.2, y+.5, x+2.7+k*2.2, y+4.9) for k in range(3)]; wall((x, y, 8, 6.5), m, H_)
    for a, b, c_, d in H_: shop(a, c_, b, d, 3, fr=gold, trans=b+2.1, kind=3); R(a, b+2.05, c_, b+2.55, -.3, -.08, gold); [cyl(a+.3+j*.6, b+2.3, .16, -.08, -.04, M('verd', (.10, .24, .19), (.16, .33, .26), .6, scale=9)) for j in range(3)]
    for k in range(4): X = x+.45+k*2.2+(.25 if k == 3 else 0); [R(X-.3+j*.17, y+.4, X-.3+j*.17+.09, y+5.2, 0, .1, m, .02) for j in range(4)]; R(X-.42, y, X+.42, y+.4, 0, .14, m, .02); R(X-.42, y+5.1, X+.42, y+5.35, 0, .16, m, .02)
    R(x, y+5.35, x+8, y+5.5, 0, .3, m, .03); R(x, y+6.2, x+8, y+6.5, 0, .4, m, .04); [box(x+k, y+5.87, .30, .30, 0, .12, m, math.pi/4) for k in np.arange(.4, 8, .8)]
    # 8 faded teal stucco: roll shutter, barred window, vents
    x, y = C(8); m = stucco('tealw', (.20, .42, .42)); sh = M('shut', (.34, .34, .34), (.45, .45, .44), .5, .5, scale=2); H_ = [(x+.6, y, x+3.8, y+2.9), (x+4.3, y, x+5.3, y+2.6), (x+5.8, y+1.0, x+7.4, y+2.5)]; wall((x, y, 8, 6.5), m, H_); [R(x+.6, y+k, x+3.8, y+k+.11, -.25, -.15-.04*(int(k*7) % 2), sh, .02) for k in np.arange(0, 2.9, .13)]; door(x+4.8, y, 2.1, m=M('gdoor', (.05, .10, .07), rough=.5)); shop(x+5.8, x+7.4, y+1, y+2.5, 2, True); [R(x+5.8+k, y+1, x+5.8+k+.025, y+2.5, .0, .04, dark) for k in np.arange(.1, 1.6, .16)]; R(x+.3, y+3.0, x+7.7, y+4.4, 0, .15, cw); R(x+.38, y+3.08, x+7.62, y+4.32, .15, .16, goods[1]); R(x, y+6.3, x+8, y+6.5, 0, .1, hi); tube('p', [(x+7.75, y, .08), (x+7.75, y+6.3, .08)], .05, sh)
    gr = [M(f'graf{i}', c, rough=.8) for i, c in enumerate([(.5, .05, .2), (.6, .5, .1), (.05, .25, .5)])]; [fit(t, x+2.2, y+k, 2.8, .7, gr[i], z=-.10, shear=.25, bold=.05) for i, (t, k) in enumerate((('ZEKO', .9), ('LA 88', 1.9)))]
    # 9 diner: chrome and red bands, long window
    x, y = C(9); rd = M('rd', (.42, .025, .02), (.50, .04, .03), .3, scale=2); H_ = [(x+.3, y+.95, x+5.6, y+2.7), (x+6.0, y, x+7.1, y+2.7)]; wall((x, y, 8, 6.5), alu, H_); shop(x+.3, x+5.6, y+.95, y+2.7, 5, kind=3); door(x+6.55, y, m=alu); [R(x, y+k, x+8, y+k+.16, 0, .06, rd if j % 2 else alu, .02) for j, k in enumerate(np.arange(2.75, 4.3, .2))]; [R(x, y+k, x+5.9, y+k+.16, 0, .05, rd if j % 2 else alu, .02) for j, k in enumerate(np.arange(.05, .85, .2))]; tiles(x, y+4.4, x+8, y+6.5, [cw, rd], .35, .35); neon([(x, y+4.36), (x+8, y+4.36)], NE['neonr'], .04); neon([(x, y+2.72), (x+8, y+2.72)], NE['neonb'], .03)
    # 10 mural: sunset, palms, hills on a white wall
    x, y = C(10); R(x, y, x+8, y+6.5, -.5, 0, stucco('spw', (.76, .70, .60)))
    for k, c in enumerate([(.10, .06, .22), (.28, .07, .26), (.52, .10, .20), (.66, .22, .10), (.72, .42, .10)]): R(x+.3, y+6.1-(k+1)*.92, x+7.7, y+6.1-k*.92, 0, .004, M(f'mu{k}', tuple(.85*v for v in c), c, .8, scale=4))
    cyl(x+5.4, y+2.4, 1.15, .004, .006, M('mus', (.80, .62, .25), rough=.8)); poly([(x+.3, y+1.5)]+[(x+.3+7.4*t, y+2.1+.5*math.sin(t*9)+.3*math.sin(t*23)) for t in np.linspace(0, 1, 30)]+[(x+7.7, y+1.5)], .007, .009, M('muh', (.07, .03, .10), rough=.8)); R(x+.3, y+.6, x+7.7, y+1.5, .006, .008, M('muw', (.03, .16, .28), (.05, .24, .36), .8, scale=5, stretch=(.3, 3, 1)))
    for X, Y, hh in ((1.2, .8, 3.6), (2.3, .7, 2.6), (6.9, .7, 3.1)):
        tube('t', [(x+X, y+Y, .01), (x+X+.12, y+Y+hh*.6, .01), (x+X+.05, y+Y+hh, .01)], .05, M('muh', (0, 0, 0)), 4)
        for a in np.linspace(-.5, math.pi+.5, 9): tube('t', [(x+X+.05+t*.95*math.cos(a), y+Y+hh+t*.75*math.sin(a)-.6*t*t, .012) for t in np.linspace(0, 1, 6)], [.07, .08, .07, .05, .03, .01], M('muh', (0, 0, 0)), 4)
    # 11 side / rear wall
    x, y = C(11); m = M('side', (.44, .38, .30), (.62, .55, .45), .95, scale=1.6, detail=11, dist=.8, bump=.012, stretch=(1.3, .5, 1)); R(x, y, x+8, y+6.5, -.5, 0, m); [tube('p', [(x+k, y, .07), (x+k, y+6.4, .07)], .05, sh) for k in (2.7, 7.6)]; R(x+4.2, y+3.8, x+5.4, y+4.7, 0, .3, sh, .03); [R(x+4.3, y+3.9+k, x+5.3, y+3.95+k, .3, .33, dark) for k in np.arange(0, .7, .12)]; R(x+.7, y, x+1.8, y+2.2, 0, .05, M('sdoor', (.20, .20, .19), rough=.5)); R(x+5.8, y+3.6, x+6.8, y+4.6, .0, .03, dark); R(x, y+6.3, x+8, y+6.5, 0, .1, m)
    # theatre: cream terracotta tower with a great arch, vermilion piers, gold sunburst
    x, y, w, h = CELLS['theatre']; cx = x+w/2; ver = M('ver', (.38, .035, .02), (.48, .06, .03), .5, scale=3); m = hi; R(x, y, x+w, y+h, -1, -.4, stucco('thb', (.42, .16, .10))); poly(arch(cx, y, 6.6, 9.6, 30), -.4, .02, m); poly(arch(cx, y, 5.8, 9.1, 30), .02, .04, gold); poly(arch(cx, y, 5.4, 8.85, 30), .04, .05, ver)
    for a in np.linspace(.10, math.pi-.10, 17): c_, s_ = math.cos(a), math.sin(a); poly([(cx+.9*c_-.05*s_, y+6.2+.9*s_+.05*c_), (cx+2.5*c_-.13*s_, y+6.2+2.5*s_+.13*c_), (cx+2.62*c_, y+6.2+2.62*s_), (cx+2.5*c_+.13*s_, y+6.2+2.5*s_-.13*c_), (cx+.9*c_+.05*s_, y+6.2+.9*s_-.05*c_)], .05, .16, gold)
    cyl(cx, y+6.2, .85, .05, .22, gold); cyl(cx, y+6.2, .6, .22, .3, ver); cyl(cx, y+6.2, .3, .3, .36, NE['bulb'])
    for q in (-1, 1):
        for k, (px_, hh, mm) in enumerate(((3.75, 11.2, ver), (4.55, 10.2, m), (5.3, 9.2, ver), (6.05, 8.2, m))): R(cx+q*px_-.33, y, cx+q*px_+.33, y+hh, -.4, .35-.06*k, mm, .04); R(cx+q*px_-.38, y+hh, cx+q*px_+.38, y+hh+.35, -.4, .42-.06*k, gold, .03); [R(cx+q*px_+j*.15-.03, y+.5, cx+q*px_+j*.15+.03, y+hh-.4, .35-.06*k, .39-.06*k, gold if mm is ver else stucco('thb', (0, 0, 0))) for j in (-1, 1)]
        neon([(cx+q*3.4, y+3), (cx+q*3.4, y+11)], NE['neony'], .05, .5); neon([(cx+q*4.15, y+3), (cx+q*4.15, y+10.2)], NE['neonr'], .04, .45)
    [R(cx+k*.62-.2, y+9.7, cx+k*.62+.2, y+12.4-abs(k)*.35, -.4, .30-.03*abs(k), m if k % 2 else gold, .03) for k in range(-4, 5)]
    for k in range(-2, 3): X = cx+k*1.08; R(X-.5, y, X+.5, y+2.5, .05, .07, gold); R(X-.42, y+.15, X+.42, y+2.35, .07, .08, inside); R(X-.02, y+.15, X+.02, y+2.35, .08, .1, gold)
    for q in (-1, 1): [(R(cx+q*k-.42, y+.9, cx+q*k+.42, y+2.3, .4, .45, gold), R(cx+q*k-.36, y+.97, cx+q*k+.36, y+2.23, .45, .46, goods[int(k*2+q) % 8]), R(cx+q*k-.30, y+1.05, cx+q*k+.30, y+1.25, .46, .47, goods[3])) for k in (3.75, 4.75, 5.75)]
    # deco office floors, hotel floors (both 2 x 2 bays, tileable)
    x, y, w, h = CELLS['deco']; m = stucco('decog', (.60, .52, .40)); sp = M('sp', (.10, .22, .19), (.15, .30, .25), .5, scale=8)
    R(x, y, x+w, y+h, -.4, -.02, sp)
    for i in range(2):
        for j in range(2):
            X, Y = x+(i+.5)*w/2, y+j*h/2
            for q in (-.55, .55): R(X+q-.45, Y+.85, X+q+.45, Y+2.7, -.02, .0, frame); R(X+q-.38, Y+.92, X+q+.38, Y+2.63, .0, .01, inside if r.random() < .35 else gin); R(X+q-.4, Y+1.75, X+q+.4, Y+1.80, .01, .03, frame); R(X+q-.38, Y+2.0+r.uniform(-.3, .3), X+q+.38, Y+2.63, .01, .015, cw if r.random() < .5 else gin)
            [poly([(X+k*.3-.13, Y+.1), (X+k*.3+.13, Y+.1), (X+k*.3, Y+.65)], -.02, .06, gold) for k in range(-3, 4)]
        X = x+i*w/2; [R(max(X+q-.13, x), y, min(X+q+.13, x+w), y+h, -.02, .28-.1*abs(q)*3, m, .02) for q in (-.32, 0, .32) if x-.13 < X+q]
    [R(x+w+q-.13, y, min(x+w+q+.13, x+w), y+h, -.02, .28-.1*abs(q)*3, m, .02) for q in (-.32, 0)]
    x, y, w, h = CELLS['hotel']; m = stucco('hot', (.70, .62, .52)); R(x, y, x+w, y+h, -.6, -.02, m)
    for i in range(2):
        for j in range(2):
            X, Y = x+(i+.5)*w/2, y+j*h/2; R(X-1.15, Y+.25, X+1.15, Y+2.6, -.02, 0, frame); R(X-1.08, Y+.3, X+1.08, Y+2.53, 0, .01, inside if r.random() < .5 else gin); [R(X+q-.03, Y+.3, X+q+.03, Y+2.53, .01, .03, alu) for q in (-.36, .36)]; R(X-1.05, Y+.3, X-.5, Y+2.5, .01, .02, cw); R(X-1.4, Y+.05, X+1.4, Y+.22, -.02, .9, m, .02); R(X-1.4, Y+.22, X+1.4, Y+.95, .86, .88, M('bal', (.10, .28, .30), rough=.3)); R(X-1.4, Y+.95, X+1.4, Y+1.0, .82, .92, alu)
        X = x+i*w/2; R(max(X-.12, x), y, X+.12, y+h, -.02, .5, m, .02)
    R(x+w-.12, y, x+w, y+h, -.02, .5, m)
    # modernist house: glass wall with a lit room, and small house parts
    x, y, w, h = CELLS['glass']; R(x, y, x+w, y+h, -.6, -.5, M('room', (.42, .28, .16), (.52, .37, .23), .4, emit=(.62, .37, .16), scale=.7)); R(x, y, x+w, y+.35, -.5, -.3, wood); R(x+.8, y+.35, x+3.0, y+.95, -.45, -.3, goods[3]); R(x+.8, y+.9, x+3.0, y+1.25, -.45, -.4, goods[3]); R(x+3.6, y+1.2, x+5.2, y+2.2, -.5, -.45, goods[7]); cyl(x+3.3, y+1.8, .22, -.45, -.4, NE['bulb']); cyl(x+6.4, y+2.0, .26, -.45, -.4, NE['bulb']); R(x+5.8, y+.35, x+7.2, y+1.0, -.45, -.4, wood); R(x+6.9, y+.35, x+7.8, y+2.6, -.45, -.4, goods[4]); R(x, y+2.75, x+w, y+h, -.4, .0, wood); [R(x+k*2-.05, y, x+k*2+.05, y+h, -.3, .02, dark) for k in range(5)]; R(x, y, x+w, y+.08, -.3, .02, dark)
    for n in ('win', 'arch', 'garage', 'stucco'): x, y, w, h = CELLS[n]; R(x, y, x+w, y+h, -.4, 0, stucco('hs', (.74, .67, .56), sc=1.6))
    x, y, w, h = CELLS['win']; R(x+.6, y+.85, x+2.4, y+2.25, 0, .06, hi, .02); R(x+.7, y+.95, x+2.3, y+2.15, .06, .065, inside); [R(x+k-.03, y+.95, x+k+.03, y+2.15, .065, .09, dark) for k in (.73, 1.1, 1.5, 1.9, 2.27)]; [R(x+.7, y+k-.02, x+2.3, y+k+.02, .065, .085, dark) for k in (1.35, 1.75)]; R(x+.45, y+.72, x+2.55, y+.85, 0, .2, tl)
    x, y, w, h = CELLS['arch']; poly(arch(x+1.5, y, 1.6, 2.5), 0, .1, hi); poly(arch(x+1.5, y, 1.3, 2.32), .1, .11, wood); [R(x+1.5+k-.02, y, x+1.5+k+.02, y+1.9, .11, .13, dark) for k in (-.3, 0, .3)]; R(x+.35, y+1.5, x+.5, y+1.9, 0, .2, dark); R(x+.37, y+1.55, x+.48, y+1.82, .2, .21, NE['bulb'])
    x, y, w, h = CELLS['garage']; R(x+.2, y, x+2.8, y+2.3, 0, .01, dark); [R(x+.25+i*.63, y+.05+j*.56, x+.25+i*.63+.6, y+.05+j*.56+.53, .01, .05, cw, .03) for i in range(4) for j in range(4)]; R(x+.1, y+2.3, x+2.9, y+2.42, 0, .15, wood)
    # signs, blades (letters turned so that the board reads downwards), marquee
    bgs = [goods[6], goods[6], M('sgy', (.65, .40, .03)), M('sgg', (.02, .10, .06)), goods[6], M('sgr', (.30, .02, .015)), M('sgw', (.72, .70, .64)), M('sgn', (.015, .03, .10))]
    for i, (t, c) in enumerate(NAMES): x, y, w, h = CELLS[f'n{i}']; R(x, y, x+w, y+h, 0, .05, bgs[i]); fc = NE[c]; fit(t, x+3, y+.5, 5.3, .78, fc if i != 2 else M('kk', (.02, .02, .02)), z=.09, bold=.012, ext=.02); [R(x+.05, y+q, x+5.95, y+q+.03, .05, .09, fc) for q in (.05, .90)]
    for n, t, bg, c in (('blade0', 'STARLITE', ver, 'bulb'), ('blade1', 'MOTEL', M('mtb', (.02, .16, .20)), 'neonp')):
        x, y, w, h = CELLS[n]; R(x, y, x+w, y+h, 0, .05, bg); [txt(ch, x+w*(i+.5)/len(t), y+.5, .82, NE[c], z=.09, rot=math.pi/2, bold=.02, ext=.02) for i, ch in enumerate(t)]; [cyl(x+.1+k*.193, y+q, .035, .05, .1, NE['bulb'], 8) for k in range(31) for q in (.06, .92)]
    x, y, w, h = CELLS['marq']; R(x, y, x+w, y+h, 0, .05, M('mwh', (.72, .68, .56), rough=.5, emit=(.55, .46, .30))); kk = M('kk', (.02, .02, .02)); fit('MIDNIGHT ON MULHOLLAND', x+3, y+.68, 5.6, .46, kk, z=.06, bold=.008); fit('WORLD PREMIERE TONIGHT  8 PM', x+3, y+.25, 4.6, .30, M('rr', (.50, .02, .02)), z=.06, bold=.005)
    x, y, w, h = CELLS['marq2']; R(x, y, x+w, y+h, 0, .05, ver); fit('STARLITE PALACE', x+3, y+.5, 5.2, .7, NE['bulb'], z=.09, bold=.02); [cyl(x+.1+k*.193, y+q, .035, .05, .1, NE['bulb'], 8) for k in range(31) for q in (.06, .94)]
    for n, (c, ro, me, em) in SW.items(): x, y = swatch(n); m = M('sw_'+n, c, rough=ro, metal=me, emit=em or None); R(x-.265, y-.31, x+.265, y+.31, .9, .95, m)
    passes(s, 'la', 0, 0, 32, 32, 2048)
    a = np.asarray(Image.open(TEX+'/la.png').convert('RGB'), float)/255; n = a.shape[0]; f = n/32; from scipy.ndimage import gaussian_filter; Y, X = np.mgrid[0:n, 0:n]; v = 1-Y/n; g = np.ones((n, n)); q = np.random.default_rng(1)      # weathering: rain streaks below the parapets, splash dirt at the foot, broad blotches
    st_ = gaussian_filter(q.random((n, n)), (f*1.1, f*.05)); st_ = (st_-st_.mean())/st_.std(); bl = gaussian_filter(q.random((n, n)), f*.5); bl = (bl-bl.mean())/bl.std(); yy = (v*32 % 6.5)/6.5; sh_ = v*32 < 19.5
    g = np.where(sh_, 1-.10*np.clip(st_, 0, 2)*yy-.05*np.clip(bl, -1, 2)-.30*np.exp(-yy*6.5/.35), 1-.04*np.clip(bl, -1, 2)); g[(X/n*32 > 19.4) & (v*32 > 19.5)] = 1; Image.fromarray((np.clip(a*g[..., None], 0, 1)*255).astype(np.uint8)).save(TEX+'/la.png')
if 'tower' in ONLY:                                       # skyline: four facade strips of 16 bays x 16 floors (one unit = one bay)
    s = setup(); r = np.random.default_rng(6); lit = [M(f'l{i}', (.25, .20, .14), emit=(1.0*k, .62*k, .30*k), rough=.2) for i, k in enumerate((.25, .5, .9))]
    for q, (wall_, gl, ww, wh) in enumerate((((.46, .34, .25), (.10, .10, .11), .62, .55), ((.18, .21, .24), (.12, .16, .19), .94, .72), ((.52, .49, .44), (.06, .07, .08), .50, 1.0), ((.12, .13, .15), (.05, .06, .075), .94, .60))):
        wm = M(f'w{q}', wall_, rough=.8 if q != 1 else .3); gm = M(f'gl{q}', gl, rough=.12, metal=.4); R(q*16, 0, q*16+16, 64, -.2, 0, wm)
        for i in range(16):
            for j in range(64): R(q*16+i+.5-ww/2, j+.5-wh/2, q*16+i+.5+ww/2, j+.5+wh/2, 0, .02, lit[r.integers(3)] if r.random() < .10 else gm)
    rend(s, 'tower', 0, 0, 64, 64, 1024, 16); data_pass('mr'); rend(s, 'tower_mr', 0, 0, 64, 64, 512, 4, 0, True); data_pass('e'); rend(s, 'tower_e', 0, 0, 64, 64, 512, 8, 0)
def seamless(f, n):
    a = np.asarray(Image.open(f).convert('RGB'), float)
    for ax in (0, 1): a = np.moveaxis(a, ax, 0); k = len(a)-n; w = np.linspace(0, 1, k)[:, None, None]; w = w*w*(3-2*w); b = a[:n].copy(); b[:k] = b[:k]*w+a[n:n+k]*(1-w); a = np.moveaxis(b, 0, ax)
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(f)
if 'sand' in ONLY:                                        # 8 x 8 m of trampled beach sand with tyre tracks of the lifeguard truck left out
    s = setup(); r = np.random.default_rng(3); bpy.ops.mesh.primitive_grid_add(x_subdivisions=600, y_subdivisions=600, size=12, location=(5, 5, 0)); o = bpy.context.object; o.data.materials.append(M('sand', (.44, .33, .215), (.60, .475, .335), .95, scale=.8, detail=12, stops=(.3, .7), bump=.10))
    for sc, st, ty in ((.9, .10, 'CLOUDS'), (.33, .07, 'CLOUDS')): t = bpy.data.textures.new('t', ty); t.noise_scale = sc; d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = st; d.texture_coords = 'GLOBAL'
    for _ in range(420): x, y = r.uniform(-1, 11, 2); a = r.uniform(0, 6.28); cyl(x, y, r.uniform(.05, .10), .02, r.uniform(.03, .055), M('sand2', (.36, .26, .165), rough=.95), 9)
    rend(s, 'sand', 0, 0, 10, 10, 640, 32); data_pass('n'); rend(s, 'sand_n', 0, 0, 10, 10, 640, 6, 0, True); [seamless(f'{TEX}/{f}.png', 512) for f in ('sand', 'sand_n')]
if 'star' in ONLY:                                        # walk-of-fame pavement, 6 m along x 3 m across, tileable: charcoal terrazzo squares, coral stars with brass rims
    s = setup(); r = np.random.default_rng(3); k = M('ter', (.055, .055, .058), (.10, .10, .102), .25, scale=60, detail=3, stops=(.42, .58)); ed = M('ed', (.30, .28, .25), (.40, .37, .33), .7, scale=5); br = M('br', (.60, .38, .10), rough=.25, metal=.9); co = M('co', (.52, .17, .13), (.62, .24, .18), .3, scale=50, detail=3); R(-1, -1, 7, 4, -.2, 0, ed)
    star = lambda x, y, q: [(x+(q if i % 2 == 0 else q*.42)*math.cos(math.pi/2+i*math.pi/5), y+(q if i % 2 == 0 else q*.42)*math.sin(math.pi/2+i*math.pi/5)) for i in range(10)]
    for i in range(4):
        for j in range(2):
            x, y = .75+i*1.5, .75+j*1.5; R(x-.735, y-.735, x+.735, y+.735, 0, .002, k)
            if j == 1: poly(star(x, y, .56), .002, .004, br); poly(star(x, y, .51), .004, .006, co); cyl(x, y+.02, .11, .006, .008, br, 18); R(x-.24, y+.17, x+.24, y+.215, .006, .008, br)
    passes(s, 'star', 0, 0, 6, 3, 512, 32, False)
if 'signs' in ONLY:                                       # flat colour atlas 2048 x 1024 (32 x 16 units) for the instanced boards
    s = setup(); em = lambda n, c: mat(n, (0, 0, 0), rough=1, emit=c, estr=1.); W_, R_, K_, N_, Y_, B_, G_, O_, FG, PK, TE, SK = [em(*q) for q in (('w', (.80,.79,.76)), ('r', (.50,.018,.014)), ('k', (.012,.013,.016)), ('n', (.010,.035,.11)), ('y', (.72,.42,.02)), ('b', (.015,.16,.36)), ('g', (.012,.13,.10)), ('o', (.68,.16,.012)), ('fg', (.004,.12,.045)), ('pk', (.62,.10,.22)), ('te', (.02,.28,.30)), ('sk', (.45,.24,.14)))]
    q = lambda x, y, w, h, m, z=0.: box(x+w/2, y+h/2, w, h, z, z+.002, m)
    for k, sg in enumerate((1, -1)):                      # chevrons: (0,12) left, (4,12) right
        x = k*4; q(x, 12, 4, 4, Y_)
        for j in (-.95, .95): c = x+2+j; poly([(c+sg*(-.85), 14), (c+sg*.15, 12.35), (c+sg*.95, 12.35), (c+sg*(-.05), 14), (c+sg*.95, 15.65), (c+sg*.15, 15.65)], .003, .004, K_)
    for k, t in enumerate(('100', '50')): x = 8+k*4; q(x, 12, 4, 4, W_); q(x+.2, 12.2, 3.6, 3.6, K_, .003); q(x+.32, 12.32, 3.36, 3.36, W_, .006); txt(t, x+2, 14, 1.9 if k == 0 else 2.3, K_, .02, bold=.045)
    def banner(y, x, w, bg, fg, t, sub, deco, size=1.05): q(x, y, w, 2, bg); fit(t, x+w*.60, y+1.1, 5, size, fg, z=.02, bold=.03, shear=.18); txt(sub, x+w*.60, y+.38, .30, fg, .02, bold=.004); deco(x+1.25, y+1, fg)
    def star(x, y, m, k=.8): poly([(x+(k if i % 2 == 0 else k*.42)*math.cos(math.pi/2+i*math.pi/5), y+(k if i % 2 == 0 else k*.42)*math.sin(math.pi/2+i*math.pi/5)) for i in range(10)], .01, .012, m)
    def wave(x, y, m): [tube('w', [(x-.7+i*.1, y-.35+j*.35+.13*math.sin(i*.9), .01) for i in range(15)], .06, m, 4) for j in range(3)]
    def bolt(x, y, m): poly([(x-.1, y+.75), (x+.45, y+.75), (x+.1, y+.15), (x+.5, y+.15), (x-.35, y-.8), (x-.05, y-.1), (x-.45, y-.1)], .01, .012, m)
    def ring(x, y, m): tube('w', [(x+.55*math.cos(a), y+.55*math.sin(a), .01) for a in np.linspace(0, 6.283, 28, endpoint=False)], .14, m, 4, True)
    def palmg(x, y, h, m, k=1.):
        tube('t', [(x, y, .02), (x+.10*k, y+h*.6, .02), (x+.04*k, y+h, .02)], .055*k, m, 4)
        for a in np.linspace(-.5, math.pi+.5, 11): tube('t', [(x+.04*k+t*1.05*k*math.cos(a), y+h+t*.8*k*math.sin(a)-.65*k*t*t, .022) for t in np.linspace(0, 1, 6)], [.07*k, .09*k, .08*k, .055*k, .03*k, .01], m, 4)
    banner(10, 0, 8, N_, W_, 'PACIFICA', 'SURFBOARDS  &  WETSUITS', wave); banner(10, 8, 8, Y_, K_, 'VOLTARA', 'HIGH  VOLTAGE  RACING', bolt); banner(8, 0, 8, W_, R_, 'KORDEO', 'PERFORMANCE  TIRES', ring); banner(8, 8, 8, G_, W_, 'SOLVANE', 'SUN  CARE  SINCE  1962', star)
    q(0, 5.6, 16, 2.4, K_); fit('LOS ANGELES', 8, 6.85, 11.4, 1.8, W_, z=.02, bold=.05); star(1.4, 6.8, Y_, .75); star(14.6, 6.8, Y_, .75); q(0, 5.6, 16, .16, R_, .003); q(0, 7.84, 16, .16, R_, .003)
    for i in range(32):
        for j in range(3): q(i*.5, 4+j*.5, .5, .5, W_ if (i+j) % 2 else K_)
    banner(2, 0, 8, O_, W_, 'EL SOL', 'TAQUERIA  24  HRS', star); banner(2, 8, 8, B_, W_, 'NORDVIK', 'AERO  COMPONENTS', bolt); q(0, 0, 8, 2, R_); txt('START', 4, 1, 1.5, W_, .02, bold=.05, sx=1.15); q(8, 0, 8, 2, FG); txt('SUNSET BL', 12, 1, 1.1, W_, .02, bold=.015)
    # freeway signs 8 x 3: (16,13) (24,13) (16,10) (24,10)
    def fwy(x, y, a, b, num, arrow): q(x, y, 8, 3, W_); q(x+.1, y+.1, 7.8, 2.8, FG, .003); fit(a, x+4.6, y+2.05, 5.6, .85, W_, z=.02, bold=.012); fit(b, x+4.4, y+1.05, 5.0, .75, W_, z=.02, bold=.008); poly([(x+.35, y+2.45), (x+.9, y+2.65), (x+1.45, y+2.45), (x+1.5, y+1.75), (x+.9, y+1.2), (x+.3, y+1.75)], .01, .012, W_); fit(num, x+.9, y+1.95, .95, .62, B_, z=.03, bold=.01); [poly([(x+c-.10, y+.75), (x+c+.10, y+.75), (x+c+.10, y+.45), (x+c+.28, y+.45), (x+c, y+.18), (x+c-.28, y+.45), (x+c-.10, y+.45)], .01, .012, W_) for c in arrow]
    fwy(16, 13, 'Hollywood Fwy', 'Downtown LA', '101', (2.4, 5.6)); fwy(24, 13, 'Santa Monica', 'Pacific Coast Hwy', '10', (2.4, 5.6)); fwy(16, 10, 'Griffith Park', 'Observatory', '2', (4,)); fwy(24, 10, 'Sunset Blvd', 'Hollywood Bowl', '405', (2.4, 5.6))
    # billboards 8 x 5: (16,5) (24,5) (16,0) (24,0)
    def grad(x, y, w, h, cs): n = len(cs); [q(x, y+h*i/n, w, h/n+.001, em(f'gr{x}{y}{i}', c)) for i, c in enumerate(cs)]
    lerp = lambda a, b, n: [tuple(np.array(a)*(1-t)+np.array(b)*t) for t in np.linspace(0, 1, n)]
    grad(16, 5, 8, 5, lerp((.70, .24, .05), (.05, .02, .14), 24)); cyl(21.9, 7.0, 1.25, .004, .006, em('sun', (.85, .50, .12)), 40); poly([(16, 5)]+[(16+8*t, 6.1+.45*math.sin(t*7)+.25*math.sin(t*19)) for t in np.linspace(0, 1, 40)]+[(24, 5)], .008, .01, em('hl', (.03, .01, .05))); [palmg(16.7+k*.75, 5.6+.2*(k % 2), 2.6-.35*k, K_, .8) for k in range(3)]; fit('MIDNIGHT ON', 20.8, 9.1, 5.4, .75, W_, z=.04, bold=.012); fit('MULHOLLAND', 20.6, 8.25, 6.0, 1.15, Y_, z=.04, bold=.03); fit('ONLY IN THEATRES THIS FALL', 20.6, 5.35, 5, .32, W_, z=.04, bold=.004)
    grad(24, 5, 8, 5, lerp((.02, .20, .26), (.01, .03, .10), 24)); poly([(27.0, 5), (32, 5), (32, 10), (30.6, 10), (29.2, 9.4), (28.3, 8.2), (28.0, 7.4), (27.5, 6.9), (28.0, 6.7), (27.9, 6.2), (28.3, 5.8)], .004, .006, em('face', (.50, .26, .15))); poly([(29.0, 10), (32, 10), (32, 6.2), (30.8, 7.6), (30.2, 9.0)], .007, .009, em('hair', (.10, .025, .012))); poly([(28.55, 8.3), (29.6, 8.5), (30.4, 8.2), (30.3, 7.75), (29.5, 7.55), (28.7, 7.8)], .01, .012, K_); poly([(27.8, 6.62), (28.3, 6.85), (28.75, 6.62), (28.3, 6.38)], .01, .012, R_); fit('THE LAST', 25.75, 8.7, 2.9, .8, W_, z=.04, bold=.015); fit('STARLET', 25.75, 7.75, 3.1, 1.1, PK, z=.04, bold=.03); star(25.7, 6.4, Y_, .5); fit('A FILM BY R. DELACROIX', 25.8, 5.45, 2.9, .3, W_, z=.04)
    q(16, 0, 8, 5, TE); poly([(16, 0), (24, 0), (24, 1.1), (16, 2.0)], .004, .006, Y_); fit('SOLVANE', 19.3, 3.6, 5.6, 1.45, W_, z=.04, bold=.03, shear=.18); fit('STAY GOLDEN.', 18.8, 2.5, 4.6, .7, W_, z=.04, bold=.01); box(22.6, 2.4, 1.1, 3.2, .01, .02, O_, -.12); box(22.42, 4.2, .6, .5, .01, .02, W_, -.12); cyl(22.6, 2.5, .38, .02, .03, Y_)
    q(24, 0, 8, 5, K_); poly([(24, 0), (32, 0), (32, 1.4), (24, .7)], .004, .006, R_); fit('KORDEO', 28, 3.75, 6.6, 1.5, W_, z=.04, bold=.04, shear=.18); fit('GRIPS THE CITY', 28, 2.55, 5, .6, Y_, z=.04, bold=.01, shear=.18); poly([(25.2, .95), (25.6, 1.25), (26.8, 1.45), (27.5, 1.95), (29.0, 1.95), (29.9, 1.45), (30.9, 1.25), (31.1, .85), (30.9, .6), (25.4, .55)], .01, .012, em('car', (.55, .05, .03))); poly([(27.0, 1.45), (27.6, 1.85), (28.9, 1.85), (29.5, 1.45)], .013, .015, N_); [cyl(c, .65, .36, .014, .02, K_) or cyl(c, .65, .2, .02, .03, W_) for c in (26.2, 30.0)]
    rend(s, 'signs', 0, 0, 32, 16, 2048, 16, 0)
