"""Mesh collector for the Seoul map: quads and swept strips per material, merged into chunks along the track, with the lamp bake in COLOR_0 alpha."""
from layout import *
from amap import *
from collections import defaultdict
GARAGE = 1590.; ENV = {'time': 'dusk', 'lamp': [1., .70, .42], 'lampI': 1.6, 'sun': [1., .62, .55], 'sunI': .4, 'neon': [-20, 535, 2210, 2310]}
reset(); BLK = 220; DRY = os.environ.get('DRY') == '1'          # DRY=1: geometry only, no light bake, textures or export
if DRY: bake = lambda V, Nn=None: np.zeros(len(V)); sunvis = lambda x, y, z: np.ones_like(np.atleast_1d(np.asarray(x, float)))
_PL = dict(Terrain=(.2,.17,.11), Road=(.05,.05,.05), Concrete=(.4,.38,.34), Steel=(.5,.5,.5), Curb=(.7,.7,.7), TunnelWall=(.4,.38,.34), Lamp=(1,.8,.5), White=(.78,.77,.74), Red=(.52,.03,.022), Dark=(.02,.02,.022))
#            colour, emission, roughness, normal, base roughness, emission strength
_TX = dict(WindowFacade=('facade', 'facade_e', 'facade_r', 'facade_n', .5, 2.4), NeonStreet=('street', 'street', None, None, .45, 2.4), WindowHanok=('hanok', 'hanok_e', None, None, .85, 2.4), Paving=('paving', None, None, None, .55, 0), WindowFar=('far', 'far_e', None, None, .35, 2.4))
def grade(c, e):
    """night grade of the facade atlas: walls a little darker, dim rooms dimmer, light falling off towards the floor"""
    from PIL import Image
    A, B = [np.asarray(Image.open(f'{TEX}/{f}.png').convert('RGB'), np.float32)/255 for f in (c, e)]; B = B**2.2; l = B.max(-1, keepdims=True); B = np.clip(B*l**.75*1.15*np.array([1.06, .98, .84], np.float32), 0, 1)
    h, w = A.shape[:2]; y0, gh, _, _ = FAC['gable']                # the block numbers are floodlit
    for k in range(4): f = lambda m, y: (slice(int(h-(y0+y[1])/64*h), int(h-(y0+y[0])/64*h)), slice(int((k*16+m[0])/64*w), int((k*16+m[1])/64*w))); q = f((1.7, 12.4), (.3, 10.9)); yy = np.linspace(1, .35, q[0].stop-q[0].start)[:, None, None]; B[q] = np.maximum(B[q], A[q]**2.2*.42*yy*np.array([1, .93, .8], np.float32))
    for f, q in ((c+'_g', A**1.12*.86), (e+'_g', B**(1/2.2))): Image.fromarray((q*255+.5).astype(np.uint8)).save(f'{TEX}/{f}.png')
    return c+'_g', e+'_g'
