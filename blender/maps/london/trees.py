"""Vegetation impostors. Every plant is grown as real geometry (space-colonisation branching, individual leaves / needles / fronds)
and rendered with Cycles under a uniform white sky (= albedo x ambient occlusion, no sun), plus normal and translucency passes.
Atlas: 4 individuals per kind (columns), one kind per row -> foliage_{c,n}.webp + foliage.json"""
from common import *
import json
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
OUT = ASSETS; CELLPX = 512; SPP = int(os.environ.get('SPP', 40)); ONLY = os.environ.get('ONLY'); SH = os.environ.get('SHOTS', RAW)+'/map'
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def noise3(p, f, seed, o=3):                               # smooth value noise from random plane waves
    r = np.random.default_rng(seed); s = 0; a = 1; n = 0
    for k in range(o):
        d = unit(r.normal(size=(7, 3)))*f*2**k*r.uniform(.6, 1.4, (7, 1)); s = s+a*np.sin(p@d.T*2*np.pi+r.uniform(0, 6.3, 7)).sum(1)/3.; n += a; a *= .5
    return s/n
class Plant:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.seed = seed; s.V = []; s.F = []; s.N = []; s.C = []; s.L = []; s.n = 0
    def quads(s, v, n, c, leaf):
        """v (k,m,3) strips of m/2 rungs (left,right pairs); n (k,3) or (k,m,3); c (k,3)"""
        k, m = v.shape[:2]; n = np.broadcast_to(n[:, None] if n.ndim == 2 else n, v.shape); s.V.append(v.reshape(-1, 3)); s.N.append(n.reshape(-1, 3)); s.C.append(np.repeat(c, m, 0) if c.ndim == 2 else c.reshape(-1, 3)); s.L.append(np.full(k*m, leaf))
        b = s.n+np.arange(k)[:, None]*m
        for j in range(0, m-2, 2): s.F.append(b+np.array([[j, j+1, j+3, j+2]]))
        s.n += k*m
    def leaves(s, p, d, up, ln, wd, nrm, c, leaf=1., curl=.0):
        """pointed leaves: 3 rungs. p base, d direction, up approximate normal"""
        w = unit(np.cross(d, up))*wd[:, None]*.5; u = unit(np.cross(w, d)); ln = ln[:, None]; e = p+d*ln-u*curl*ln
        s.quads(np.stack([p-w*.25, p+w*.25, p+d*ln*.45-w, p+d*ln*.45+w, e-w*.12, e+w*.12], 1), nrm, c, leaf)
    def tube(s, pts, r, col, seg=7):
        pts = np.asarray(pts, float); t = unit(np.gradient(pts, axis=0)); u = unit(np.cross(t, [.13, .99, .07])); w = np.cross(t, u); a = np.linspace(0, 2*np.pi, seg+1); ring = u[:, None]*np.cos(a)[None, :, None]+w[:, None]*np.sin(a)[None, :, None]
        X = pts[:, None]+ring*np.asarray(r)[:, None, None]
        ph = s.r.uniform(0, 9)
        for j in range(seg):
            v = np.stack([X[:-1, j], X[:-1, j+1], X[1:, j], X[1:, j+1]], 1); n = np.stack([ring[:-1, j], ring[:-1, j+1], ring[1:, j], ring[1:, j+1]], 1); q = v.reshape(-1, 3); ro = max(float(np.max(r)), .02); an = np.array([[j, j+1, j, j+1]])*1.9+ph; g = 1+.34*noise3(q*[1, 1, .28], .22/ro, 5, 3).reshape(-1, 4)+.13*np.sin(an); s.quads(v, n, np.clip(np.asarray(col)[None, None]*g[..., None], .01, 1), 0.)
    def skeleton(s, root, A, step, di, dk, iters=160, wig=.18, tropism=(0, 0, .12)):
        """space colonisation: grow from polyline root towards attraction points A"""
        X = [np.array(p, float) for p in root]; par = [-1]+list(range(len(root)-1)); alive = np.ones(len(A), bool)
        for _ in range(iters):
            d, i = cKDTree(np.array(X)).query(A[alive]); 
            k = d < di
            if not k.any(): break
            idx = np.where(alive)[0]; dirs = unit(A[idx[k]]-np.array(X)[i[k]]); acc = np.zeros((len(X), 3)); np.add.at(acc, i[k], dirs); g = np.where(np.abs(acc).sum(1) > 0)[0]
            nd = unit(unit(acc[g])+np.array(tropism)+s.r.normal(0, wig, (len(g), 3))); new = np.array(X)[g]+nd*step; far = cKDTree(np.array(X)).query(new)[0] > step*.45
            if not far.any(): break
            par += list(g[far]); X += list(new[far]); d2 = cKDTree(new).query(A[idx])[0]; alive[idx[d2 < dk]] = False
        X = np.array(X); par = np.array(par); w = np.zeros(len(X)); ch = np.zeros(len(X), int); np.add.at(ch, par[1:], 1); w[ch == 0] = 1.
        for i in range(len(X)-1, 0, -1): w[par[i]] += w[i]
        return X, par, w, ch
    def limbs(s, X, par, w, r0, rmin, col, ex=.45, seg=6):
        r = np.maximum(r0*(w/w[0])**ex, rmin); kids = [[] for _ in X]; [kids[p].append(i) for i, p in enumerate(par) if p >= 0]; st = [(0, None)]
        while st:
            i, p = st.pop(); ch = [i] if p is None else [p, i]
            while kids[i]:
                b = max(kids[i], key=lambda k: w[k]); st += [(k, i) for k in kids[i] if k != b]; ch.append(b); i = b
            if len(ch) > 1:
                q = X[ch].copy(); rr = r[ch].copy(); rr[0] = min(rr[0], rr[1]*1.25)
                if len(q) > 3: q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
                s.tube(q, rr, col, seg if rr[0] > .03 else 4)
        return r
    def obj(s, m):
        V = np.concatenate(s.V); V *= np.array([min(1, .485*s.W/np.abs(V[:, 0]).max())]*2+[min(1, .985*s.H/V[:, 2].max())]); F = np.concatenate(s.F); me = bpy.data.meshes.new('p'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32)*4)
        for k, d, t in (('col', np.c_[np.concatenate(s.C), np.ones(len(V))], 'FLOAT_COLOR'), ('nrm', np.concatenate(s.N), 'FLOAT_VECTOR'), ('leaf', np.concatenate(s.L), 'FLOAT')):
            a = me.attributes.new(k, t, 'POINT'); a.data.foreach_set({'FLOAT_COLOR': 'color', 'FLOAT_VECTOR': 'vector', 'FLOAT': 'value'}[t], np.clip(d, -1, 1).astype(np.float32).ravel())
        me.update(); me.validate(); me.materials.append(m); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o); return o
