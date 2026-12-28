"""Facade, shop front and paving textures: box models (numpy) rendered straight down with Cycles, once as albedo x AO under a white sky and once
lit only by their own windows, so the light spills over reveals, balconies and sills. -> out/tokyo/tex/{city,shop,pave}_{c,e}.png
city 2048 px: 4 street strips (85.33 m x 13.33 m, 4 floors) + 2 tower strips (170.67 m x 32 m, 8 floors), periodic in u. shop: 3 strips 48 x 4.5 m + objects."""
from common import *
import json
from PIL import Image, ImageDraw, ImageFont
TEX = RAW+'/tex'; os.makedirs(TEX, exist_ok=True); ONLY = os.environ.get('ONLY', 'city,shop,pave').split(','); Q = float(os.environ.get('Q', 1)); SPP = int(os.environ.get('SPP', 32))
JP = '/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf'
WARM, NEUT, COOL, GRN = (1., .60, .28), (1., .80, .55), (.70, .88, 1.), (.78, 1., .80)
class Soup:
    def __init__(s): s.V = []; s.C = []; s.E = []
    def box(s, x, y, w, h, z0, z1, c, e=0.):
        """centre x,y; arrays broadcast; c albedo, e emission rgb"""
        x, y, w, h, z0, z1 = np.broadcast_arrays(*[np.asarray(v, float) for v in (x, y, w, h, z0, z1)]); x, y, w, h, z0, z1 = [np.atleast_1d(v).ravel() for v in (x, y, w, h, z0, z1)]; n = len(x)
        col = lambda v: np.broadcast_to(np.atleast_2d(np.asarray(v, float)) if np.ndim(v) else np.full((1, 3), float(v)), (n, 3)); c, e = col(c), col(e); a, b, p, q = x-w/2, x+w/2, y-h/2, y+h/2
        f = lambda *k: np.stack([np.stack(v, -1) for v in k], 1)
        V = np.concatenate([f((a, p, z1), (b, p, z1), (b, q, z1), (a, q, z1)), f((a, p, z0), (b, p, z0), (b, p, z1), (a, p, z1)), f((b, p, z0), (b, q, z0), (b, q, z1), (b, p, z1)), f((b, q, z0), (a, q, z0), (a, q, z1), (b, q, z1)), f((a, q, z0), (a, p, z0), (a, p, z1), (a, q, z1))])
        s.V.append(V); s.C.append(np.tile(c, (5, 1))); s.E.append(np.tile(e, (5, 1)))
    def obj(s, wrap):
        V, C, E = np.concatenate(s.V), np.concatenate(s.C), np.concatenate(s.E)
        lo, hi = V[..., 0].min(1) < 3, V[..., 0].max(1) > wrap-3; V = np.concatenate([V, V[lo]+[wrap, 0, 0], V[hi]-[wrap, 0, 0]]); C = np.concatenate([C, C[lo], C[hi]]); E = np.concatenate([E, E[lo], E[hi]]); n = len(V)
        me = bpy.data.meshes.new('s'); me.vertices.add(n*4); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(n*4); me.loops.foreach_set('vertex_index', np.arange(n*4, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32)*4); me.update()
        for k, d in (('c', C), ('e', E)): a = me.attributes.new(k, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.repeat(d, 4, 0), np.ones(n*4)].astype(np.float32).ravel())
        o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o); return o
