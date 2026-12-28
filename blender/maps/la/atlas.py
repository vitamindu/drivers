"""Building / sign textures: modelled in 3D and rendered straight down with Cycles under a uniform white sky (albedo x AO).
Writes blender/out/tex/{village,village_e,roof,stone,rockt,signs}.png (embedded as webp in world.glb / props.glb)."""
from common import *
TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True); ONLY = os.environ.get('ONLY', 'village,roof,stone,rockt,signs').split(',')
def setup():
    reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.max_bounces = 3; s.cycles.use_denoising = False; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.15; return s
def rend(s, name, x0, y0, w, h, px, spp=48, strength=1.15):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; c.type = 'ORTHO'; c.ortho_scale = max(w, h); o.location = (x0+w/2, y0+h/2, 20); s.render.resolution_x = px; s.render.resolution_y = round(px*h/w); s.cycles.samples = spp
    s.world.node_tree.nodes['Background'].inputs[1].default_value = strength; s.render.filepath = f'{TEX}/{name}.png'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); print(name, 'ok', flush=True)
def nmat(name, a, b, scale=2., detail=8, dist=.0, stops=(.35, .65), bump=0., stretch=(1, 1, 1), emit=None):
    m = mat(name, a, rough=1.); nt = m.node_tree; L = nt.links.new; g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L(g.outputs['Position'], mp.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = dist; L(mp.outputs[0], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = stops; r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1); L(n.outputs[0], r.inputs[0]); p = nt.nodes['Principled BSDF']; L(r.outputs[0], p.inputs['Base Color']); p.inputs['Specular IOR Level'].default_value = 0
    if bump: bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = bump; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    return m
def box(x, y, w, h, z0, z1, m, rot=0, bev=.0):
    V = [(sx*w/2, sy*h/2, z) for z in (z0, z1) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]; c, s_ = math.cos(rot), math.sin(rot); V = [(x+a*c-b*s_, y+a*s_+b*c, z) for a, b, z in V]
    o = mesh_obj('b', V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], [m], smooth=False)
    if bev: d = o.modifiers.new('b', 'BEVEL'); d.width = bev; d.segments = 2
    return o
def poly(pts, z0, z1, m): return prism('p', pts, 'z', z0, z1, m)
def arch(x, y, w, h, n=14): r = w/2; return [(x-r, y), (x+r, y)]+[(x+r*math.cos(a), y+h-r+r*math.sin(a)) for a in np.linspace(0, math.pi, n)]
def txt(t, x, y, size, m, z=.02, align='CENTER', bold=.0, sx=1., shear=0.):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.offset = bold; c.shear = shear; c.materials.append(m); o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.scale = (sx, 1, 1); return o

