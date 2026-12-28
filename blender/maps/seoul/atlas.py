"""Seoul textures. Facades, shop fronts and hanok parts are built as relief geometry and rendered straight down with Cycles (colour x AO, emission,
normal, roughness); signs are lettered with PIL. Output: out/seoul/tex/*.png. ONLY=facade,street,hanok,paving"""
from common import *
from amap import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True); ONLY = os.environ.get('ONLY', 'facade,street,hanok,paving,far').split(',')
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'; LAT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float)/12.92, ((np.asarray(c, float)+.055)/1.055)**2.4); srgb = lambda x: np.where(x <= .0031308, x*12.92, 1.055*np.clip(x, 0, None)**(1/2.4)-.055)
class Rel:
    """relief of boxes: centre-free corners x0, y0, x1, y1, top z; colour, emission, roughness, pane tilt"""
    def __init__(s): s.B = []; s.C = []; s.E = []; s.R = []; s.T = []
    def b(s, x0, y0, x1, y1, z, c, e=(0, 0, 0), r=.8, t=(0, 0), zb=-1.2): s.B.append((x0, y0, x1, y1, zb, z)); s.C.append(c); s.E.append(e); s.R.append(r); s.T.append(t)
    def mesh(s):
        _, k = np.unique(np.array(s.B).round(4), axis=0, return_index=True); k = np.sort(k); s.C, s.E, s.R, s.T = [[a[i] for i in k] for a in (s.C, s.E, s.R, s.T)]; B = np.array(s.B)[k]; n = len(B);      # equal boxes would fight
        q = np.array([[0,1,4],[2,1,4],[2,3,4],[0,3,4],[0,1,5],[2,1,5],[2,3,5],[0,3,5]]); V = B[:, q].reshape(-1, 3); f = np.array([[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]); F = (np.arange(n)[:, None, None]*8+f).reshape(-1, 4)
        me = bpy.data.meshes.new('r'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32)*4)
        def at(k, a, t): d = me.attributes.new(k, t, 'FACE'); d.data.foreach_set('color' if 'COLOR' in t else 'vector', np.asarray(a, np.float32).ravel())
        top = np.tile([1, 0, 0, 0, 0], n); C = np.repeat(np.array(s.C, float), 5, 0); E_ = np.repeat(np.array(s.E, float), 5, 0)*top[:, None]; R = np.repeat(np.array(s.R, float), 5)[:, None]*[1, 1, 1]; T = np.zeros((5*n, 3)); T[:, :2] = np.repeat(np.array(s.T, float), 5, 0)*top[:, None]
        one = np.ones((5*n, 1)); at('col', np.c_[C, one], 'FLOAT_COLOR'); at('emi', np.c_[E_, one], 'FLOAT_COLOR'); at('rgh', np.c_[R, one], 'FLOAT_COLOR'); at('tilt', T, 'FLOAT_VECTOR'); me.update(); me.validate(); o = bpy.data.objects.new('r', me); bpy.context.collection.objects.link(o); s.o = o; print('boxes', n); return o
def scene():
    reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.max_bounces = 3; s.cycles.use_denoising = False; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); return s
def rend(s, rel, mode, W, H, px, spp):
    m = bpy.data.materials.new(mode); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; out = N('ShaderNodeOutputMaterial'); a = N('ShaderNodeAttribute'); s.world.node_tree.nodes['Background'].inputs[1].default_value = 1.12 if mode == 'col' else 0
    if mode == 'col': a.attribute_name = 'col'; d = N('ShaderNodeBsdfDiffuse'); L(a.outputs['Color'], d.inputs[0]); L(d.outputs[0], out.inputs[0])
    elif mode == 'nrm': a.attribute_name = 'tilt'; g = N('ShaderNodeNewGeometry'); v = N('ShaderNodeVectorMath'); v.operation = 'ADD'; L(g.outputs['Normal'], v.inputs[0]); L(a.outputs['Vector'], v.inputs[1]); w = N('ShaderNodeVectorMath'); w.operation = 'MULTIPLY_ADD'; w.inputs[1].default_value = w.inputs[2].default_value = (.5,)*3; L(v.outputs[0], w.inputs[0]); e = N('ShaderNodeEmission'); L(w.outputs[0], e.inputs[0]); L(e.outputs[0], out.inputs[0])
    else: a.attribute_name = mode; e = N('ShaderNodeEmission'); L(a.outputs['Color'], e.inputs[0]); L(e.outputs[0], out.inputs[0])
    rel.o.data.materials.clear(); rel.o.data.materials.append(m); c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; c.type = 'ORTHO'; c.ortho_scale = max(W, H); o.location = (W/2, H/2, 40); s.render.resolution_x = px; s.render.resolution_y = round(px*H/W); s.cycles.samples = spp
    f = f'{RAW}/_a{os.getpid()}.exr'; s.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f, check_existing=False); A = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(A); A = A.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy(); bpy.data.images.remove(im); os.remove(f); bpy.data.objects.remove(o); return A
def save(a, name, size=None):
    im = Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8)); im = im.resize(size, Image.LANCZOS) if size else im; im.save(f'{TEX}/{name}.png'); return im
def grime(shape, seed, amp=.16):                          # soft stains and rain streaks
    r = np.random.default_rng(seed); g = 0
    for fx, fy, k in ((6, 6, .4), (24, 14, .3), (90, 90, .15), (200, 9, .5)): g = g+k*np.asarray(Image.fromarray(r.random((fy, fx)).astype(np.float32)).resize((shape[1], shape[0]), Image.BICUBIC))
    g = (g-g.mean())/g.std(); return (1+amp*.5*g)[..., None]