def M(n):
    m = bpy.data.materials.get(n)
    if m: return m
    if DRY: return mat(n, (.5, .5, .5))
    if n in _PL: return mat(n, _PL[n], .8 if n == 'Steel' else 0, .7)
    if n == 'NeonJet':                                     # water jets: rainbow light on streaks of spray, alpha blended, two-sided
        import colorsys; from PIL import Image; w, h = 512, 64; g = np.random.default_rng(4); x = np.arange(w)/w; c = np.array([colorsys.hsv_to_rgb(q % 1, .72, 1) for q in x]); s = np.clip(gaussian_filter1d(g.random(w), .6, mode='wrap')*2.6-1.0, 0, 1)*(.55+.45*np.sin(x*2*math.pi*13+g.random(w))); v = np.linspace(0, 1, h)[:, None]; al = np.clip(s, 0, 1)[None]*(1-v)**.6*.62*np.minimum(1, (1-v)*9)+.055*np.sin(math.pi*np.clip(v, 0, 1))**.5
        Image.fromarray((np.dstack([np.repeat(c[None], h, 0), np.clip(al, 0, 1)])[::-1]*255).astype(np.uint8), 'RGBA').save(TEX+'/jet.png'); m = mat(n, rough=.6); nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX+'/jet.png'); L = nt.links.new; L(t.outputs[0], b.inputs['Base Color']); L(t.outputs[0], b.inputs['Emission Color']); L(t.outputs[1], b.inputs['Alpha']); b.inputs['Emission Strength'].default_value = 1.4; m.surface_render_method = 'BLENDED'; return m
    c, e, r_, nr, ro, es = _TX[n]; m = mat(n, rough=ro); m.use_backface_culling = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    if n == 'WindowFacade': c, e = grade(c, e)
    def img(f, nc=False): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{TEX}/{f}.png', check_existing=True); t.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return t.outputs[0]
    L(img(c), b.inputs['Base Color'])
    if e: L(img(e), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es
    if r_: s = nt.nodes.new('ShaderNodeSeparateColor'); L(img(r_, True), s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    if nr: q = nt.nodes.new('ShaderNodeNormalMap'); L(img(nr, True), q.inputs['Color']); L(q.outputs[0], b.inputs['Normal'])
    return m
tri = lambda a: np.r_[a[:2], 0]/np.linalg.norm(a[:2])
Q = defaultdict(lambda: ([], [], [], [], []))              # (material, layer) -> V(4,3) UV(4,2) sky(4) lampk sun
MESH = []; KEEPL = []
def quad(m, p, uv=None, sky=(1, 1, 1, 1), lampk=1., sun=None, layer=''):
    """p 4 x 3 counter-clockwise seen from outside"""
    d = Q[(m.name, layer)]; d[0].append(np.asarray(p, float)); d[1].append(np.zeros((4, 2)) if uv is None else np.asarray(uv, float)); d[2].append(np.asarray(sky, float)*np.ones(4)); d[3].append(lampk); d[4].append(-1 if sun is None else sun)
def rect(m, a, b, z0, z1, uv, **k):
    """upright wall from a to b (xy), outside on the right of a->b; uv = (u0, v0, u1, v1)"""
    quad(m, [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])], **k)
def boxm(m, c, t, hx, hy, z0, z1, top=True, k=1., uv=None, bottom=False, **kw):
    """box centred on c, half sizes along t and its left normal"""
    t = np.asarray(t[:2], float); u = np.array([-t[1], t[0]]); q = [np.asarray(c[:2], float)+t*a*hx+u*b*hy for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; q1 = [np.asarray(c[:2], float)+(p-np.asarray(c[:2], float))*k for p in q]; uv = uv or (0, 0, 0, 0); U = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
    for i in range(4): j = (i+1) % 4; quad(m, [(*q[i], z0), (*q[j], z0), (*q1[j], z1), (*q1[i], z1)], U, **kw)
    if top: quad(m, [(*p, z1) for p in q1], U, **kw)
    if bottom: quad(m, [(*p, z0) for p in q[::-1]], U, **kw)
def raw_mesh(name, V, F, m, col, uv=None, nrm=None, smooth=True):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); me = bpy.data.meshes.new(name); k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32)*k); me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32)[F.ravel()].ravel())
    a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.asarray(col, np.float32).ravel()); me.color_attributes.render_color_index = 0; me.color_attributes.active_color_index = 0; me.materials.append(m); me.update(); me.validate()
    if nrm is not None: me.normals_split_custom_set_from_vertices(np.asarray(nrm).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); KEEPL.append(o); return o
def vnormals(V, F):
    n = np.zeros_like(V, float); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; f = np.cross(b-a, c-a); [np.add.at(n, F[:, k], f) for k in range(F.shape[1])]; return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def mesh(name, V, F, m, sun, sky, uv, smooth, b=None, up=False, lampk=1., keep=False, layer=''): MESH.append((name, np.asarray(V, float), np.asarray(F, int), m, sun, sky, uv, smooth, b, up, lampk, keep, layer))