if 'village' in ONLY:
    s = setup(); r = np.random.default_rng(4)
    st = nmat('stucco', (.60, .575, .53), (.76, .74, .70), 1.3, 10, .4, (.36, .6), .012); stain = nmat('stain', (.50, .46, .40), (.68, .65, .60), 2.2, 9, .8, (.35, .62), .01, (1.6, .35, 1)); stone = nmat('st', (.40, .36, .30), (.56, .52, .45), 5, 6, .2, bump=.02); wood = nmat('wood', (.13, .07, .035), (.24, .14, .07), 6, 5, .3, stretch=(3, .4, 1)); iron = mat('iron', (.02, .02, .02), rough=1); glass = mat('glass', (.035, .045, .055), rough=1); frame = mat('frame', (.66, .63, .56), rough=1); curt = nmat('curt', (.34, .30, .24), (.52, .47, .40), 9, 2, stretch=(4, .1, 1)); pot = mat('pot', (.42, .16, .08), rough=1)
    SHC = {'green': nmat('sg', (.045, .115, .07), (.075, .17, .10), 8), 'blue': nmat('sb', (.07, .16, .24), (.11, .23, .32), 8), 'brown': nmat('sbr', (.13, .065, .035), (.20, .11, .06), 8), 'red': nmat('sr', (.24, .055, .035), (.32, .09, .06), 8), 'grey': nmat('sgy', (.26, .28, .27), (.36, .38, .36), 8)}; leaf = nmat('leaf', (.04, .09, .02), (.10, .17, .05), 20); flo = mat('flo', (.55, .05, .12), rough=1); LIT = []
    box(6, 6, 16, 16, -.3, 0, st)
    def cell(i): return (i % 4)*3+1.5, 9-(i//4)*3
    def pane(x, y, w, h, lit, a=False):
        m = glass
        if lit: m = mat(f'lit{len(LIT)}', (.30, .22, .13), rough=1); LIT.append((m, lit))
        (poly(arch(x, y, w, h), .012, .060, m) if a else box(x, y+h/2, w, h, .012, .060, m))
        box(x, y+h/2, .045, h, .060, .078, frame); [box(x, y+h*k, w, .035, .060, .075, frame) for k in ((.36, .68) if h > 1.2 else (.5,))]
        if not lit or r.random() < .6: box(x-w*.33, y+h*.46, w*.30, h*.86, .055, .062, curt); box(x+w*.34, y+h*.46, w*.28, h*.86, .055, .062, curt)
    def shutter(x, y, w, h, c):
        m = SHC[c]; box(x, y+h/2, w, h, .0, .03, m); [box(x+q*(w/2-.03), y+h/2, .06, h, .03, .065, m) for q in (-1, 1)]; [box(x, y+k, w, .06, .03, .065, m) for k in (.03, h/2, h-.03)]
        for k in np.arange(.09, h-.06, .062): box(x, y+k, w-.1, .034, .03, .052, m)
    def win(i, w, h, y0, c, lit, dx=0, mode='open', sur=.09, a=False, sill=True):
        x, y = cell(i); x += dx; y += y0
        if a: poly(arch(x, y-sur, w+2*sur, h+2*sur), 0, .035, stone); poly(arch(x, y, w, h), .03, .037, iron); pane(x, y, w-.04, h-.03, lit, True); return
        box(x, y+h/2, w+2*sur, h+2*sur, 0, .04, stone, bev=.01); box(x, y+h/2, w, h, .03, .042, iron)
        if mode == 'closed': [shutter(x+q*w/4, y, w/2-.01, h, c) for q in (-1, 1)]
        else:
            pane(x, y, w-.05, h-.05, lit)
            if c: k = 1 if mode == 'open' else .55; [shutter(x+q*(w/2+w*k/4+.02) if mode == 'open' else x+q*(w/2-w*k/4), y, w*k/2, h, c) for q in ((-1, 1) if mode == 'open' else (-1,))]
        if sill: box(x, y-.10, w+.34, .09, 0, .16, stone, bev=.015)
    win(0, .95, 1.45, .75, 'green', 0); win(1, .95, 1.45, .75, 'blue', 1.); win(2, 1.0, 1.45, .75, 'brown', 0, mode='closed'); win(3, .8, 1.0, 1.0, None, .8); win(6, .95, 1.45, .75, 'red', .9); win(7, .5, .8, 1.15, None, 0, -.62); win(7, .5, .8, 1.15, 'grey', .5, .66, mode='closed'); win(12, .95, 1.45, .75, 'green', 1., mode='half'); win(5, .95, 1.75, .65, None, .85, a=True)
    x, y = cell(3); box(x, y+.93, 1.1, .16, .04, .24, pot); [box(x+r.uniform(-.5, .5), y+1.03+r.uniform(-.08, .10), .07, .07, .2, .30, flo if r.random() < .5 else leaf, r.uniform(0, 3)) for _ in range(60)]
    win(4, 1.05, 2.15, .32, 'green', 0, sill=False); x, y = cell(4); box(x, y+.22, 2.3, .13, 0, .62, stone); box(x, y+1.22, 2.25, .05, .55, .60, iron); [box(x+k, y+.75, .022, .95, .56, .59, iron) for k in np.linspace(-1.1, 1.1, 19)]
    x, y = cell(8); box(x, y+1.12, 1.35, 2.34, 0, .05, stone, bev=.015); box(x, y+1.05, 1.02, 2.1, .05, .07, wood); box(x, y+1.05, .02, 2.1, .07, .075, iron); [box(x+q*.25, y+k, .34, .72, .07, .095, wood, bev=.02) for q in (-1, 1) for k in (.5, 1.5)]; box(x, y+2.42, 1.7, .10, 0, .35, stone, bev=.02); box(x+.95, y+1.95, .12, .24, 0, .14, iron)
    x, y = cell(9); poly(arch(x, y, 2.5, 2.72), 0, .05, stone); poly(arch(x, y, 2.16, 2.52), .05, .055, iron); pane(x, y+.05, 2.1, 2.40, 1., True); box(x, y+2.0, 2.16, .06, .05, .09, wood); [box(x+q*.7, y+.95, .05, 1.9, .05, .09, wood) for q in (-1, 1)]; box(x, y+.30, 2.1, .6, .05, .075, wood)
    x, y = cell(11); box(x, y+1.5, 2.9, 2.9, 0, .002, stain); tube('pipe', [(x+1.1, y, .05), (x+1.1, y+3, .05)], .05, SHC['grey'])
    x, y = cell(13); a = np.linspace(0, 2*np.pi, 48, endpoint=False); poly([(x+1.15*math.cos(k), y+1.5+1.15*math.sin(k)) for k in a], 0, .05, stone); poly([(x+.98*math.cos(k), y+1.5+.98*math.sin(k)) for k in a], .05, .06, mat('dial', (.78, .74, .62), rough=1)); LIT.append((bpy.data.materials['dial'], .45)); [box(x+.80*math.cos(k), y+1.5+.80*math.sin(k), .2, .05, .06, .07, iron, k) for k in a[::4]]; box(x+.2, y+1.62, .5, .06, .07, .08, iron, .5); box(x-.12, y+1.8, .72, .045, .07, .08, iron, 1.95)
    x, y = cell(14); poly(arch(x, y+.1, 1.75, 2.75), 0, .06, stone); poly(arch(x, y+.2, 1.4, 2.5), .06, .066, mat('void', (.012, .011, .010), rough=1)); bronze = nmat('bronze', (.10, .075, .035), (.17, .13, .06), 9); poly([(x-.42, y+.95), (x+.42, y+.95), (x+.27, y+1.25), (x+.22, y+1.7), (x+.12, y+1.85), (x-.12, y+1.85), (x-.22, y+1.7), (x-.27, y+1.25)], .066, .2, bronze); box(x, y+1.93, 1.4, .13, .066, .16, wood)
    x, y = cell(15); poly(arch(x, y, 2.3, 2.9), 0, .10, stone); poly(arch(x, y, 1.7, 2.6), .1, .105, iron); poly(arch(x, y, 1.62, 2.55), .1, .12, wood); box(x, y+1.27, .03, 2.5, .12, .13, iron); [box(x+q*.4, y+k, .55, .55, .12, .15, wood, bev=.03) for q in (-1, 1) for k in (.45, 1.15)]
    s.render.image_settings.color_mode = 'RGB'; rend(s, 'village', 0, 0, 12, 12, 1024, 96)
    for m in bpy.data.materials: 
        if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes: p = m.node_tree.nodes['Principled BSDF']; [m.node_tree.links.remove(l) for l in list(p.inputs['Base Color'].links)]; p.inputs['Base Color'].default_value = (0, 0, 0, 1); p.inputs['Specular IOR Level'].default_value = 0
    for m, k in LIT: p = m.node_tree.nodes['Principled BSDF']; p.inputs['Emission Color'].default_value = (1, .56, .22, 1); p.inputs['Emission Strength'].default_value = k*.9
    rend(s, 'village_e', 0, 0, 12, 12, 512, 24, 0)
def periodic(r, n, m): return r.random((n, m))
if 'roof' in ONLY:                                        # 3 x 3 m of barrel tiles, seamless
    s = setup(); r = np.random.default_rng(2); nx, ny = 14, 9; dx, dy = 3/nx, 3/ny; pal = [nmat(f't{i}', tuple(np.array(c)*.8), c, 9, 6) for i, c in enumerate([(.42,.17,.085),(.50,.22,.115),(.36,.135,.07),(.55,.29,.17),(.45,.20,.10),(.31,.13,.08)])]; tid = r.integers(0, 6, (nx, ny)); jit = r.normal(0, .012, (nx, ny, 2)); box(1.5, 1.5, 9, 9, -.2, -.04, mat('d', (.09, .045, .03), rough=1))
    for i in range(-1, nx+1):
        for j in range(-1, ny+2):
            a, b = i % nx, j % ny; V = []; F = []; x = (i+.5)*dx+jit[a, b, 0]; y = j*dy+jit[a, b, 1]
            for t, zz, rr in ((0, .055, dx*.46), (1.12, .0, dx*.40)):
                for k in np.linspace(0, math.pi, 9): V.append((x+rr*math.cos(k), y+dy*t, zz+rr*.8*math.sin(k)-.03))
            F = [(k, k+9, k+10, k+1) for k in range(8)]; o = mesh_obj('t', V, F, [pal[tid[a, b]]]); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .018
    rend(s, 'roof', 0, 0, 3, 3, 512, 64)
if 'stone' in ONLY:                                       # 3 x 3 m rubble masonry, seamless
    s = setup(); r = np.random.default_rng(3); box(1.5, 1.5, 9, 9, -.2, 0, mat('mortar', (.24, .21, .17), rough=1)); pal = [nmat(f's{i}', tuple(np.array(c)*.72), c, 7, 9, .3, bump=.03) for i, c in enumerate([(.46,.40,.31),(.52,.46,.37),(.40,.35,.28),(.56,.48,.36),(.44,.40,.35),(.36,.30,.23)])]; y = 0
    hs = np.array([.30, .22, .34, .26, .19, .31, .24, .36, .21, .30, .27]); hs = hs/hs.sum()*3
    for h in hs:
        w = r.uniform(.26, .72, 7); w = w/w.sum()*3; x = r.uniform(0, 1)
        for ww in w:
            m = pal[r.integers(6)]; z = r.uniform(.05, .12); k = 7; P_ = [(np.sign(math.cos(a))*abs(math.cos(a))**.38*(ww/2-.018), np.sign(math.sin(a))*abs(math.sin(a))**.38*(h/2-.016)) for a in np.linspace(0, 2*math.pi, 20, endpoint=False)]; P_ = [(a+r.normal(0, .006), b+r.normal(0, .006)) for a, b in P_]
            for ox in (-3, 0, 3):
                for oy in (-3, 0, 3):
                    cx, cy = x+ww/2+ox, y+h/2+oy
                    if -1 < cx < 4 and -1 < cy < 4: o = poly([(cx+a, cy+b) for a, b in P_], -.02, z, m); d = o.modifiers.new('b', 'BEVEL'); d.width = .03; d.segments = 3; d.limit_method = 'ANGLE'
            x += ww
        y += h
    rend(s, 'stone', 0, 0, 3, 3, 512, 64)
if 'rockt' in ONLY:                                       # limestone, displaced plane, made seamless by cross-fading
    s = setup(); bpy.ops.mesh.primitive_grid_add(x_subdivisions=500, y_subdivisions=500, size=6, location=(1.5, 1.5, 0)); o = bpy.context.object
    m = nmat('r', (.17, .145, .118), (.50, .45, .375), 3.2, 14, .15, (.34, .66), .35)
    nt = m.node_tree; v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 1.7; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 2.3, 1); g = nt.nodes.new('ShaderNodeNewGeometry'); wn = nt.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 2.5; wn.inputs['Detail'].default_value = 6; ad = nt.nodes.new('ShaderNodeMixRGB'); ad.blend_type = 'ADD'; ad.inputs[0].default_value = .55; nt.links.new(g.outputs['Position'], wn.inputs['Vector']); nt.links.new(g.outputs['Position'], ad.inputs[1]); nt.links.new(wn.outputs[1], ad.inputs[2]); nt.links.new(ad.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], v.inputs['Vector']); cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs[2].default_value = .055; cr.inputs[3].default_value = .32; nt.links.new(v.outputs[0], cr.inputs[0]); mu = nt.nodes.new('ShaderNodeMixRGB'); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; p = nt.nodes['Principled BSDF']; nt.links.new(p.inputs['Base Color'].links[0].from_socket, mu.inputs[1]); nt.links.new(cr.outputs[0], mu.inputs[2]); nt.links.new(mu.outputs[0], p.inputs['Base Color']); b2 = nt.nodes.new('ShaderNodeBump'); b2.inputs['Distance'].default_value = .12; nt.links.new(cr.outputs[0], b2.inputs['Height']); nt.links.new(p.inputs['Normal'].links[0].from_socket, b2.inputs['Normal']); nt.links.new(b2.outputs[0], p.inputs['Normal']); o.data.materials.append(m)
    for sc, st, ty in ((.9, .35, 'VORONOI'), (.35, .14, 'VORONOI'), (.25, .10, 'CLOUDS')):
        t = bpy.data.textures.new('t', ty); t.noise_scale = sc; d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = st; d.texture_coords = 'GLOBAL'
    rend(s, 'rockt', -.75, -.75, 4.5, 4.5, 768, 64); from PIL import Image
    a = np.asarray(Image.open(TEX+'/rockt.png').convert('RGB'), float)
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0); n = 512; k = 256; w = np.linspace(0, 1, k)[:, None, None]; w = w*w*(3-2*w); b = a[:n].copy(); b[:k] = b[:k]*w+a[n:n+k]*(1-w); a = np.moveaxis(b, 0, ax)
    Image.fromarray(a.astype(np.uint8)).save(TEX+'/rockt.png')