def font(px, f=FONT): return ImageFont.truetype(f, int(px))
def text(im, box, t, col, px=None, bold=.03, vert=False, f=FONT, ls=1.0, align='c'):
    """fit a string (or a vertical one) into the pixel box"""
    x0, y0, x1, y1 = box; w, h = x1-x0, y1-y0; d = ImageDraw.Draw(im)
    if vert:
        t = t.replace(' ', ''); p = min(px or 1e9, w*.98, h/(len(t)*ls)); F = font(p, f); y = y0+(h-p*ls*len(t))/2
        for c in t: b = F.getbbox(c); d.text((x0+w/2-(b[0]+b[2])/2, y+p*ls/2-(b[1]+b[3])/2), c, font=F, fill=col, stroke_width=round(p*bold), stroke_fill=col); y += p*ls
        return
    p = px or h; F = font(p, f); b = F.getbbox(t); k = min(1, w/max(b[2]-b[0]+p*bold*2, 1), h/max((b[3]-b[1]), 1)); F = font(p*k, f); b = F.getbbox(t); x = x0-b[0] if align == 'l' else x0+w/2-(b[0]+b[2])/2; d.text((x, y0+h/2-(b[1]+b[3])/2), t, font=F, fill=col, stroke_width=round(p*k*bold), stroke_fill=col)