def ball(r, n): return unit(r.normal(size=(n, 3)))*r.random((n, 1))**(1/3)
def puff(p, cen, lobe, d, a=.35, b=.75):                  # lighting normal: lobe + crown + own leaf direction
    return unit(unit(p-cen)*a+unit(p-lobe)*b+d*.45)
def tint(r, base, k, dv=.22, dh=.08):
    c = np.array(base)[None]*(1+r.normal(0, dv, (k, 1))); c[:, 0] *= 1+r.normal(0, dh, k); c[:, 2] *= 1+r.normal(0, dh, k); return np.clip(c, .002, 1)

def broad(seed, W, H, street=False):
    """London plane (tall mottled trunk, billowing dome) or a smaller street lime (egg-shaped crown)"""
    s = Plant(seed); r = s.r; hb = H*(.24 if street else .22); nl = 15 if street else 26; R = W*.47; lean = r.uniform(-.4, .4, 2); root = [np.array([lean[0]*t*t+.12*math.sin(t*5+seed), lean[1]*t*t, t*hb]) for t in np.linspace(0, 1, 7)]
    a = np.arange(nl)*2.39996+r.uniform(0, 6); h = 1-1.9*(np.arange(nl)+.5)/nl; q = np.sqrt(1-h**2)*r.uniform(.8, 1.08, nl); q[::7] *= .3; ctr = np.c_[lean[0]+q*R*.68*np.cos(a), lean[1]+q*R*.68*np.sin(a), H*.61+h*H*.25*r.uniform(.85, 1.1, nl)]; rad = np.minimum(R*r.uniform(.28, .42, nl), (H-ctr[:, 2])*1.15)      # lobes on an egg-shaped shell
    A = np.concatenate([c+ball(r, 170)*[e, e, e*.8] for c, e in zip(ctr, rad)]); A = A[noise3(A, .30, seed) > -.40]; st = W/28
    X, par, w, ch = s.skeleton(root, A, st, st*20, st*1.35, wig=.2, tropism=(0, 0, .05)); s.limbs(X, par, w, .20 if street else .42, .010, (.13, .115, .09) if street else (.27, .255, .20), ex=.48)
    tips = X[(w <= 7) & (X[:, 2] > hb*1.12)]; k = max(20, min(90, int(230000/len(tips)))); Q = np.repeat(tips, k, 0)+r.normal(0, st*.62, (len(tips)*k, 3)); ld = np.concatenate([np.argmin((((c[:, None, :]-ctr)/rad[:, None])**2).sum(-1), 1) for c in np.array_split(Q, 24)]); lob = ctr[ld]-[0, 0, 1]*rad[ld][:, None]*.25; D = unit(unit(Q-lob)*.5+r.normal(0, .7, Q.shape)+[0, 0, -.15])
    c = tint(r, (.070, .118, .024) if street else (.082, .120, .030), len(Q), .26, .10); y = r.random(len(Q)) < .06; c[y] = c[y]*[2.1, 1.6, 1.]; c = c*(1+.26*noise3(Q, .35, seed+3)[:, None]); lf = .8 if street else 1.15
    s.leaves(Q, D, unit(Q-lob)+r.normal(0, .8, Q.shape), r.uniform(.12, .20, len(Q))*lf, r.uniform(.09, .14, len(Q))*lf, puff(Q, np.array([lean[0], lean[1], H*.45]), lob, D), np.clip(c, .003, 1)); return s