if 'signs' in ONLY:                                       # flat emission atlas 1024 x 1024 (16 x 16 units)
    s = setup(); em = lambda n, c: mat(n, (0, 0, 0), rough=1, emit=c, estr=1.); W_, R_, K_, N_, Y_, B_, G_, O_ = [em(*q) for q in (('w', (.80,.79,.76)), ('r', (.50,.018,.014)), ('k', (.012,.013,.016)), ('n', (.010,.035,.11)), ('y', (.72,.42,.02)), ('b', (.015,.16,.36)), ('g', (.012,.13,.10)), ('o', (.68,.16,.012)))]
    q = lambda x, y, w, h, m, z=0.: box(x+w/2, y+h/2, w, h, z, z+.002, m)
    for k, sg in enumerate((1, -1)):                      # chevrons: cells (0,12) left, (4,12) right
        x = k*4; q(x, 12, 4, 4, R_)
        for j in (-.95, .95): c = x+2+j; poly([(c+sg*(-.85), 14), (c+sg*.15, 12.35), (c+sg*.95, 12.35), (c+sg*(-.05), 14), (c+sg*.95, 15.65), (c+sg*.15, 15.65)], .003, .004, W_)
    for k, t in enumerate(('100', '50')): x = 8+k*4; q(x, 12, 4, 4, W_); q(x+.2, 12.2, 3.6, 3.6, K_, .003); q(x+.32, 12.32, 3.36, 3.36, W_, .006); txt(t, x+2, 14, 1.9 if k == 0 else 2.3, K_, .02, bold=.045)
    def banner(y, x, w, bg, fg, t, sub, deco, size=1.05): q(x, y, w, 2, bg); txt(t, x+w*.58, y+1.1, size, fg, .02, bold=.03, shear=.18); txt(sub, x+w*.58, y+.38, .30, fg, .02, bold=.004); deco(x+1.15, y+1, fg)
    def star(x, y, m): poly([(x+(.7 if i % 2 else .28)*math.cos(i*math.pi/6), y+(.7 if i % 2 else .28)*math.sin(i*math.pi/6)) for i in range(12)], .01, .012, m)
    def wave(x, y, m): [tube('w', [(x-.7+i*.1, y-.35+j*.35+.13*math.sin(i*.9), .01) for i in range(15)], .06, m, 4) for j in range(3)]
    def bolt(x, y, m): poly([(x-.1, y+.75), (x+.45, y+.75), (x+.1, y+.15), (x+.5, y+.15), (x-.35, y-.8), (x-.05, y-.1), (x-.45, y-.1)], .01, .012, m)
    def ring(x, y, m): tube('w', [(x+.55*math.cos(a), y+.55*math.sin(a), .01) for a in np.linspace(0, 6.283, 28, endpoint=False)], .14, m, 4, True)
    banner(10, 0, 8, N_, W_, 'MAREZZA', 'MARINE  &  YACHT  WORKS', wave); banner(10, 8, 8, Y_, K_, 'VOLTARA', 'HIGH  VOLTAGE  RACING', bolt); banner(8, 0, 8, W_, R_, 'KORDEO', 'PERFORMANCE  TYRES', ring); banner(8, 8, 8, G_, W_, 'SOLVANE', 'SUN  CARE  SINCE  1962', star)
    q(0, 5.6, 16, 2.4, K_); txt('COSTA SERENA', 8, 6.85, 1.75, W_, .02, bold=.05, sx=1.12); q(0, 5.6, 16, .16, R_, .003); q(0, 7.84, 16, .16, R_, .003)
    for i in range(32):
        for j in range(3): q(i*.5, 4+j*.5, .5, .5, W_ if (i+j) % 2 else K_)
    banner(2, 0, 8, O_, W_, 'AURELIO', 'ESPRESSO  BAR', star); banner(2, 8, 8, B_, W_, 'NORDVIK', 'AERO  COMPONENTS', bolt); q(0, 0, 8, 2, R_); txt('START', 4, 1, 1.5, W_, .02, bold=.05, sx=1.15); q(8, 0, 8, 2, N_); txt('CURVA DEL FARO', 12, 1, .8, W_, .02, bold=.015)
    rend(s, 'signs', 0, 0, 16, 16, 1024, 16, 0)