WARM, COOL, NEUT = np.array([1., .66, .34]), np.array([.72, .88, 1.]), np.array([1., .86, .66])
# ================================================================== facades
if 'facade' in ONLY:
    s = scene(); r = np.random.default_rng(12); A = Rel(); u = r.uniform
    def pane(x0, y0, x1, y1, z, lit, tone, glass=(.028, .042, .058), k=1., blind=.35, tl=.035, office=False):
        t = tuple(r.normal(0, tl, 2))
        if not lit: A.b(x0, y0, x1, y1, z, np.array(glass)*u(.7, 1.4), np.array(glass)*.02, .1, t); return
        q = k*u(.45, 1.); h = y1-y0; A.b(x0, y0, x1, y1, z, (.25, .22, .18), tone*q*.55, .15, t)
        if office:                                        # ceiling luminaires, partition, desks
            A.b(x0, y1-h*.20, x1, y1-h*.02, z+.002, (.4,)*3, tone*q*.8, .15, t); [A.b(x, y1-h*.13, x+(x1-x0)*.22, y1-h*.08, z+.004, (.8,)*3, tone*q*1.7, .15, t) for x in np.arange(x0+.05, x1-.1, (x1-x0)*.5)]; A.b(x0, y0, x1, y0+h*u(.12, .3), z+.003, (.08,)*3, tone*q*.16, .15, t)
        else:
            A.b(x0, y0+h*.55, x1, y1, z+.002, (.3,)*3, tone*q*.75, .15, t)
            if r.random() < .5: w = (x1-x0)*u(.18, .42); a = r.random() < .5; A.b(x0 if a else x1-w, y0, x0+w if a else x1, y1, z+.004, (.45, .4, .33), tone*q*.38, .5, t)
        if r.random() < blind: A.b(x0, y1-h*u(.2, .75), x1, y1, z+.006, (.42, .40, .36), tone*q*.42, .6, t)
    # curtain walls ------------------------------------------------
    y0, H_, nf, fh = FAC['glass']
    for v in range(4):
        X = v*16; st_ = v//2; gl = [(.022, .045, .070), (.050, .046, .040)][st_]; fr = [(.36, .39, .42), (.10, .095, .09)][st_]; A.b(X, y0, X+16, y0+H_, 0, fr, r=.4)
        for f in range(nf):
            y = y0+f*fh; tone = COOL*.55+NEUT*.45 if r.random() < .5 else NEUT; run = r.random() < .40+.25*(v % 2); z = 0; n = 12 if st_ == 0 else 8; w = 16/n
            for i in range(n):
                if r.random() < .22: run = not run
                x = X+i*w; A.b(x+.04, y+.03, x+w-.04, y+.95, .03, np.array(gl)*1.6, r=.18, t=tuple(r.normal(0, .02, 2))); pane(x+.04, y+1.0, x+w-.04, y+fh-.04, .02, run, tone, gl, 1. if r.random() < .8 else .35, .18, .028, True)
            A.b(X, y-.05, X+16, y+.05, .10+.10*st_, fr, r=.35); A.b(X, y+.94, X+16, y+1.0, .07, fr, r=.35)
        for i in range((12 if st_ == 0 else 8)+1): x = X+i*16/(12 if st_ == 0 else 8); A.b(max(X, x-.045), y0, min(X+16, x+.045), y0+H_, .13+.12*st_, fr, r=.35)
        if st_: [A.b(X+i*4-.0, y0, X+i*4+.35, y0+H_, .45, (.30, .27, .23), r=.6) for i in range(4)]
    # commercial slabs ---------------------------------------------
    y0, H_, nf, fh = FAC['comm']
    for v in range(4):
        X = v*16; stl = v//2; wall = [(.50, .46, .40), (.115, .118, .125)][stl]; A.b(X, y0, X+16, y0+H_, 0, wall)
        for i in range(16): [A.b(X+i+.015, y0+j*fh/3+.015, X+i+.985, y0+(j+1)*fh/3-.015, .02, np.array(wall)*u(.88, 1.1), r=.7) for j in range(nf*3)]
        for f in range(nf):
            y = y0+f*fh; use = r.random()
            if stl == 0:                                   # ribbon windows between piers
                tone = COOL if use < .45 else NEUT
                for i in range(4):
                    lit = r.random() < .62; A.b(X+i*4+.35, y+.95, X+i*4+3.65, y+3.0, .025, (.07, .07, .075), r=.4)
                    for k in range(3): pane(X+i*4+.42+k*1.07, y+1.02, X+i*4+1.42+k*1.07, y+2.93, .03, lit and r.random() < .92, tone, blind=.4, office=True)
                    A.b(X+i*4+.3, y+.84, X+i*4+3.7, y+.96, .22, (.42, .39, .35)); 
                    if r.random() < .3: a = X+i*4+u(.5, 2.8); A.b(a, y+.12, a+.8, y+.72, .45, (.45, .45, .44)); A.b(a+.12, y+.17, a+.58, y+.67, .47, (.12, .12, .12))
                [A.b(X+i*4-.0, y0, X+i*4+.34, y0+H_, .28, (.44, .40, .35)) for i in range(4)]
            else:                                          # dark metal frame with large bays
                tone = NEUT if use < .6 else WARM
                for i in range(3):
                    a = X+.25+i*5.25; lit = r.random() < .66; A.b(a, y+.45, a+5.0, y+3.15, .03, (.03,)*3, r=.4)
                    for k in range(4): pane(a+.06+k*1.23, y+.52, a+1.24+k*1.23, y+3.08, .035, lit, tone, (.03, .04, .05), 1.1, .25, office=use < .6)
                    A.b(a, y+1.05, a+5, y+1.12, .06, (.05,)*3)
                A.b(X, y+3.2, X+16, y+3.32, .30, (.30, .27, .22))
    # officetel (2) and brick low-rise (2) --------------------------
    y0, H_, nf, fh = FAC['offi']
    for v in range(4):
        X = v*16; br_ = v//2; wall = [(.46, .47, .48), (.27, .105, .065)][br_]; A.b(X, y0, X+16, y0+H_, 0, np.array(wall)*(.9 if br_ else 1))
        if br_:
            for j in range(int(H_/.14)): 
                o_ = (j % 2)*.2
                for i in range(40): A.b(X+max(0, i*.4+o_+.012), y0+j*.14+.012, X+min(16, i*.4+o_+.388), y0+j*.14+.128, .02, np.array(wall)*u(.72, 1.25)) if i*.4+o_ < 15.9 else None
        n = 4 if br_ else 5; w = 16/n
        for f in range(nf):
            y = y0+f*fh
            for i in range(n):
                x = X+i*w; tone = [WARM, NEUT, COOL, WARM*np.array([1, .9, 1])][r.integers(4)]
                if br_:
                    a = x+u(.5, .8); ww = [2.0, 1.5, 2.2][r.integers(3)]; A.b(a-.1, y+.8, a+ww+.1, y+2.4, .07, (.50, .48, .44)); [pane(a+k*ww/2+.03, y+.88, a+(k+1)*ww/2-.03, y+2.32, .035, r.random() < .5, tone, blind=.5, zb=None) if False else pane(a+k*ww/2+.03, y+.88, a+(k+1)*ww/2-.03, y+2.32, .08, r.random() < .5, tone, blind=.5) for k in (0, 1)]; A.b(a-.15, y+.72, a+ww+.15, y+.82, .22, (.52, .50, .46))
                    if r.random() < .4: A.b(a+ww+.25, y+1.0, a+ww+1.0, y+1.6, .42, (.55, .55, .53)); A.b(a+ww+.33, y+1.05, a+ww+.78, y+1.55, .44, (.1,)*3)
                    if r.random() < .35: [A.b(a+k, y+.85, a+k+.03, y+1.65, .30, (.55, .56, .55), r=.4) for k in np.arange(0, ww, .13)]; A.b(a, y+1.62, a+ww, y+1.67, .31, (.55, .56, .55))
                else:
                    A.b(x+.35, y+.12, x+2.35, y+2.72, .03, (.09, .09, .10), r=.4); lit = r.random() < .52; [pane(x+.40+k*.97, y+.75, x+1.32+k*.97, y+2.66, .035, lit, tone, blind=.55) for k in (0, 1)]; [pane(x+.40+k*.97, y+.17, x+1.32+k*.97, y+.69, .035, lit, tone*.8, blind=0) for k in (0, 1)]
                    A.b(x+2.5, y+.1, x+3.05, y+2.7, .05, (.24, .25, .27)); [A.b(x+2.52, y+q, x+3.03, y+q+.05, .09, (.34, .35, .37)) for q in np.arange(.15, 2.65, .13)]
            A.b(X, y-.06, X+16, y+.08, .14, np.array(wall)*(1.05 if not br_ else 1.6))
    # apartment slabs ----------------------------------------------
    y0, H_, nf, fh = FAC['apt']
    for v in range(4):
        X = v*16; sc = v//2; wall = [(.60, .565, .50), (.50, .53, .56)][sc]; acc = [(.42, .20, .10), (.10, .20, .33)][sc]; A.b(X, y0, X+16, y0+H_, 0, wall)
        for f in range(nf):
            y = y0+f*fh
            for a, side in ((X+.25, 0), (X+8.95, 1)):       # two units with glazed balconies, a stair core between them
                w = 6.8; on = r.random() < .72; tone = [WARM, NEUT, WARM, COOL][r.integers(4)]; A.b(a, y+.12, a+w, y+2.62, .02, (.10, .10, .10), r=.4)
                for k, (p0, p1) in enumerate(((0, 1.7), (1.7, 3.4), (3.4, 5.1), (5.1, 6.8))):
                    lit = on and r.random() < (.95 if 0 < k < 3 else .5); pane(a+p0+.05, y+1.18, a+p1-.05, y+2.55, .03, lit, tone, (.04, .05, .06), 1., .4)
                A.b(a, y+.12, a+w, y+1.10, .16, np.array(wall)*u(.96, 1.04)); A.b(a, y+1.08, a+w, y+1.16, .20, (.55, .55, .54), r=.5); A.b(a+3.35, y+.1, a+3.45, y+2.65, .15, wall)
                if r.random() < .5: q = a+u(.3, 5.6); A.b(q, y+.35, q+.85, y+.95, .42, (.60, .60, .58)); A.b(q+.1, y+.4, q+.6, y+.9, .43, (.16,)*3)
            A.b(X, y-.05, X+16, y+.12, .24, np.array(wall)*1.06); A.b(X+7.25, y0, X+8.75, y0+H_, .3, acc); lt = r.random() < .8; pane(X+7.6, y+1.2, X+8.4, y+2.1, .31, lt, COOL*.6+NEUT*.4, blind=0)
        A.b(X, y0, X+.22, y0+H_, .35, np.array(wall)*.9); A.b(X+15.78, y0, X+16, y0+H_, .35, np.array(wall)*.9)
    y0, H_, nf, fh = FAC['gable']
    for v in range(4):                                    # painted gable walls; numbers are lettered below
        X = v*16; wall = [(.60, .565, .50), (.60, .565, .50), (.50, .53, .56), (.50, .53, .56)][v]; acc = [(.42, .20, .10), (.42, .20, .10), (.10, .20, .33), (.10, .20, .33)][v]; A.b(X, y0, X+16, y0+H_, 0, wall)
        for f in range(nf): A.b(X, y0+f*fh-.02, X+16, y0+f*fh+.02, .015, np.array(wall)*.8)
        A.b(X, y0, X+1.6, y0+H_, .03, acc); A.b(X+13.2, y0, X+14.0, y0+H_, .03, np.array(acc)*1.3); [pane(X+14.6, y0+f*fh+1.1, X+15.5, y0+f*fh+2.1, .03, r.random() < .5, WARM) for f in range(nf)]
    y0, H_, nf, fh = FAC['gold']; A.b(0, y0, 64, 64, 0, (.30, .19, .06), r=.25)
    for f in range(nf):
        run = False
        for i in range(128):
            if r.random() < .2: run = r.random() < .45
            x = i*.5; q = u(.3, 1.) if run and r.random() < .85 else 0; A.b(x+.05, y0+f*fh+.22, x+.45, y0+f*fh+.86, .02, np.array((.34, .20, .055))*u(.75, 1.2), np.array([1., .62, .25])*q*.8, .16, tuple(r.normal(0, .03, 2)))
    A.mesh(); nz = grime((2048, 2048), 3); C = rend(s, A, 'col', 64, 64, 2048, 64)*nz; Em = rend(s, A, 'emi', 64, 64, 2048, 8); Nm = rend(s, A, 'nrm', 64, 64, 2048, 8); R = rend(s, A, 'rgh', 64, 64, 2048, 4)
    im = save(srgb(C), 'facade'); nums = ['103동', '107동', '112동', '115동']; names = ['한강푸른마을', '한강푸른마을', '반포노을단지', '반포노을단지']; y0 = FAC['gable'][0]
    lay = im.copy()
    for v in range(4): X = v*512; ya = 2048-(y0+11.2)*32; col = [(120, 58, 36), (120, 58, 36), (36, 70, 112), (36, 70, 112)][v]; text(lay, (X+70, ya+30, X+410, ya+190), nums[v], col, 150, .035); text(lay, (X+80, ya+220, X+400, ya+290), names[v], col, 62, .02); d = ImageDraw.Draw(lay); d.rectangle((X+90, ya+205, X+390, ya+209), fill=col)
    im = Image.blend(im, lay, .88); im.save(TEX+'/facade.png'); n = np.linalg.norm(Nm*2-1, axis=-1, keepdims=True); save((Nm*2-1)/np.maximum(n, .1)*.5+.5, 'facade_n', (1024, 1024)); save(srgb(Em), 'facade_e')
    rr = np.zeros_like(R); rr[..., 1] = R[..., 0]; save(rr, 'facade_r', (1024, 1024)); print('facade ok', flush=True)
