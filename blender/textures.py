"""Seamless PBR textures authored as Blender shader nodes (4D noise on a torus => tileable) and rendered with Cycles.
Each writes <name>_c (sRGB colour) and <name>_n (normal.xy, roughness, ao/height)."""
from common import *
from PIL import Image
RES = int(os.environ.get('RES', 1024)); OUT = os.environ.get('TEXOUT', os.path.join(ROOT, 'public', 'assets')); os.makedirs(OUT, exist_ok=True)
reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 4; s.cycles.use_denoising = False; s.cycles.pixel_filter_type = 'BOX'
s.render.resolution_x = s.render.resolution_y = RES; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'
bpy.ops.mesh.primitive_plane_add(size=1); PL = bpy.context.object
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); co.location = (0, 0, 1); c.type = 'ORTHO'; c.ortho_scale = 1; s.camera = co

class G:
    def __init__(g):
        g.m = bpy.data.materials.new('t'); g.m.use_nodes = True; g.t = g.m.node_tree; g.t.nodes.clear()
        g.out = g.n('ShaderNodeOutputMaterial'); g.e = g.n('ShaderNodeEmission'); g.t.links.new(g.e.outputs[0], g.out.inputs[0])
        g.uv = g.n('ShaderNodeSeparateXYZ'); tc = g.n('ShaderNodeTexCoord'); g.t.links.new(tc.outputs['UV'], g.uv.inputs[0])
        a = g.mul(g.uv.outputs[0], 2*math.pi); b = g.mul(g.uv.outputs[1], 2*math.pi)
        g.cx, g.sx, g.cy, g.sy = g.op('COSINE', a), g.op('SINE', a), g.op('COSINE', b), g.op('SINE', b)
    def n(g, k): return g.t.nodes.new(k)
    def set(g, i, v):
        if isinstance(v, (int, float)): i.default_value = v
        elif isinstance(v, tuple): i.default_value = v if len(v) == len(i.default_value) else (*v, 1)
        else: g.t.links.new(v, i)
    def op(g, o, *a):
        n = g.n('ShaderNodeMath'); n.operation = o
        for i, v in enumerate(a): g.set(n.inputs[i], v)
        return n.outputs[0]
    def add(g, a, b): return g.op('ADD', a, b)
    def sub(g, a, b): return g.op('SUBTRACT', a, b)
    def mul(g, a, b): return g.op('MULTIPLY', a, b)
    def coord(g, f, seed, fy=None):                 # f = features per tile
        r = f/(2*math.pi); ry = (fy or f)/(2*math.pi); v = g.n('ShaderNodeCombineXYZ')
        g.set(v.inputs[0], g.add(g.mul(g.cx, r), seed)); g.set(v.inputs[1], g.mul(g.sx, r)); g.set(v.inputs[2], g.mul(g.cy, ry)); return v.outputs[0], g.add(g.mul(g.sy, ry), seed*1.7)
    def noise(g, f, seed=0., detail=4, rough=.5, dist=0., fy=None):
        v, w = g.coord(f, seed, fy); n = g.n('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
        g.set(n.inputs['Vector'], v); g.set(n.inputs['W'], w); return n.outputs[0]
    def vor(g, f, seed=0., feat='F1', out=0):
        v, w = g.coord(f, seed); n = g.n('ShaderNodeTexVoronoi'); n.voronoi_dimensions = '4D'; n.feature = feat; n.inputs['Scale'].default_value = 1
        g.set(n.inputs['Vector'], v); g.set(n.inputs['W'], w); return n.outputs[out]
    def map(g, x, a, b, c=0., d=1.):
        n = g.n('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((x, a, b, c, d)): g.set(n.inputs[i], v)
        return n.outputs[0]
    def ramp(g, x, stops):
        n = g.n('ShaderNodeValToRGB'); r = n.color_ramp
        while len(r.elements) < len(stops): r.elements.new(.5)
        for e, (p, col) in zip(r.elements, stops): e.position = p; e.color = (*col, 1)
        g.set(n.inputs[0], x); return n.outputs[0]
    def mix(g, f, a, b, mode='MIX'):
        n = g.n('ShaderNodeMixRGB'); n.blend_type = mode; g.set(n.inputs[0], f); g.set(n.inputs[1], a); g.set(n.inputs[2], b); return n.outputs[0]
    def render(g, sock):
        for l in list(g.e.inputs[0].links): g.t.links.remove(l)
        g.t.links.new(sock, g.e.inputs[0]); PL.data.materials.clear(); PL.data.materials.append(g.m)
        s.render.filepath = RAW+'/_t.exr'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(RAW+'/_t.exr', check_existing=False); a = np.empty(RES*RES*im.channels, np.float32); im.pixels.foreach_get(a); ch = im.channels; bpy.data.images.remove(im)
        return a.reshape(RES, RES, ch)[::-1, :, :3].copy()

srgb = lambda x: np.where(x <= .0031308, x*12.92, 1.055*np.clip(x, 0, None)**(1/2.4)-.055)
def save(name, col, h, rough, depth, q=88):
    """depth: metres of relief relative to tile size"""
    H = h.mean(-1) if h.ndim == 3 else h; k = depth*RES
    dx = (np.roll(H, -1, 1)-np.roll(H, 1, 1))*.5*k; dy = (np.roll(H, -1, 0)-np.roll(H, 1, 0))*.5*k     # image y points down
    n = np.stack([-dx, dy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    from scipy.ndimage import gaussian_filter
    ao = np.clip(1-np.maximum(0, gaussian_filter(H, 6, mode='wrap')-H)*3.2, .25, 1)
    R = rough.mean(-1) if getattr(rough, 'ndim', 0) == 3 else np.full_like(H, rough)
    Image.fromarray((np.clip(srgb(col*(.55+.45*ao[..., None])), 0, 1)*255+.5).astype(np.uint8)).save(f'{OUT}/{name}_c.webp', quality=q, method=6)
    N = np.stack([n[..., 0]*.5+.5, n[..., 1]*.5+.5, np.clip(R, 0, 1)], -1)
    Image.fromarray((np.clip(N, 0, 1)*255+.5).astype(np.uint8)).save(f'{OUT}/{name}_n.webp', quality=92, method=6)
    print(name, 'ok', flush=True)
def grey(g, x): n = g.n('ShaderNodeCombineXYZ'); [g.set(i, x) for i in n.inputs]; return n.outputs[0]

def asphalt():                                       # tile = 4 m
    g = G(); f1 = g.vor(150, 1); col = g.vor(150, 1, out=1); f2 = g.vor(330, 5)
    st = g.map(f1, .75, .25); fine = g.map(f2, .8, .2); big = g.noise(5, 3, 5, .6); mid = g.noise(22, 9, 4)
    crk = g.map(g.vor(5, 12, 'DISTANCE_TO_EDGE'), .0, .012, 0., 1.); crk = g.op('MAXIMUM', crk, g.map(g.noise(4, 77, 3), .42, .36))
    h = g.mul(g.add(g.mul(st, .7), g.add(g.mul(fine, .22), g.mul(mid, .5))), g.add(.35, g.mul(crk, .65)))
    sep = g.n('ShaderNodeSeparateXYZ'); g.t.links.new(col, sep.inputs[0])
    tone = g.add(g.mul(sep.outputs[0], .5), g.mul(st, .3)); c = g.ramp(tone, [(0, (.018, .018, .020)), (.45, (.045, .044, .044)), (.72, (.085, .081, .076)), (1, (.19, .175, .16))])
    c = g.mix(1., c, g.ramp(big, [(.3, (.72, .72, .74)), (.7, (1.18, 1.14, 1.08))]), 'MULTIPLY'); c = g.mix(1., c, grey(g, g.add(.35, g.mul(crk, .65))), 'MULTIPLY')
    r = g.add(.74, g.mul(g.sub(mid, .5), .35)); save('asphalt', g.render(c), g.render(grey(g, h)), g.render(grey(g, r)), .0035)
def rock():                                          # tile = 14 m
    g = G(); warp = g.noise(4, 2, 6, .6, .8); lay = g.noise(3, 21, 8, .62, 1.6, fy=13); fine = g.noise(60, 6, 8, .68); mid = g.noise(12, 17, 7, .66, 1.1)
    ridge = lambda f, sd, w, fy=None: g.map(g.op('ABSOLUTE', g.sub(g.noise(f, sd, 5, .58, .7, fy), .5)), 0., w)          # eroded fissures
    cr = ridge(5, 41, .045, 9); cr2 = ridge(13, 55, .05); bk = ridge(3, 63, .03, 14)
    h = g.add(g.add(g.mul(lay, .8), g.add(g.mul(warp, .6), g.mul(mid, .55))), g.add(g.add(g.mul(cr, .16), g.add(g.mul(cr2, .07), g.mul(bk, .16))), g.mul(fine, .22)))
    c = g.ramp(g.add(g.mul(lay, .45), g.add(g.mul(mid, .3), g.mul(fine, .25))), [(.34, (.095, .075, .058)), (.46, (.21, .165, .122)), (.55, (.33, .27, .205)), (.68, (.48, .41, .33))])
    c = g.mix(g.map(warp, .50, .68, 0., .6), c, (.17, .16, .155)); c = g.mix(g.map(g.noise(9, 31, 6, .7), .55, .70, 0., .55), c, (.34, .19, .095)); c = g.mix(1., c, grey(g, g.add(.5, g.add(g.mul(cr, .25), g.mul(bk, .25)))), 'MULTIPLY')
    save('rock', g.render(c), g.render(grey(g, h)), g.render(grey(g, g.add(.78, g.mul(fine, .2)))), .05)
def grass():                                         # dry coastal ground: tile = 6 m
    g = G(); a = g.noise(95, 2, 6, .75, 1.6); b = g.noise(210, 7, 4, .7, 2.5, fy=120); p = g.noise(6, 4, 6, .6); q = g.noise(14, 14, 5, .6); st = g.map(g.vor(46, 3), .30, .12)
    dirt = g.map(q, .53, .63); st = g.mul(st, dirt)
    h = g.add(g.add(g.mul(a, .8), g.mul(b, .6)), g.add(g.mul(st, .5), g.mul(p, .3)))
    gr = g.ramp(g.add(g.mul(a, .5), g.mul(b, .5)), [(.33, (.020, .026, .010)), (.47, (.085, .092, .030)), (.60, (.21, .185, .070)), (.75, (.36, .30, .14))])
    gr = g.mix(g.map(p, .42, .62, 0., .6), gr, g.ramp(b, [(.3, (.026, .045, .012)), (.7, (.14, .17, .05))]))
    dt = g.ramp(a, [(.3, (.10, .072, .045)), (.7, (.30, .225, .15))]); c = g.mix(g.mul(dirt, .85), gr, dt); c = g.mix(st, c, (.30, .27, .23))
    save('ground', g.render(c), g.render(grey(g, h)), .92, .028)
def sand():                                          # gravel verge / beach: tile = 3 m
    g = G(); v = g.vor(70, 2); vc = g.vor(70, 2, out=1); v2 = g.vor(170, 9); n = g.noise(7, 5, 6, .6); st = g.map(v, .5, .1); f = g.map(v2, .7, .2); sep = g.n('ShaderNodeSeparateXYZ'); g.t.links.new(vc, sep.inputs[0])
    keep = g.map(sep.outputs[1], .45, .55); st = g.mul(st, keep)
    c = g.ramp(g.add(g.mul(f, .5), g.mul(n, .5)), [(.2, (.13, .10, .070)), (.6, (.30, .24, .175)), (.9, (.44, .37, .28))]); c = g.mix(st, c, g.ramp(sep.outputs[0], [(0, (.11, .10, .09)), (1, (.46, .42, .36))]))
    save('gravel', g.render(c), g.render(grey(g, g.add(g.mul(st, .7), g.add(g.mul(f, .25), g.mul(n, .3))))), .88, .012)
def concrete():                                      # tile = 4 m
    g = G(); a = g.noise(5, 3, 8, .62); b = g.noise(70, 6, 5, .6); pit = g.map(g.vor(38, 2), .13, .06); pit = g.mul(pit, g.map(g.noise(9, 40, 3), .5, .6)); streak = g.noise(26, 8, 5, .6, .4, fy=2)
    c = g.ramp(a, [(.3, (.21, .20, .185)), (.5, (.33, .315, .29)), (.7, (.43, .41, .38))]); c = g.mix(g.map(streak, .5, .72, 0., .55), c, (.10, .092, .08)); c = g.mix(pit, c, (.09, .085, .08)); c = g.mix(.25, c, grey(g, b), 'OVERLAY')
    save('concrete', g.render(c), g.render(grey(g, g.sub(g.add(g.mul(a, .5), g.mul(b, .16)), g.mul(pit, .5)))), g.render(grey(g, g.add(.66, g.mul(a, .3)))), .009)
def water():                                         # height only: wind ripples
    g = G(); h = g.add(g.add(g.mul(g.noise(7, 2, 6, .55, .8, fy=11), 1.), g.mul(g.noise(26, 8, 5, .6, .9, fy=38), .35)), 0.)
    save('water', np.zeros((RES, RES, 3)), g.render(grey(g, h)), .05, .05)
    os.remove(f'{OUT}/water_c.webp')
for f in (asphalt, rock, grass, sand, concrete, water):
    if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