def bush(seed, W, H, kind):
    s = Plant(seed); r = s.r; base = [(.050, .085, .026), (.058, .098, .030), (.075, .110, .034), (.050, .090, .028)][kind]; nl = 9; a = np.arange(nl)*2.39996; q = np.sqrt((np.arange(nl)+.3)/nl); ctr = np.c_[q*W*.33*np.cos(a), q*W*.33*np.sin(a), H*(.56-.36*q**2)*r.uniform(.75, 1.15, nl)]; ctr = np.r_[ctr, np.c_[W*.27*np.cos(a), W*.27*np.sin(a), H*r.uniform(.10, .22, nl)]]; rad = np.minimum(W*r.uniform(.14, .21, 2*nl), (H*.99-ctr[:, 2])); A = np.concatenate([c+ball(r, 150)*e for c, e in zip(ctr, rad)]); A = A[A[:, 2] > -.02]
    root = [np.array([0, 0, z]) for z in (-.05, -.02, .01)]; X, par, w, ch = s.skeleton(root, A, .07, 3., .085, wig=.3); s.limbs(X, par, w, .035, .0035, (.17, .125, .09), seg=4); tips = X[(w <= 9) & (X[:, 2] > -.02)]; k = [22, 34, 26, 22][kind]; Q = np.repeat(tips, k, 0)+r.normal(0, .040, (len(tips)*k, 3)); ld = np.concatenate([np.argmin(((c[:, None]-ctr)**2).sum(-1), 1) for c in np.array_split(Q, 10)]); lob = ctr[ld]-[0, 0, .1]; D = unit(unit(Q-lob)*.7+r.normal(0, .6, Q.shape)+[0, 0, .25*(kind in (1, 2))]); n = len(Q)
    c = tint(r, base, n, .25, .08)*(1+.25*noise3(Q, 1.8, seed)[:, None]); ln = r.uniform(*[(.040, .065), (.045, .075), (.05, .09), (.045, .075)][kind], n); wd = ln*[.52, .14, .16, .45][kind]
    if kind in (2, 3):
        fl = (r.random(n) < (.32 if kind == 2 else .60)*np.clip(.75+1.3*noise3(Q, 1.3, seed+9), 0, 1.4)) & (((Q-ctr[ld])**2).sum(1)**.5 > rad[ld]*.55); m = int(fl.sum()); c[fl] = tint(r, (.62, .56, .50) if kind == 2 else (.48, .05, .16), m, .16, .12); ln[fl] *= .55 if kind == 2 else .72; wd[fl] = ln[fl]*.8
    s.leaves(Q, D, unit(Q-lob)+r.normal(0, .7, Q.shape), ln, wd, puff(Q, np.array([0, 0, H*.25]), lob, D), np.clip(c, .003, 1)); return s