WIDE = {'White', 'Dark', 'Concrete', 'Curb', 'NeonStreet', 'WindowFacade', 'WindowFar', 'Red', 'Lamp'}; wide = lambda n: 2*BLK if n in WIDE else BLK      # few triangles: twice as long, half the draw calls
def flush():
    """bake lamp light, split into track blocks, build the Blender meshes"""
    G = defaultdict(list)                                  # (material, block, smooth) -> (V, F, col, uv)
    for name, V, F, m, sun, sky, uv, smooth, b, up, lk, keep, layer in MESH:
        n = np.tile([0, 0, 1.], (len(V), 1)) if up else vnormals(V, F); al = bake(V, n)*lk if lk > 0 else 0*V[:, 0]; col = np.stack([sun, sky, np.ones(len(V)) if b is None else b, al], -1)
        if keep: raw_mesh(name, V, F, m, col, uv, n if smooth else None, smooth); continue
        i = int(tree.query(V.mean(0)[:2])[1])//wide(m.name) if not layer else layer; G[(m.name, i, smooth)].append((V, F, col, np.zeros((len(V), 2)) if uv is None else uv, n))
    for (mn, layer), (V, U, SK, LK, SU) in Q.items():
        V = np.array(V); U = np.array(U); SK = np.array(SK); LK = np.array(LK); SU = np.array(SU); c = V.mean(1); n = np.cross(V[:, 1]-V[:, 0], V[:, 2]-V[:, 0]); n2 = np.cross(V[:, 2]-V[:, 0], V[:, 3]-V[:, 0]); n = np.where(np.linalg.norm(n, axis=1, keepdims=True) > 1e-9, n, n2); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        X = V.reshape(-1, 3); far = layer.startswith('F_'); al = np.zeros(len(X)) if far else bake(X, np.repeat(n, 4, 0))*np.repeat(LK, 4); sv = np.where(np.repeat(SU, 4) >= 0, np.repeat(SU, 4), sunvis(X[:, 0], X[:, 1], X[:, 2]) if not far else 1.); blk = tree.query(c[:, :2])[1]//wide(mn)
        for b in np.unique(blk) if not layer else (layer,):
            k = np.where(blk == b)[0] if not layer else np.arange(len(V)); s = (k[:, None]*4+np.arange(4)).ravel(); F = np.arange(len(s)).reshape(-1, 4); G[(mn, 'F_far' if far else b, False)].append((X[s], F, np.stack([sv[s], SK.reshape(-1)[s], np.ones(len(s)), al[s]], -1), U.reshape(-1, 2)[s], np.repeat(n, 4, 0)[s]))
    J = defaultdict(list)
    for (mn, b, sm_), L in G.items(): J[(mn, b)].append((sm_, L))
    for (mn, b), PR in J.items():                          # explicit normals, so smooth and flat parts share a mesh
        V, F, C, U, Nn = [], [], [], [], []; k = 0
        for sm_, L in PR:
            for v, f, c, u, n in L:
                f = np.c_[f, f[:, 2]] if f.shape[1] == 3 else f
                if not sm_ and len(v) != f.size: g = f.ravel(); e1 = v[f[:, 1]]-v[f[:, 0]]; e2 = v[f[:, 2]]-v[f[:, 0]]; e3 = v[f[:, 3]]-v[f[:, 0]]; fn = np.cross(e1, e2)+np.cross(e2, e3); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9); v, c, u, n = v[g], c[g], u[g], np.repeat(fn, 4, 0); f = np.arange(len(g)).reshape(-1, 4)
                V.append(v); F.append(f+k); C.append(c); U.append(u); Nn.append(n); k += len(v)
        V, F, C, U, Nn = [np.concatenate(q) for q in (V, F, C, U, Nn)]; T3 = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T3 = T3[(T3[:, 0] != T3[:, 2]) & (T3[:, 1] != T3[:, 2])]; ar = np.linalg.norm(np.cross(V[T3[:, 1]]-V[T3[:, 0]], V[T3[:, 2]]-V[T3[:, 0]]), axis=1); T3 = T3[ar > 1e-7]
        raw_mesh(f'{b}_{mn}' if isinstance(b, str) else f'{mn}_{b}', V, T3, M(mn), C, U, Nn)
    return KEEPL