# ================================================================== street level: shops, signs, road signs
if 'street' in ONLY:
    s = scene(); r = np.random.default_rng(8); A = Rel(); u = r.uniform; W, H = 32., 20.
    PALS = [[(.9,.15,.1),(.95,.7,.1),(.1,.5,.9),(.2,.7,.3),(.9,.9,.9),(.9,.4,.6)], [(.5,.28,.14),(.7,.5,.3),(.85,.75,.6),(.2,.12,.08)], [(.8,.2,.1),(.9,.6,.2),(.4,.15,.08),(.9,.8,.5)], [(.75,.8,.9),(.5,.6,.75),(.9,.9,.95)], [(.95,.55,.7),(.9,.85,.9),(.7,.45,.8),(1,.8,.6)]]
    def shop(cx, cy, w, tone, k, kind, wallc=(.10, .10, .11), door=True):
        """one shop unit w x 5 m at (cx, cy): stall riser, glazing 0.25..3.2, fascia 3.4..4.5"""
        A.b(cx, cy, cx+w, cy+5, .5, wallc); A.b(cx+.18, cy+.12, cx+w-.18, cy+3.25, .502, (.05,)*3); g0, g1 = cx+.24, cx+w-.24; P_ = PALS[kind]
        A.b(g0, cy+.18, g1, cy+3.2, .505, (.3,)*3, tone*k*.34); A.b(g0, cy+2.45, g1, cy+3.2, .507, (.3,)*3, tone*k*.62); A.b(g0, cy+.18, g1, cy+.55, .507, (.2,)*3, tone*k*.20)
        for x in np.arange(g0+.2, g1-.5, 1.1): A.b(x, cy+2.82, x+.75, cy+2.9, .51, (1,)*3, tone*k*1.5)
        if kind == 0:                                      # shelves of goods
            for x in np.arange(g0+.05, g1-.7, .82):
                A.b(x, cy+.3, x+.74, cy+2.1, .51, (.3,)*3, tone*k*.25)
                for yy in np.arange(.4, 2.0, .28):
                    for q in np.arange(0, .68, .115): A.b(x+q+.02, cy+yy, x+q+.12, cy+yy+u(.14, .22), .515, (.5,)*3, np.array(P_[r.integers(len(P_))])*k*u(.3, .9))
        else:
            for x in np.arange(g0+.15, g1-.6, u(.8, 1.1)):
                if kind in (1, 2): A.b(x, cy+.3, x+.7, cy+1.0, .512, (.2,)*3, np.array(P_[r.integers(len(P_))])*k*.22); A.b(x+.24, cy+2.2, x+.44, cy+2.42, .515, (1,)*3, WARM*k*1.6); A.b(x+.33, cy+2.4, x+.35, cy+3.2, .512, (.02,)*3)
                else: A.b(x, cy+.4, x+.62, cy+u(1.2, 2.2), .512, (.2,)*3, np.array(P_[r.integers(len(P_))])*k*u(.25, .75))
                if r.random() < .45: h = u(1.5, 1.75); q = x+u(0, .4); A.b(q, cy+.2, q+.42, cy+h-.25, .518, (.03,)*3, tone*k*.05); A.b(q+.1, cy+h-.24, q+.31, cy+h, .518, (.1,)*3, tone*k*.10)
        for x in np.linspace(g0, g1, max(2, int(w/1.6)+1)): A.b(x-.035, cy+.12, x+.035, cy+3.22, .56, (.12,)*3)
        if door: x = g0+u(.2, .5)*(g1-g0); A.b(x, cy+.12, x+1.0, cy+2.4, .56, (.1,)*3); A.b(x+.07, cy+.2, x+.93, cy+2.32, .565, (.3,)*3, tone*k*.5); A.b(x+.8, cy+1.0, x+.86, cy+1.5, .6, (.7,)*3)
        A.b(cx+.04, cy+3.38, cx+w-.04, cy+4.62, .85, (.06,)*3)
    cell = lambda i: (i % 2*16., 20-(i//2+1)*5.)
    U_ = []                                                # units: (atlas x, y, width, title, sub, bg, fg)
    def row(i, L):
        x, y = cell(i)
        for w, tone, k, kind, t, sub, bg, fg in L: shop(x, y, w, tone, k, kind); U_.append((x, y, w, t, sub, bg, fg)); x += w
    W_ = np.array([1., .97, .92])
    row(0, [(10., W_, 1.25, 0, '하루편의점 24', 'HARU MART', (18, 92, 62), (255, 255, 255)), (6., WARM, .8, 1, '달빛커피', 'DALBIT COFFEE', (34, 26, 20), (255, 214, 150))])
    row(1, [(5.5, WARM, .95, 2, '왕십리숯불갈비', '돼지갈비 · 냉면', (150, 20, 16), (255, 236, 170)), (5., W_, 1.1, 3, '온누리약국', 'PHARMACY', (245, 245, 240), (0, 130, 70)), (5.5, WARM, .9, 2, '황금치킨호프', 'CHICKEN & BEER', (240, 170, 20), (110, 20, 10))])
    row(2, [(6., NEUT, 1., 4, '봄날화장품', 'BOMNAL BEAUTY', (250, 170, 196), (255, 255, 255)), (4., WARM, .7, 1, '골목분식', '떡볶이 순대', (250, 210, 40), (170, 20, 20)), (6., COOL, 1., 3, '나래안경', 'NARAE OPTIC', (16, 40, 120), (255, 255, 255))])
    row(3, [(8., NEUT, .9, 3, '한빛은행', 'HANBIT BANK', (20, 60, 150), (255, 255, 255)), (8., WARM, .9, 1, '한강 베이커리', 'HANGANG BAKERY', (90, 50, 26), (255, 232, 190))])
    row(4, [(5., WARM, .85, 2, '원조국밥', 'since 1982', (24, 24, 26), (255, 196, 70)), (5., W_, 1.1, 0, '다모아마트', '과일 · 야채', (220, 40, 30), (255, 255, 255)), (6., COOL, .85, 4, '별빛노래방', 'B1 · 2F', (70, 20, 120), (255, 150, 240))])
    row(5, [(16., NEUT, .9, 4, '서울라운지', 'SEOUL LOUNGE  MEN · WOMEN', (12, 12, 14), (255, 255, 255))])
    for i in (6, 7):                                       # office lobbies: double height glass, stone core
        x, y = cell(i); A.b(x, y, x+16, y+5, .5, (.16, .15, .14)); A.b(x+.2, y+.05, x+15.8, y+4.7, .505, (.3,)*3, NEUT*.34); A.b(x+.2, y+3.6, x+15.8, y+4.7, .508, (.3,)*3, NEUT*.62); A.b(x+4, y+.05, x+12, y+3.6, .51, (.3,)*3, (WARM*.5+NEUT*.5)*.5)
        for q in np.arange(x+.6, x+15.4, 1.3): A.b(q, y+3.95, q+.5, y+4.05, .515, (1,)*3, NEUT*1.6)
        for q in np.arange(x+4.2, x+11.8, .5): A.b(q, y+.05, q+.03, y+3.6, .515, (.1,)*3, WARM*.15)
        if i == 6: A.b(x+6.2, y+.05, x+9.8, y+1.1, .53, (.2,)*3, WARM*.32); A.b(x+6.2, y+1.08, x+9.8, y+1.14, .535, (1,)*3, NEUT*1.3)
        else: [A.b(x+q, y+.05, x+q+1.3, y+2.6, .53, (.2,)*3, COOL*.35) for q in (4.6, 6.6, 8.6, 10.2)]
        for q in np.linspace(x+.2, x+15.8, 9): A.b(q-.05, y, q+.05, y+4.75, .62, (.30, .31, .32)); 
        A.b(x, y+4.55, x+16, y+5, .9, (.30, .28, .26)); A.b(x, y+2.7, x+16, y+2.78, .60, (.30, .31, .32)); A.b(x+6.8, y+.05, x+9.2, y+2.7, .7, (.12,)*3); A.b(x+6.9, y+.1, x+9.1, y+2.62, .705, (.3,)*3, NEUT*.5); A.b(x+7.97, y+.1, x+8.03, y+2.62, .71, (.3,)*3)
    A.b(0, 0, W, H, .4, (.05,)*3); A.mesh(); Em = rend(s, A, 'emi', W, H, 2048, 16); C = rend(s, A, 'col', W, H, 2048, 48); a = np.clip(Em+C*.10, 0, 1); full = np.zeros((2048, 2048, 3)); full[:1280] = srgb(a); im = Image.fromarray((full*255).astype(np.uint8)); d = ImageDraw.Draw(im)
    lite = lambda c, k: tuple(int(min(255, v*k)) for v in c)
    def board(box, bg, border=True):                       # back-lit panel: brighter in the middle
        x0, y0, x1, y1 = [int(q) for q in box]; h, w = y1-y0, x1-x0; yy, xx = np.mgrid[0:h, 0:w]; g = .80+.24*np.exp(-((yy/h-.5)/.45)**2)*(1-.25*np.abs(xx/w*2-1)**4); im.paste(Image.fromarray(np.clip(np.array(bg)[None, None]*g[..., None], 0, 255).astype(np.uint8)), (x0, y0))
        if border: d.rectangle((x0, y0, x1-1, y1-1), outline=(16, 16, 18), width=2)
    for x, y, w, t, sub, bg, fg in U_: X0, X1 = x*64+6, (x+w)*64-6; Y1 = 1280-(y+3.42)*64; Y0 = 1280-(y+4.58)*64; board((X0, Y0, X1, Y1), bg); m = X0+(X1-X0)*(.66 if w > 5.2 else .98); text(im, (X0+8, Y0+8, m, Y1-8), t, fg, 58, .035); text(im, (m+4, Y0+22, X1-8, Y1-16), sub, fg, 24, .01, f=FONT) if w > 5.2 else None
    VS = [('노래방', (110, 20, 150), (255, 225, 90)), ('치킨', (225, 60, 10), (255, 240, 120)), ('약국', (240, 245, 240), (0, 140, 70)), ('커피', (40, 26, 18), (255, 200, 120)), ('당구장', (10, 90, 60), (255, 255, 255)), ('피씨방', (12, 40, 140), (120, 230, 255)), ('한의원', (235, 235, 225), (130, 40, 20)), ('숯불갈비', (170, 14, 12), (255, 240, 200)), ('미용실', (250, 120, 170), (255, 255, 255)), ('치과', (240, 248, 255), (20, 90, 180)), ('영어학원', (20, 70, 160), (255, 255, 255)), ('호프', (250, 180, 20), (120, 20, 10)), ('찜질방', (160, 20, 20), (255, 255, 255)), ('국수나무집', (30, 90, 40), (255, 250, 210)), ('안경', (250, 250, 250), (200, 20, 30)), ('스터디카페', (18, 18, 22), (120, 255, 200)), ('부동산', (250, 220, 40), (20, 40, 130)), ('모텔', (30, 10, 60), (255, 90, 170)), ('횟집', (10, 60, 130), (255, 255, 255)), ('필라테스', (240, 235, 245), (110, 50, 140))]
    for i, (t, bg, fg) in enumerate(VS):
        b = ST[f'v{i}']; board(b, bg); text(im, (b[0]+6, b[1]+44, b[2]-6, b[3]-30), t, fg, 54, .045, True, ls=1.18 if len(t) > 3 else 1.5); d.ellipse((b[0]+18, b[1]+8, b[0]+46, b[1]+36), fill=fg); text(im, (b[0]+4, b[3]-28, b[2]-4, b[3]-8), f'{i % 5+2}층', fg, 18, .02)
    HS = [('강남외국어학원', (20, 50, 140), (255, 255, 255)), ('24시 사우나', (190, 30, 20), (255, 250, 200)), ('성형외과 · 피부과', (245, 245, 250), (170, 40, 90)), ('노을 스크린골프', (14, 90, 50), (255, 255, 255)), ('서울내과의원', (240, 245, 245), (10, 110, 90)), ('은하수 볼링장', (26, 12, 70), (120, 220, 255))]
    for i, (t, bg, fg) in enumerate(HS): b = ST[f'h{i}']; board(b, bg); text(im, (b[0]+10, b[1]+8, b[2]-10, b[3]-8), t, fg, 44, .035)
    def led(i, f):                                         # media screens: abstract art and invented products
        b = ST[f'led{i}']; yy, xx = np.mgrid[0:256, 0:256]/256.; im.paste(Image.fromarray((np.clip(f(xx, yy), 0, 1)*255).astype(np.uint8)), b[:2])
    led(0, lambda x, y: np.stack([.95-.6*y+.3*np.sin(x*9+y*5), .25+.35*np.sin(x*6-y*7+1)*.8+.1, .55+.45*np.cos(x*4+y*9)], -1)); led(1, lambda x, y: np.stack([.05+.2*y+.9*np.exp(-((x-.72)**2+(y-.4)**2)*40), .20+.6*y+.7*np.exp(-((x-.72)**2+(y-.4)**2)*40), .65+.3*x], -1)); led(2, lambda x, y: np.stack([1-.4*y, .55-.4*y+.3*np.exp(-((x-.3)/.25)**2), .12+.35*y], -1))
    b = ST['led0']; text(im, (b[0]+16, b[1]+150, b[2]-16, b[3]-16), '오로라폰', (255, 255, 255), 70, .03); b = ST['led1']; text(im, (b[0]+10, b[1]+14, b[2]-60, b[1]+84), '하늘항공', (255, 255, 255), 52, .02); text(im, (b[0]+10, b[1]+200, b[2]-10, b[3]-16), 'HANEUL AIR', (255, 255, 255), 30, .0, f=LAT); b = ST['led2']; text(im, (b[0]+16, b[1]+90, b[2]-16, b[1]+190), '별미라면', (255, 246, 220), 80, .04)
    def road(i, rows, bg=(14, 58, 150)):                   # Korean overhead signs: white rim, Hangul over Latin, arrows
        x0, y0, x1, y1 = ST[f'road{i}']; d.rectangle((x0, y0, x1-1, y1-1), fill=bg); d.rounded_rectangle((x0+5, y0+5, x1-6, y1-6), 12, outline=(236, 240, 245), width=4); n = len(rows); w = (x1-x0-24)/n
        for k, (ko, en, ar) in enumerate(rows):
            a = x0+12+k*w; text(im, (a+6, y0+22, a+w-6, y0+88), ko, (240, 244, 248), 58, .018); text(im, (a+6, y0+90, a+w-6, y0+118), en, (240, 244, 248), 24, 0, f=LAT); cx, cy = a+w/2, y0+152
            if ar == 'u': d.polygon([(cx-20, cy+2), (cx, cy-26), (cx+20, cy+2), (cx+7, cy+2), (cx+7, cy+26), (cx-7, cy+26), (cx-7, cy+2)], fill=(240, 244, 248))
            elif ar in 'lr': q = 1 if ar == 'r' else -1; d.polygon([(cx+q*32, cy), (cx+q*4, cy-22), (cx+q*4, cy-7), (cx-q*28, cy-7), (cx-q*28, cy+7), (cx+q*4, cy+7), (cx+q*4, cy+22)], fill=(240, 244, 248))
            if k: d.line((a, y0+20, a, y1-20), fill=(236, 240, 245), width=3)
    road(0, [('테헤란로', 'Teheran-ro', 'u'), ('잠실', 'Jamsil', 'u')]); road(1, [('반포대교', 'Banpo Bridge', 'l'), ('올림픽대로', 'Olympic-daero', 'r')]); road(2, [('광화문', 'Gwanghwamun', 'u'), ('남산', 'Namsan', 'l')]); road(3, [('남산터널', 'Namsan Tunnel', 'u')], (10, 100, 60)); road(4, [('강변북로', 'Gangbyeonbuk-ro', 'u'), ('강남', 'Gangnam', 'l')])
    for k, n_ in ((-1, 'chev_l'), (1, 'chev_r')):
        x0, y0, x1, y1 = ST[n_]; d.rectangle((x0, y0, x1, y1), fill=(20, 20, 22)); 
        for q in (-30, 26): cx, cy = (x0+x1)/2+q, (y0+y1)/2; d.polygon([(cx-k*26, cy-54), (cx+k*4, cy-54), (cx+k*32, cy), (cx+k*4, cy+54), (cx-k*26, cy+54), (cx+k*2, cy)], fill=(255, 205, 20))
    b = ST['gantry']; yy, xx = np.mgrid[0:128, 0:1536]; g = np.stack([10+30*xx/1536, 14+10*xx/1536, 40+60*xx/1536], -1); im.paste(Image.fromarray(g.astype(np.uint8)), b[:2]); d.rectangle((b[0], b[1], b[2], b[1]+6), fill=(230, 30, 60)); d.rectangle((b[0], b[3]-7, b[2], b[3]), fill=(30, 110, 230)); text(im, (60, 1866, 560, 1974), '서울', (255, 255, 255), 100, .05, align='l'); text(im, (300, 1874, 1000, 1966), 'SEOUL', (255, 255, 255), 100, 0, f=LAT); text(im, (1000, 1880, 1480, 1960), '한강 야간 그랑프리', (150, 210, 255), 60, .02)
    for i in range(64): [d.rectangle((i*16, 1984+j*16, i*16+15, 1999+j*16), fill=(235,)*3 if (i+j) % 2 else (12,)*3) for j in range(4)]
    b = ST['tower']; yy = np.linspace(0, 1, 128)[:, None]; g = np.array([40, 120, 255])*(1-yy)+np.array([190, 225, 255])*yy; im.paste(Image.fromarray(np.repeat(g[:, None], 64, 1).astype(np.uint8)), b[:2])
    for n_, c in (('warm', (255, 214, 150)), ('white', (250, 250, 255)), ('red', (255, 26, 14)), ('cyan', (90, 210, 255)), ('dark', (9, 10, 12)), ('amber', (255, 150, 30)), ('grey', (60, 62, 66))): x0, y0, x1, y1 = ST[n_]; d.rectangle((x0-2, y0-2, x1+2, y1+2), fill=c)
    b = ST['crown']; yy, xx = np.mgrid[0:88, 0:312]; g = (.35+.65*(xx % 13 < 5))*(1-.55*yy/88); im.paste(Image.fromarray(np.clip(np.stack([g*230, g*240, g*255], -1), 0, 255).astype(np.uint8)), b[:2])
    import colorsys; b = ST['rain']; q = np.array([colorsys.hsv_to_rgb((x/1024*2) % 1, .85, 1) for x in range(1024)]); im.paste(Image.fromarray((np.repeat(q[None], 64, 0)*255).astype(np.uint8)), b[:2])
    im.save(TEX+'/street.png'); print('street ok', flush=True)
# ================================================================== hanok / palace
if 'hanok' in ONLY:
    s = scene(); r = np.random.default_rng(5); A = Rel(); u = r.uniform; y0 = HAN['giwa'][0]; A.b(-1, -1, 17, 17, -.03, (.05, .05, .052))
    for i in range(50):                                    # grey giwa: convex rows over concave pans
        x = (i+.5)*.32
        for j in range(12):
            y = y0+j/3; c = np.array((.095, .10, .108))*u(.75, 1.3); A.b(x-.15, y, x+.15, y+.325, .02+.02*(j % 2)*0, c*.8)
            for w, z in ((.085, .06), (.07, .085), (.045, .10)): A.b(x-w, y+.02, x+w, y+1/3, z, c*(1.05+.2*(w < .08)))
            A.b(x-.09, y, x+.09, y+.025, .11, c*.7)
    y0 = HAN['stone'][0]; A.b(0, y0, 16, y0+3, 0, (.16, .15, .135)); y = y0
    for h in (.62, .55, .60, .58, .65):
        x = 0
        while x < 15.99: w = min(u(.9, 1.7), 16-x); w = 16-x if 16-x-w < .5 else w; A.b(x+.012, y+.012, x+w-.012, y+h-.012, u(.05, .09), np.array((.40, .375, .335))*u(.78, 1.15)); x += w
        y += h
    y0 = HAN['wall'][0]; A.b(0, y0, 16, y0+3, 0, (.60, .57, .50)); wood = np.array((.17, .085, .045))
    for i in range(5):
        x = i*3.2; A.b(x-.14, y0, x+.14, y0+3, .16, wood); A.b(x+3.06, y0, x+3.2, y0+3, .16, wood); A.b(x, y0+2.72, x+3.2, y0+3, .18, wood); A.b(x, y0, x+3.2, y0+.45, .10, (.34, .32, .29)); A.b(x, y0+.42, x+3.2, y0+.54, .13, wood)
        if i in (0, 2, 4):                                 # lattice doors with paper, lit from inside
            k = [.8, 0, .5, 0, .95][i]; A.b(x+.3, y0+.55, x+2.9, y0+2.5, .05, wood)
            for q in range(4): a = x+.36+q*.63; A.b(a, y0+.62, a+.57, y0+2.44, .06, (.62, .56, .44), WARM*k*.85); [A.b(a+m, y0+.62, a+m+.022, y0+2.44, .08, wood) for m in np.arange(.09, .55, .11)]; [A.b(a, y0+m, a+.57, y0+m+.022, .08, wood) for m in (.95, 1.1, 1.5, 1.65, 2.1, 2.25)]
        elif i == 1: A.b(x+.9, y0+1.1, x+2.3, y0+2.1, .06, wood); A.b(x+.98, y0+1.18, x+2.22, y0+2.02, .07, (.6, .55, .44), WARM*.6); [A.b(x+m, y0+1.18, x+m+.025, y0+2.02, .09, wood) for m in np.arange(1.08, 2.2, .13)]
        else:
            for j in range(9): [A.b(x+.2+q*.4+(j % 2)*.2, y0+.6+j*.13, x+.56+q*.4+(j % 2)*.2, y0+.71+j*.13, .05, np.array((.20, .19, .18))*u(.7, 1.3)) for q in range(6)]
    y0 = HAN['dan'][0]; green, red_, blue, whi, yel = [np.array(c) for c in ((.03, .24, .17), (.36, .045, .03), (.03, .10, .30), (.7, .7, .62), (.62, .36, .05))]; A.b(0, y0, 16, y0+2, 0, green*.6)
    A.b(0, y0, 16, y0+.42, .22, red_); [A.b(q, y0+.06, q+.7, y0+.36, .23, green) or A.b(q+.1, y0+.12, q+.6, y0+.30, .24, blue) or A.b(q+.26, y0+.16, q+.44, y0+.26, .25, yel) for q in np.arange(.05, 15.9, .8)]
    for q in np.arange(0, 15.9, .8):                       # bracket sets
        for j, w in enumerate((.18, .34, .5, .62)): yy = y0+.46+j*.2; A.b(q+.4-w/2, yy, q+.4+w/2, yy+.13, .25+.10*j, [green, red_, green, blue][j]); A.b(q+.4-w/2, yy+.13, q+.4+w/2, yy+.155, .26+.10*j, whi)
        A.b(q+.36, y0+.44, q+.44, y0+1.3, .6, yel*.8)
    for q in np.arange(.0, 15.95, .4): A.b(q+.09, y0+1.36, q+.31, y0+1.64, .7, green); A.b(q+.13, y0+1.41, q+.27, y0+1.59, .71, whi); A.b(q+.17, y0+1.46, q+.23, y0+1.54, .72, red_); A.b(q+.06, y0+1.70, q+.34, y0+1.95, .85, green*1.2); A.b(q+.13, y0+1.76, q+.27, y0+1.89, .86, yel)
    y0 = HAN['gate'][0]; A.b(0, y0, 16, y0+4, 0, red_*.8)
    for i in range(4):
        x = i*4.; A.b(x, y0, x+.32, y0+4, .3, red_*1.15); A.b(x+3.68, y0, x+4, y0+4, .3, red_*1.15); A.b(x, y0+3.3, x+4, y0+4, .22, green); [A.b(x+q, y0+3.42, x+q+.5, y0+3.86, .23, blue if m % 2 else red_) for m, q in enumerate(np.arange(.4, 3.4, .62))]; A.b(x+.3, y0, x+3.7, y0+.55, .12, red_)
        for q in range(4): a = x+.42+q*.80; A.b(a, y0+.65, a+.72, y0+3.15, .06, green*.9); A.b(a+.07, y0+.75, a+.65, y0+3.05, .07, (.5, .46, .34), WARM*(.35+.3*(i % 2))); [A.b(a+.07, y0+m, a+.65, y0+m+.03, .09, green) for m in np.arange(.85, 3.05, .16)]; [A.b(a+m, y0+.75, a+m+.03, y0+3.05, .09, green) for m in (.2, .34, .48)]
    A.mesh(); C = rend(s, A, 'col', 16, 16, 1024, 96)*grime((1024, 1024), 9, .14); save(srgb(C), 'hanok'); save(srgb(rend(s, A, 'emi', 16, 16, 1024, 16)), 'hanok_e', (512, 512)); print('hanok ok', flush=True)
if 'far' in ONLY:                                          # tiling window field for back rows and the skyline: 32 bays x 32 floors
    r = np.random.default_rng(6); n = 32; px = 16; col = np.zeros((512, 512, 3)); em = np.zeros_like(col); run = False
    for j in range(n):
        kind = r.random(); tone = [WARM, NEUT, COOL*.8+NEUT*.2][r.integers(3)]; dens = r.uniform(.12, .55) if kind < .8 else .9
        for i in range(n):
            if r.random() < .4: run = r.random() < dens
            y, x = j*px, i*px; col[y:y+px, x:x+px] = np.array((.26, .27, .29))*r.uniform(.9, 1.1); g = np.array((.05, .07, .095))*r.uniform(.7, 1.3); col[y+4:y+15, x+1:x+15] = g
            if run: k = r.uniform(.25, .9); em[y+4:y+15, x+1:x+15] = tone*k*np.linspace(1.15, .55, 11)[:, None, None]
    save(srgb(col), 'far'); save(srgb(np.clip(em, 0, 1)), 'far_e'); print('far ok')
if 'paving' in ONLY:                                       # 4 x 4 m of concrete pavers, seamless
    s = scene(); r = np.random.default_rng(3); A = Rel(); A.b(-1, -1, 5, 5, 0, (.07, .07, .068))
    for j in range(20):
        for i in range(-1, 11):
            x = i*.4+(j % 2)*.2; k = np.random.default_rng((i % 10)*37+j+(9 if j % 2 == 0 else 0)).random(); c = np.array([(.27, .265, .255), (.23, .225, .22), (.30, .28, .25)][int(k*3)])*(.85+.3*((k*7.3) % 1)); A.b(x+.008, j*.2+.008, x+.392, j*.2+.192, .02+.004*k, c)
    A.mesh(); save(srgb(rend(s, A, 'col', 4, 4, 512, 64)), 'paving'); print('paving ok')