def render(soup, W, H, pw, ph):
    """-> (albedo x AO, emission) sRGB uint8 images, top row = top of the wall"""
    reset(); s = bpy.context.scene; o = soup.obj(W); s.render.engine = 'CYCLES'; s.cycles.max_bounces = 3; s.cycles.use_denoising = False; s.cycles.sample_clamp_indirect = 3; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.dither_intensity = 1
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); s.camera = co; c.type = 'ORTHO'; c.sensor_fit = 'HORIZONTAL'; c.ortho_scale = W; co.location = (W/2, H/2, 30); s.render.resolution_x, s.render.resolution_y = round(pw*Q), round(ph*Q); s.render.pixel_aspect_y = (H/ph)/(W/pw)
    m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; a, e = N('ShaderNodeAttribute'), N('ShaderNodeAttribute'); a.attribute_name, e.attribute_name = 'c', 'e'; g = N('ShaderNodeNewGeometry'); ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.3; ns.inputs['Detail'].default_value = 6; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, .25, 1); L(g.outputs['Position'], mp.inputs[0]); L(mp.outputs[0], ns.inputs['Vector'])
    r = N('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .3, .7, .72, 1.18; L(ns.outputs[0], r.inputs[0]); mu = N('ShaderNodeVectorMath'); mu.operation = 'SCALE'; L(a.outputs['Color'], mu.inputs[0]); L(r.outputs[0], mu.inputs['Scale'])
    d = N('ShaderNodeBsdfDiffuse'); L(mu.outputs[0], d.inputs[0]); em = N('ShaderNodeEmission'); L(e.outputs['Color'], em.inputs[0]); ad = N('ShaderNodeAddShader'); L(d.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); out = N('ShaderNodeOutputMaterial'); L(ad.outputs[0], out.inputs[0]); o.data.materials.append(m); R = []
    for es, ws, spp in ((0, 1.1, SPP), (1, 0, SPP*1.5)):
        em.inputs[1].default_value = es; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = ws; s.cycles.samples = int(spp); s.cycles.use_denoising = True; f = f'{TEX}/_{os.getpid()}.png'; s.render.filepath = f; bpy.ops.render.render(write_still=True); R.append(Image.open(f).convert('RGB').copy()); os.remove(f)
    return [r.resize((pw, ph), Image.LANCZOS) for r in R]
rng = np.random.default_rng(11)
def pick(n, cols, p): return np.array(cols)[rng.choice(len(cols), n, p=np.array(p)/sum(p))]
def windows(S, X, Y, w, h, lit, cols, p, z=-.28, amp=1., blind=.5, glass=(.035, .042, .05)):
    """interiors behind glass: base glow, ceiling light band, blind / curtain, dark furniture line. X, Y centres (flat arrays)"""
    n = len(X); on = rng.random(n) < lit; c = pick(n, cols, p)*rng.uniform(.35, 1., (n, 1))*amp*on[:, None]; S.box(X, Y, w, h, z-.02, z, np.where(on[:, None], .10, np.array(glass)), c*.42+np.array([.010, .014, .022])*(~on[:, None]))
    S.box(X, Y+h*.36, w*.96, h*.22, z, z+.01, .2, c*.95); S.box(X, Y+h*.42, w*.5, h*.06, z+.01, z+.02, .6, np.minimum(c*2.2, 1.))
    k = on & (rng.random(n) < .75); a = rng.uniform(.12, .42, n); S.box((X+rng.uniform(-.25, .25, n)*w)[k], (Y-h/2+h*a/2)[k], w*rng.uniform(.25, .6, k.sum()), h*a[k], z+.01, z+.05, .05, c[k]*.08)
    k = rng.random(n) < blind; b = rng.uniform(.2, .95, n); S.box(X[k], (Y+h/2-h*b/2)[k], w*.97, h*b[k], z+.03, z+.06, pick(k.sum(), [(.5, .48, .42), (.42, .45, .5), (.55, .42, .3)], [3, 2, 1]), c[k]*.62)
def grid(nx, ny, W, H): x, y = np.meshgrid((np.arange(nx)+.5)*W/nx, (np.arange(ny)+.5)*H/ny, indexing='ij'); return x.ravel(), y.ravel()
SEG = []
def segs(W, lo, hi): e = np.cumsum(rng.uniform(lo, hi, int(W/lo)+2)); e = e[e < W-lo*.6]; e = np.r_[0, e, W]; SEG.append([[a/W, b/W, b-a] for a, b in zip(e[:-1], e[1:])]); return e[:-1], e[1:]

def strip_mixed(W, H):                                     # tiled walk-up buildings: punched windows, AC units, pipes, small lit signs; new building every 8..16 m
    S = Soup(); F = H/4
    for a, b in zip(*segs(W, 9, 16)):
        w = b-a; base = np.array([(.40,.34,.27), (.30,.30,.31), (.46,.43,.38), (.25,.17,.13), (.36,.38,.40), (.20,.21,.24)][rng.integers(6)]); nb = max(2, round(w/rng.uniform(2.2, 3.4))); ww = w/nb*rng.uniform(.52, .8); wh = rng.uniform(1.5, 2.1); X, Y = [v.ravel() for v in np.meshgrid(a+(np.arange(nb)+.5)*w/nb, (np.arange(4)+.52)*F, indexing='ij')]
        S.box((a+b)/2, H/2, w, H, -.4, -.32, .05); windows(S, X, Y, ww, wh, rng.uniform(.4, .8), [WARM, NEUT, COOL, GRN, (1,.25,.55), (.35,.4,1)], [4, 4, 3, 2, .6, .5])
        yy = np.arange(5)*F; S.box((a+b)/2, yy+.02*F, w, F-wh, -.32, -.02, base*.93); S.box(a+np.arange(nb+1)*w/nb, H/2, w/nb-ww, H, -.32, .0, base); S.box((a+b)/2, yy, w-.06, .16, 0, .10, base*.8); S.box(a+.03, H/2, .08, H, -.3, .05, .03)
        S.box(X, Y, .05, wh, -.27, -.2, .12); S.box(X, Y-wh/2-.04, ww+.2, .09, 0, .13, base*1.25)
        k = rng.random(len(X)) < .45; S.box(X[k]+ww*.2, Y[k]-wh/2-.42, .85, .6, 0, .32, .55); S.box(X[k]+ww*.2-.12, Y[k]-wh/2-.42, .46, .46, .32, .34, .12); S.box(X[k]+ww*.2+.5, Y[k]-wh/2-.5+F*.1, .05, F*.7, 0, .06, .4); S.box(b-.35, H/2, .11, H, 0, .12, base*.7)
    return S
def strip_ribbon(W, H):                                    # dark panel buildings with ribbon windows, floors of bars and karaoke in colour
    S = Soup(); F = H/4
    for a, b in zip(*segs(W, 12, 22)):
        w = b-a; base = np.array([(.10,.10,.115), (.16,.15,.14), (.22,.23,.25), (.12,.085,.075), (.30,.29,.27)][rng.integers(5)]); nb = max(4, round(w/1.55)); X, Y = [v.ravel() for v in np.meshgrid(a+.5+(np.arange(nb)+.5)*(w-1)/nb, (np.arange(4)+.55)*F, indexing='ij')]; S.box((a+b)/2, H/2, w, H, -.4, -.34, .05); wh = rng.uniform(1.7, 2.3)
        fl = np.tile(rng.random(4) < .22, nb); windows(S, X[~fl], Y[~fl], (w-1)/nb*.96, wh, .55, [WARM, NEUT, COOL], [3, 4, 3], blind=.35); 
        if fl.any(): c = np.array([(1,.1,.4), (.2,.35,1), (.55,.1,1), (1,.45,.05), (.05,.8,.75)][rng.integers(5)]); windows(S, X[fl], Y[fl], (w-1)/nb*.96, wh, .95, [c], [1], blind=.15, amp=1.1)
        yy = np.arange(5)*F; S.box((a+b)/2, yy+.05*F, w, F-wh, -.3, -.012, base); S.box((a+.25, b-.25), H/2, .55, H, -.3, .06, base*1.2); S.box(a+.5+np.arange(nb+1)*(w-1)/nb, H/2, .07, H, -.28, -.05, .16); S.box((a+b)/2, yy+.05*F+(F-wh)/2, w-.9, .05, 0, .05, .35, np.array([1, .75, .45])*.35*(rng.random() < .4))
        nn = max(3, round(w/1.2)); S.box(a+(np.arange(nn)+.5)*w/nn, H/2, .02, H, 0, .004, base*.5)
    return S
PANELS = []
def strip_retail(W, H):                                    # glass department stores: show floors behind fins, poster panels (artwork pasted from the sign atlas)
    S = Soup(); F = H/4
    for a, b in zip(*segs(W, 16, 26)):
        w = b-a; nb = max(3, round(w/3.)); X, Y = [v.ravel() for v in np.meshgrid(a+(np.arange(nb)+.5)*w/nb, (np.arange(4)+.5)*F, indexing='ij')]; n = len(X); tone = np.array([(1,.78,.52), (.70,.86,1), (1,.62,.38), (1,.70,.80)][rng.integers(4)]); fl = np.tile(rng.uniform(.35, 1., 4), nb)[:, None]; c = tone*fl*rng.uniform(.7, 1., (n, 1)); S.box(X, Y, w/nb, F, -1.6, -1.55, .15, c*.16); S.box(X, Y+F*.36, w/nb, .5, -1.55, -.9, .3, c*.30)
        for k in range(4): S.box(X+(k-1.5)*w/nb*.25, Y+F*.30, .16, .10, -.9, -.85, .6, np.minimum(c*2.2, 1))
        gh = rng.uniform(.7, 1.7, n); k = rng.random(n) < .7; S.box(X[k], (Y-F*.42+gh/2)[k], w/nb*rng.uniform(.3, .75, k.sum()), gh[k], -1.5, -1.1, rng.uniform(.05, .45, (k.sum(), 3)), c[k]*rng.uniform(.10, .45, (k.sum(), 1))*rng.uniform(.5, 1, (k.sum(), 3))); q = 3; gx = (X[:, None]+(rng.random((n, q))-.5)*w/nb*.8).ravel(); kk = rng.random(n*q) < .6; S.box(gx[kk], np.repeat(Y, q)[kk]-F*.42+.8, .34, 1.55, -.9, -.8, .03, 0)
        S.box((a+b)/2, np.arange(5)*F, w, .62, -1.6, .02, .16); S.box((a+b)/2, np.arange(5)*F+.33, w, .06, 0, .05, .4, tone*.7); nf = nb*3; S.box(a+np.arange(nf+1)*w/nf, H/2, .07, H, -.3, .10, .22); S.box((a+.35, b-.35), H/2, .7, H, -1, .16, .10)
        j = int(rng.integers(0, 3)); pw = min(w*.42, 10.); x = a+w*(.30 if rng.random() < .5 else .70); S.box(x, (j+1)*F, pw, F*1.72, -.1, .22, .05); PANELS.append((x-pw/2+.12, (j+1)*F-F*.86+.12, x+pw/2-.12, (j+1)*F+F*.86-.12))
    return S
def strip_flats(W, H):                                     # apartment block: balconies with lit rooms behind
    S = Soup(); F = H/4
    for a, b in zip(*segs(W, 14, 24)):
        w = b-a; base = np.array([(.48,.45,.40), (.38,.28,.22), (.52,.52,.52), (.34,.36,.39)][rng.integers(4)]); nb = max(2, round(w/5.4)); X, Y = [v.ravel() for v in np.meshgrid(a+(np.arange(nb)+.5)*w/nb, (np.arange(4)+.5)*F, indexing='ij')]; S.box((a+b)/2, H/2, w, H, -1.4, -1.3, base*.7)
        for dx in (-1.25, 1.25): windows(S, X+dx, Y+.05, 1.75, 2.1, .55, [WARM, NEUT, (1,.9,.8), COOL], [5, 4, 2, 1], z=-1.28, blind=.75)
        S.box(X, Y+.05, .4, F, -1.3, -1., base*.8); S.box(a+np.arange(nb+1)*w/nb, H/2, .22, H, -1.3, 0, base); yy = np.arange(5)*F; S.box((a+b)/2, yy, w, .2, -1.3, .02, base*.9)
        solid = rng.random() < .5; S.box((a+b)/2, yy[:4]+.62, w, 1.05 if solid else .07, -.06, .03, base*1.1 if solid else .3)
        if not solid: nn = int(w/.16); xx = a+(np.arange(nn)+.5)*w/nn; [S.box(xx, y+.62, .03, 1.0, -.04, -.01, .3) for y in yy[:4]]
        k = rng.random(len(X)) < .5; S.box(X[k]+.2, Y[k]-F/2+.45, .8, .6, -1.2, -.8, .6); k = rng.random(len(X)) < .3; m = int(k.sum()); [S.box(X[k]-1.4+j*.42, Y[k]-.1, .36, rng.uniform(.5, .9, m), -.5, -.47, rng.uniform(.15, .75, (m, 3))) for j in range(4)]
        S.box(X, Y+F/2-.16, .3, .06, -.9, -.8, .8, np.array([1, .8, .55])*(rng.random((len(X), 1)) < .5))
    return S
def strip_tower(W, H, kind):                               # office towers, 8 floors
    S = Soup(); F = H/8; a = 0
    for a, b in zip(*segs(W, 38, 60)):
        w = b-a; nb = round(w/(3.2 if kind else 1.6)); X, Y = [v.ravel() for v in np.meshgrid(a+(np.arange(nb)+.5)*w/nb, (np.arange(8)+.5)*F, indexing='ij')]; n = len(X); fr = np.tile(rng.choice([.12, .45, .85], 8, p=[.35, .4, .25]), nb); blk = np.repeat(rng.random((nb//4+1, 8)), 4, 0)[:nb].ravel(); on = (blk < fr) | (rng.random(n) < .06)
        cc = np.array([(.80,.95,1), (1,.92,.78), (.85,1,.92), (1,.74,.48)][rng.integers(4)]); c = (cc*rng.uniform(.5, 1, (n, 1))*rng.uniform(.85, 1.15, (n, 3)))*on[:, None]; ww, wh = w/nb*(.62 if kind else .9), F*(.55 if kind else .68)
        S.box((a+b)/2, H/2, w, H, -.5, -.42, .05); S.box(X, Y, ww, wh, -.42, -.40, (.05, .065, .085), c*.55+np.array([.010, .014, .024])*(~on[:, None])); S.box(X, Y+wh*.33, ww*.96, wh*.24, -.40, -.38, .2, np.minimum(c*1.0, 1)); k = on & (rng.random(n) < .4); S.box(X[k], Y[k]-wh*.33, ww*.9, wh*.3, -.39, -.36, .05, c[k]*.18)
        base = np.array([(.10,.12,.145), (.17,.17,.18), (.075,.085,.10)][rng.integers(3)] if not kind else [(.42,.40,.37), (.33,.27,.22), (.36,.37,.39)][rng.integers(3)]); yy = np.arange(9)*F; S.box((a+b)/2, yy, w, F-wh, -.42, -.12 if kind else -.3, base); S.box(a+np.arange(nb+1)*w/nb, H/2, w/nb-ww, H, -.42, 0 if kind else -.2, base*(1.1 if kind else 1.6)); S.box((a, b), H/2, .8, H, -.45, .05, base*.8)
    return S
def shop_strip(W, H, row):
    S = Soup(); T_ = []; e = np.linspace(0, W, 9); GL = -.35
    for j in range(8):
        a, b = e[j], e[j+1]; w = b-a; x = (a+b)/2; k = (row*8+j); kind = ['conv', 'ramen', 'fash', 'drug', 'izak', 'game', 'cafe', 'elec', 'izak', 'conv', 'shut', 'ramen', 'book', 'fash', 'izak', 'drug', 'game', 'cafe', 'ramen', 'shut', 'conv', 'elec', 'fash', 'izak'][k]
        tone = np.array(dict(conv=(.92,.98,1), ramen=(1,.62,.28), fash=(1,.90,.80), drug=(1,.97,.88), izak=(1,.50,.18), game=(.9,.35,1), cafe=(1,.70,.40), elec=(.75,.90,1), book=(1,.85,.62), shut=(0,0,0))[kind]); y0, y1 = .25, 3.05
        S.box(x, H/2, w, H, -1.6, -1.5, .06); S.box((a+.12, b-.12), H/2, .24, H, -1.5, .0, .14); S.box(x, .12, w, .24, -1.5, -.05, .12)
        if kind == 'shut':
            for y in np.arange(.1, 3.0, .11): S.box(x, y, w-.4, .09, -.2, -.16, (.36, .38, .40))
        else:
            S.box(x, 1.6, w-.3, 3., -1.5, -1.45, .5, tone*.42); S.box(x, 2.75, w-.3, .5, -1.45, -1.3, .5, tone*.7); q = np.arange(int(w/.9)); S.box(a+.6+q*.9, 2.92, .6, .10, -1.3, -1.2, .8, np.minimum(tone*2, 1)); dens = dict(conv=.95, drug=.98, book=.98, elec=.8, game=.0, fash=.0, ramen=.0, izak=.0, cafe=.0)[kind]
            if dens:                                       # shelves with goods
                for y in (.62, 1.05, 1.5, 1.95, 2.4): xx = np.arange(a+.45, b-.35, .19); m = rng.random(len(xx)) < dens; h = rng.uniform(.18, .34, len(xx)); cc = rng.uniform(.05, .95, (len(xx), 3))**1.6; S.box(xx[m], y+h[m]/2, .15, h[m], -1.3, -1.1, cc[m], cc[m]*tone*.42); S.box(x, y-.02, w-.5, .04, -1.35, -1.05, .5)
            if kind == 'fash': 
                xx = a+1.+np.arange(4)*(w-2)/3; cc = rng.uniform(.05, .8, (4, 3)); S.box(xx, 1.35, .42, .75, -.9, -.7, cc, cc*.35); S.box(xx, .75, .30, .8, -.9, -.75, cc*.4, cc*.1); S.box(xx, 1.92, .18, .24, -.88, -.7, .7, tone*.35); S.box(x, 1.7, 1.6, 2.0, -1.4, -1.35, .5, np.array([(1,.2,.4), (.2,.6,1)][j % 2])*.6)
            if kind == 'game':
                xx = a+.7+np.arange(5)*(w-1.4)/4; cc = np.array([(1,.15,.5), (.15,.5,1), (1,.7,.1), (.2,1,.6), (.7,.2,1)]); S.box(xx, 1.35, .85, 2.0, -1.2, -.7, cc*.5, cc*.35); S.box(xx, 1.55, .66, .85, -.7, -.68, .5, np.minimum(cc+.45, 1)); S.box(xx, 2.22, .8, .28, -.7, -.62, .5, np.minimum(cc*1.3, 1)); S.box(xx, 1.35, .3, .3, -.68, -.6, cc[::-1], cc[::-1]*.7)
            if kind in ('ramen', 'izak', 'cafe'):          # counter, stools, wood slats, menu strips, noren, lanterns
                S.box(x, .75, w-.6, .5, -1.2, -.9, (.22,.11,.05), tone*.04); xx = np.arange(a+.7, b-.5, .62); S.box(xx, 1.75, .24, .85, -1.42, -1.38, .7, tone*rng.uniform(.4, .9, (len(xx), 1))); S.box(xx, .55, .3, .5, -.85, -.6, .05, 0)
                if kind != 'cafe':
                    xx = np.arange(a+.35, b-.3, .11); S.box(xx, .55, .045, .95, GL, GL+.06, (.16,.085,.045)); nc = np.array([(.55,.02,.02), (.03,.06,.30), (.45,.30,.05)][j % 3]); xx = a+.75+np.arange(7)*(w*.6)/7; S.box(xx, 2.42, w*.6/7-.06, .85, -.1, -.06, nc, nc*.75); S.box(xx, 2.42, .22, .22, -.06, -.05, .8, np.array([1,.9,.75])*.55); xx = a+.35+np.arange(4)*(w*.24)/3+w*.66; S.box(xx, 2.55, .34, .52, 0, .30, (.6,.05,.03), np.array([1,.16,.05])*.95); S.box(xx, 2.55, .36, .05, .0, .32, .02)
            xx = np.linspace(a+.3, b-.3, 5); S.box(xx, 1.6, .05, 2.9, GL, GL+.07, .25); S.box(x, .32, w-.4, .10, GL, GL+.07, .25); S.box(x+.2, 1.5, .03, .7, GL+.07, GL+.10, .7)
            if kind in ('conv', 'drug', 'elec', 'book', 'game') : m = 3; S.box(a+1+rng.random(m)*(w-2), 1.3+.3*rng.random(m), .55, .75, GL+.01, GL+.02, 1, rng.uniform(.1, 1, (m, 3))*.55)
        S.box(x, 3.62, w-.1, 1.0, -.1, .22, .2); S.box(x, 3.62, w-.3, .84, .22, .23, .1); T_.append((kind, a, b)); S.box(x, 4.35, w, .3, -.3, .05, .16); S.box(x, 3.09, w-.2, .05, -.05, .25, .6, np.array([1, .9, .7])*.8)
    return S, T_
def text(d, s, box, font, fill, stroke=0, sf=None):
    x0, y0, x1, y1 = box; sz = int((y1-y0)*1.0); f = ImageFont.truetype(font, sz)
    while sz > 6 and (lambda b: b[2]-b[0] > (x1-x0) or b[3]-b[1] > (y1-y0))(d.textbbox((0, 0), s, font=f, stroke_width=stroke)): sz -= 1; f = ImageFont.truetype(font, sz)
    b = d.textbbox((0, 0), s, font=f, stroke_width=stroke); d.text(((x0+x1-b[0]-b[2])/2, (y0+y1-b[1]-b[3])/2), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf or fill)
FASCIA = {'conv': [('ハロー24', (240,246,250), (0,120,90)), ('まちマート', (245,245,240), (20,70,190)), ('コンビニ ソラ', (240,248,255), (0,140,200))], 'ramen': [('らーめん 龍神堂', (150,12,8), (255,232,190)), ('つけ麺 一番星', (20,18,16), (255,190,60)), ('中華そば 福々', (200,30,10), (255,240,210))], 'fash': [('LUNE', (18,18,20), (250,250,250)), ('KAZE STUDIO', (240,236,230), (20,20,20)), ('古着 モカ', (245,190,40), (30,20,10))], 'drug': [('くすり ハナミ', (250,205,20), (200,10,20)), ('ドラッグ 若葉', (20,150,60), (255,255,255))], 'izak': [('居酒屋 風月', (28,16,10), (255,200,110)), ('炉端 うみねこ', (12,24,60), (255,240,220)), ('串焼 とり源', (120,10,8), (255,225,160)), ('酒場 三日月', (20,14,24), (255,150,70))], 'game': [('ゲームセンター ASTRO', (190,10,120), (255,255,120)), ('プリクラ＆クレーン', (30,40,190), (255,240,90))], 'cafe': [('喫茶 ミルク', (60,30,16), (255,226,180)), ('珈琲館 こもれび', (34,48,36), (245,225,180))], 'elec': [('電器のムラサメ', (220,20,20), (255,255,255)), ('カメラ・時計 光洋堂', (10,40,140), (255,230,40))], 'book': [('本・コミック 書泉堂', (250,248,235), (20,90,60))], 'shut': [('質 大吉', (40,44,50), (180,180,170)), ('貸店舗', (120,120,115), (30,30,30))]}
def posters(a, b, W, H):                                   # artwork: screens 0..3 and glossy colour fields with a word mark
    sg = Image.open(TEX+'/sign_e.png').convert('RGB'); words = ['LUNE', 'KAZE', '夏', 'NAGI', '新作', '星']; k = a.width/W
    for i, (x0, y0, x1, y1) in enumerate(PANELS):
        w, h = round((x1-x0)*k), round((y1-y0)*k); im = sg.crop((i % 4*512+14, 1408, i % 4*512+474, 1728)).resize((w, h), Image.LANCZOS)
        if i % 2: t = np.linspace(0, 1, h)[:, None, None]; c0, c1 = [((230,60,90), (60,10,60)), ((30,120,200), (8,14,60)), ((240,170,60), (150,30,20))][i//2 % 3]; im = Image.fromarray(np.broadcast_to(np.array(c0)*(1-t)+np.array(c1)*t, (h, w, 3)).astype(np.uint8)); text(ImageDraw.Draw(im), words[i % 6], (w*.1, h*.3, w*.9, h*.7), JP, (255,250,240), 2)
        for t_, f in ((b, .85), (a, .35)): t_.paste(im.point(lambda v: int(v*f)), (round(x0*k), round((H-y1)*k)))
if 'city' in ONLY:
    C = Image.new('RGB', (2048, 2048)); E = Image.new('RGB', (2048, 2048)); y = 0
    ST = os.environ.get('STRIP'); old = json.load(open(TEX+'/seg.json')) if ST else None
    if ST: C, E = Image.open(TEX+'/city_c.png').convert('RGB'), Image.open(TEX+'/city_e.png').convert('RGB')
    for si, (fn, W, H, ph) in enumerate(((strip_mixed, 85.333, 13.333, 320), (strip_ribbon, 85.333, 13.333, 320), (strip_retail, 85.333, 13.333, 320), (strip_flats, 85.333, 13.333, 320), (lambda W, H: strip_tower(W, H, 0), 170.667, 32., 384), (lambda W, H: strip_tower(W, H, 1), 170.667, 32., 384))):
        S = fn(W, H)
        if ST and str(si) not in ST: y += ph; continue
        if os.environ.get('DRY'): continue
        a, b = render(S, W, H, 2048, ph); 
        if si == 2: posters(a, b, W, H)
        C.paste(a, (0, y)); E.paste(b, (0, y)); y += ph; print('strip', y, flush=True)
    SEG = [g if not ST or str(i) in ST else old[i] for i, g in enumerate(SEG)]; json.dump(SEG, open(TEX+'/seg.json', 'w'))
    if os.environ.get('DRY'): sys.exit()
    C.save(TEX+'/city_c.png'); E.save(TEX+'/city_e.png')
if 'shop' in ONLY:
    C = Image.new('RGB', (2048, 1024)); E = Image.new('RGB', (2048, 1024)); cnt = {}
    for r_ in range(3):
        S, T_ = shop_strip(48., 4.5, r_); a, b = render(S, 48., 4.5, 2048, 192); dc, de = ImageDraw.Draw(a), ImageDraw.Draw(b); s = 2048/48
        for kind, x0, x1 in T_:
            k = cnt.get(kind, 0); cnt[kind] = k+1; t, bg, fg = FASCIA[kind][k % len(FASCIA[kind])]; bx = (round((x0+.16)*s), round((4.5-4.03)*s), round((x1-.16)*s), round((4.5-3.21)*s)); on = kind != 'shut'; dc.rectangle(bx, fill=tuple(int(v*.5+30) for v in bg)); de.rectangle(bx, fill=tuple(int(v*(.86 if on else .12)) for v in bg)); [text(d_, t, (bx[0]+6, bx[1]+5, bx[2]-6, bx[3]-5), JP, fg if on or d_ is dc else (26, 26, 24), 1) for d_ in (dc, de)]
        C.paste(a, (0, r_*192)); E.paste(b, (0, r_*192)); print('shop', r_, flush=True)
    # vending machines 1.0 x 1.85 m, 8 of them at 116 px/m: cells 128 x 216 from (0, 584)
    S = Soup()
    for j, (body, hd) in enumerate((((.55,.02,.02), (1,.2,.15)), ((.03,.10,.42), (.25,.5,1)), ((.62,.62,.62), (.9,.97,1)), ((.02,.02,.025), (1,.7,.2)), ((.04,.30,.16), (.4,1,.5)), ((.6,.6,.58), (.6,.85,1)), ((.55,.30,.02), (1,.8,.3)), ((.25,.05,.35), (.9,.5,1)))):
        x = j*1.1+.55; body = np.array(body); S.box(x, .95, 1.1, 1.9, -.3, -.25, .01); S.box(x, .94, 1.0, 1.84, -.25, 0, body, body*.10); S.box(x, 1.28, .88, .98, 0, .004, .8, np.array([.93,.97,1])*.62); S.box(x, 1.77, .88, .09, 0, .01, .6, np.array(hd)*.95)
        for r_ in range(3): xx = x-.36+np.arange(8)*.103; cc = rng.uniform(.05, .95, (8, 3))**1.4; yy = 1.62-r_*.31; S.box(xx, yy-.10, .062, .18, .01, .05, cc, cc*.7); S.box(xx, yy-.215, .07, .025, .01, .03, .8, np.array([(.2,.5,1), (1,.25,.15)][r_ == 2])*.9)
        S.box(x, .30, .62, .22, 0, .01, .03); S.box(x+.36, .62, .12, .2, 0, .02, .5, (.1,.35,.2)); S.box(x-.1, .62, .5, .2, 0, .01, .6, np.array(hd)*.5)
    a, b = render(S, 8.8, 1.9, 1024, 216); C.paste(a, (0, 584)); E.paste(b, (0, 584)); C.save(TEX+'/shop_c.png'); E.save(TEX+'/shop_e.png')
if 'extra' in ONLY:                                       # commuter train side (20 x 3.5 m) at (1024,584); brick warehouse wall (48 x 5.25 m) at (0,800)
    C, E = Image.open(TEX+'/shop_c.png').convert('RGB'), Image.open(TEX+'/shop_e.png').convert('RGB'); S = Soup(); S.box(10, 1.75, 20, 3.5, -.2, 0, (.50,.52,.54)); S.box(10, 2.95, 20, .16, 0, .01, (.12,.45,.10), (.02,.10,.02)); S.box(10, 1.02, 20, .22, 0, .01, (.12,.45,.10), (.02,.10,.02)); cw = np.array([.92, .97, 1.])
    for x in (2.6, 7.5, 12.4, 17.3): S.box(x, 1.55, 1.5, 2.5, -.02, .005, (.55,.57,.58)); S.box((x-.38, x+.38), 1.95, .62, 1.15, 0, .02, .1, cw*.62); S.box(x, 1.55, .03, 2.5, 0, .02, .05)
    for x in (.75, 5.05, 9.95, 14.85, 19.25): w = 1.0 if x in (.75, 19.25) else 2.7; S.box(x, 1.98, w, 1.05, 0, .02, .1, cw*.66); S.box(x, 2.35, w, .16, .02, .03, .5, cw); r_ = np.random.default_rng(int(x*7)); hx = x+(np.arange(int(w/.45))-(int(w/.45)-1)/2)*.45; S.box(hx, 1.62+r_.uniform(0, .12, len(hx)), .24, .34, .02, .03, .02, 0)
    a, b = render(S, 20., 3.5, 1024, 216); C.paste(a, (1024, 584)); E.paste(b, (1024, 584)); S = Soup(); r_ = np.random.default_rng(5); ny, nx = 70, 149; yy, xx = [v.ravel() for v in np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')]; S.box(18, 2.6, 36, 5.3, -.3, -.02, (.20,.17,.15)); S.box((xx+.5*(yy % 2)+.5)*.24, (yy+.5)*.075, .228, .064, -.02, r_.uniform(0, .008, len(xx)), np.array([.26, .085, .05])*r_.uniform(.65, 1.25, (len(xx), 1)))
    for x in np.arange(6)*6+3.: S.box((x-1.5, x+1.5), 2.35, 1.35, 2.5, .0, .02, .03); S.box((x-1.5, x+1.5), 2.35, 1.15, 2.3, .02, .03, .1, np.array([1., .62, .30])*(.75 if r_.random() < .7 else .12)); S.box((x-1.5, x+1.5), 2.35, .05, 2.3, .03, .05, .04); S.box((x-1.5, x+1.5), 2.6, 1.15, .05, .03, .05, .04); S.box((x-1.5, x+1.5), .98, 1.6, .16, 0, .10, (.42,.39,.34)); S.box((x-1.5, x+1.5), 3.70, 1.6, .2, 0, .08, (.42,.39,.34)); S.box(x-3., 2.6, .5, 5.3, 0, .06, (.22,.075,.045))
    S.box(18, 5.05, 36, .3, 0, .14, (.40,.37,.32)); CC = [(.36,.045,.03), (.03,.11,.28), (.05,.20,.13), (.42,.20,.03), (.38,.38,.36), (.30,.03,.10), (.02,.20,.26), (.12,.13,.15)]
    for k in range(8): x0, y0 = 36+k % 4*3., k//4*2.625; c = np.array(CC[k]); S.box(x0+1.5, y0+1.31, 3., 2.625, -.4, -.12, (.02,.02,.02)); S.box(x0+1.5, y0+1.31, 2.96, 2.56, -.2, -.03, c); xx = x0+.10+np.arange(22)*.1325; S.box(xx, y0+1.31, .066, 2.2, -.03, .0, c*r_.uniform(.85, 1.1, (22, 1))); S.box(x0+1.5, (y0+.10, y0+2.52), 2.96, .16, -.03, .03, c*.8); S.box((x0+.04, x0+2.96), y0+1.31, .05, 2.56, -.03, .03, c*.8)
    a, b = render(S, 48., 5.25, 2048, 224); 
    for k in range(8): d_ = ImageDraw.Draw(a); X_, Y_ = 1536+k % 4*128, 112*(1-k//4); text(d_, ['MARUUMI', 'KAIUN', 'TSUBASA', 'HINODE', 'NAMI', 'MINORI', 'HOKUTO', 'SAZAN'][k], (X_+34, Y_+36, X_+94, Y_+72), JP, (225,225,215), 0)
    C.paste(a, (0, 800)); E.paste(b, (0, 800)); C.save(TEX+'/shop_c.png'); E.save(TEX+'/shop_e.png')
if 'pave' in ONLY:                                         # left half: pavement cross-section 0..8 m from the kerb x 4 m along (periodic); right half: worn slab yard, 8 m
    S = Soup(); r = rng; S.box(8, 2, 16, 4, -.1, -.05, .10); nx, ny = 26, 20; x, y = [v.ravel() for v in np.meshgrid(.35+(np.arange(nx)+.5)*7.65/nx, (np.arange(ny)+.5)*4/ny, indexing='ij')]; ii = np.repeat(np.arange(nx), ny); y = (y+(ii % 2)*.1) % 4; c = np.array([.23, .22, .21])*r.uniform(.78, 1.18, (len(x), 1)); c[(ii % 9) == 4] *= .62; S.box(x, y, 7.65/nx-.02, .186, -.05, r.uniform(-.005, .004, len(x)), c); S.box(x[y > 3.85], y[y > 3.85]-4, 7.65/nx-.02, .186, -.05, 0, c[y > 3.85]); S.box(.16, np.arange(5)*1., .30, .985, -.05, .05, (.36, .35, .33))
    yel = np.array([.52, .33, .03]); S.box(2.35, np.arange(14)*.3333, .33, .32, 0, .012, yel*r.uniform(.8, 1.1, (14, 1))); xx, yy = np.meshgrid(2.35+(np.arange(4)-1.5)*.075, np.arange(40)*.1, indexing='ij'); S.box(xx.ravel(), yy.ravel(), .035, .09, .012, .03, yel*1.15); xx, yy = [v.ravel() for v in np.meshgrid(np.arange(4)*2+9, np.arange(3)*2, indexing='ij')]; S.box(xx, yy, 1.985, 1.985, -.05, 0, np.array([.20, .20, .195])*r.uniform(.85, 1.12, (len(xx), 1)))
    a, b = render(S, 16, 4, 1024, 256); a.save(TEX+'/pave_c.png')