KINDS = {'plane': (16., 18., broad), 'lime': (8.4, 11., lambda s, W, H: broad(s, W, H, True)), 'shrub': (2.6, 1.7, lambda s, W, H: bush(s, W, H, s % 4))}

if __name__ == '__main__':
    reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = False; s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.transmission_bounces = 2; s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); c.type = 'ORTHO'; co.rotation_euler = (math.pi/2, 0, 0); s.camera = co
    def material(mode):
        m = bpy.data.materials.new(mode); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; out = N('ShaderNodeOutputMaterial')
        def at_(k): a = N('ShaderNodeAttribute'); a.attribute_name = k; return a
        if mode == 'col':
            a = at_('col'); d = N('ShaderNodeBsdfDiffuse'); L(a.outputs['Color'], d.inputs[0]); tr = N('ShaderNodeBsdfTranslucent'); L(a.outputs['Color'], tr.inputs[0]); mx = N('ShaderNodeMixShader'); f = N('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = .35; L(at_('leaf').outputs['Fac'], f.inputs[0]); L(f.outputs[0], mx.inputs[0]); L(d.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
        else:
            a = at_(mode); e = N('ShaderNodeEmission'); L(a.outputs['Vector' if mode == 'nrm' else 'Fac'], e.inputs[0]); L(e.outputs[0], out.inputs[0])
            if mode == 'nrm':                              # pack to 0..1, view space (camera looks along +Y): x, z, -y; faces turned away are flipped
                vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = vm.inputs[2].default_value = (.5,)*3; L(a.outputs['Vector'], vm.inputs[0]); L(vm.outputs[0], e.inputs[0])
        return m
    MT = {k: material(k) for k in ('col', 'nrm', 'leaf')}
    def rend(o, k, w_, h_, spp):
        o.data.materials[0] = MT[k]; s.cycles.samples = spp; s.render.resolution_x, s.render.resolution_y = w_, h_; f = RAW+f'/_fol{os.getpid()}.exr'; s.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f, check_existing=False); a = np.empty(w_*h_*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(f); return a.reshape(h_, w_, 4)[::-1].copy()
    def down(a, n): 
        ch = [np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((n, n), Image.LANCZOS)) for k in range(a.shape[-1])]; return np.stack(ch, -1)
    def fill(c, a):                                       # push colour outwards into transparent texels (premultiplied blur pyramid)
        o = c.copy(); w0 = a[..., None]; done = np.clip(a*4, 0, 1)[..., None]; acc = c*done; tot = done.copy()
        for sg in (1.5, 4, 12, 40, 120):
            k = 1-np.clip(tot, 0, 1); b = np.stack([gaussian_filter(c[..., i]*a, sg) for i in range(c.shape[-1])], -1)/np.maximum(gaussian_filter(a, sg), 1e-5)[..., None]; q = np.clip(gaussian_filter(a, sg)*30, 0, 1)[..., None]; acc += b*k*q; tot += k*q
        return acc/np.maximum(tot, 1e-5)
    srgb = lambda x: np.where(x <= .0031308, x*12.92, 1.055*np.clip(x, 0, None)**(1/2.4)-.055); nk = len(KINDS); AC = np.zeros((nk*CELLPX, 4*CELLPX, 4), np.float32); AN = np.zeros_like(AC); cache = os.path.join(RAW, 'foliage.npz')
    if ONLY and os.path.exists(cache): z = np.load(cache); AC, AN = z['c'], z['n']
    for row, (k, (W, H, fn)) in enumerate(KINDS.items()):
        if ONLY and k not in ONLY.split(','): continue
        hp = 1024; wp = max(256, min(1024, round(hp*W/H/4)*4)); c.ortho_scale = max(W, H)
        if wp/hp < W/H: hp = round(wp*H/W)
        for v in range(4):
            p = fn(100+row*40+v, W, H); p.W, p.H = W, H; o = p.obj(MT['col']); co.location = (0, -60, H/2); c.clip_end = 200
            A = rend(o, 'col', wp, hp, SPP); B = rend(o, 'nrm', wp, hp, 24); D = rend(o, 'leaf', wp, hp, 24); print(k, v, 'faces', len(o.data.polygons), 'cover', round(float(A[..., 3].mean()), 3), 'edges', [round(float(q.max()), 2) for q in (A[0, :, 3], A[:, 0, 3], A[:, -1, 3])], flush=True)
            A, B, D = [down(q, CELLPX) for q in (A, B, D)]; a = np.clip(A[..., 3], 0, 1); al = np.maximum(a, 1e-3)[..., None]; col = np.clip(A[..., :3]/al, 0, 1); nn = B[..., :3]/al*2-1; tr = D[..., :1]/al
            nn = np.stack([nn[..., 0], nn[..., 2], -nn[..., 1]], -1); nn[..., 2] = np.abs(nn[..., 2])*.8+.25; nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-4)
            a2 = np.clip(a*1.35, 0, 1); m = 3; edge = np.ones_like(a); edge[:2] = edge[:, :m] = edge[:, -m:] = 0; edge[-1:] = 1; a2 = a2*edge; col = fill(col, a); nn = fill(nn, a); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)+1e-6; tr = fill(tr, a)
            sl = (slice(row*CELLPX, (row+1)*CELLPX), slice(v*CELLPX, (v+1)*CELLPX)); AC[sl] = np.concatenate([col, a2[..., None]], -1); AN[sl] = np.concatenate([nn*.5+.5, np.clip(tr, 0, 1)], -1); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    np.savez(cache, c=AC, n=AN); C8 = np.concatenate([srgb(AC[..., :3]), AC[..., 3:]], -1); u8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8)
    Image.fromarray(u8(C8)).save(OUT+'/foliage_c.webp', quality=78, method=6, exact=True, alpha_quality=80); Image.fromarray(u8(AN)).save(OUT+'/foliage_n.webp', quality=70, method=6, exact=True, alpha_quality=50)
    json.dump({'cell': [.25, 1/nk], 'kinds': {k: {'row': i, 'views': 4, 'w': W, 'h': H} for i, (k, (W, H, _)) in enumerate(KINDS.items())}}, open(OUT+'/foliage.json', 'w'), separators=(',', ':'))
    im = Image.fromarray(u8(C8)); bg = Image.new('RGBA', im.size, (150, 165, 185, 255)); bg.alpha_composite(im); os.makedirs(SH, exist_ok=True); bg.convert('RGB').save(SH+'/fol.png'); Image.fromarray(u8(AN[..., :3])).save(SH+'/fol_n.png'); print([os.path.getsize(OUT+f'/foliage_{q}.webp') for q in 'cn'])
