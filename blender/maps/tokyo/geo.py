"""Mesh soup in numpy: batches of loose quads per material, light and sky visibility baked per vertex, split into chunks along the track."""
from layout import *
import json
TEX = RAW+'/tex'; UVS = json.load(open(TEX+'/sign_uv.json')); a3 = lambda v: np.atleast_2d(np.asarray(v, float))
# ---- palette material: name -> (albedo, roughness, metal, emission)
PAL = dict(dark=((.03,.032,.036),.55,.3,0), black=((.008,.008,.01),.4,0,0), grey=((.22,.225,.23),.6,.2,0), lgrey=((.48,.49,.50),.6,.1,0), white=((.72,.72,.70),.5,0,0), conc=((.34,.33,.31),.85,0,0), roof=((.085,.09,.10),.9,0,0), steel=((.45,.46,.48),.38,.9,0), green=((.05,.20,.13),.5,0,0), jr=((.42,.50,.44),.6,.1,0),
    torii=((.62,.075,.02),.42,0,(.10,.010,.002)), toriiK=((.02,.018,.018),.5,0,0), wood=((.14,.075,.04),.7,0,0), woodL=((.36,.21,.10),.7,0,(.05,.022,.006)), kawara=((.07,.08,.095),.45,.1,0), plaster=((.68,.64,.56),.8,0,(.16,.10,.05)), stone=((.30,.29,.27),.9,0,0), bark=((.075,.055,.045),.9,0,0),
    tto=((.62,.12,.02),.5,0,(1.,.20,.025)), ttw=((.75,.65,.52),.5,0,(1.,.62,.28)), ttd=((.40,.08,.02),.5,0,(.50,.10,.014)), ttg=((.8,.7,.5),.5,0,(1.,.82,.50)), sky1=((.2,.25,.4),.5,0,(.10,.30,1.)), sky2=((.2,.15,.4),.5,0,(.42,.16,.95)), sky3=((.5,.6,.8),.5,0,(.55,.80,1.)), skyd=((.1,.1,.2),.5,0,(.05,.06,.22)),
    lwarm=((.8,.7,.5),.5,0,(1.,.70,.38)), lcool=((.8,.8,.8),.5,0,(.80,.92,1.)), sod=((.8,.5,.2),.5,0,(1.,.42,.08)), red=((.55,.03,.02),.4,0,0), lred=((.5,.02,.01),.4,0,(1.,.04,.02)), pink=((.5,.1,.3),.5,0,(1.,.10,.45)), cyan=((.1,.4,.5),.5,0,(.05,.80,1.)), blue=((.1,.2,.5),.5,0,(.10,.25,1.)), purp=((.3,.1,.5),.5,0,(.55,.12,1.)), lgreen=((.1,.5,.2),.5,0,(.10,1.,.40)), yell=((.6,.45,.05),.5,0,(1.,.68,.10)), orng=((.6,.25,.03),.5,0,(1.,.32,.04)),
    tyel=((.70,.46,.02),.3,0,0), tgrn=((.02,.22,.12),.3,0,0), tnav=((.012,.02,.055),.22,0,0), glass=((.015,.018,.022),.06,0,0), brw=((.75,.77,.80),.5,0,(.20,.22,.25)), c1=((.40,.05,.03),.6,0,0), c2=((.03,.12,.30),.6,0,0), c3=((.05,.25,.16),.6,0,0), c4=((.50,.26,.03),.6,0,0), c5=((.45,.45,.43),.6,0,0), paint=((.62,.61,.57),.55,0,0), yline=((.62,.36,.02),.6,0,0), sound=((.30,.36,.38),.6,.1,0), soundG=((.10,.17,.17),.5,.1,0), pinkp=((.55,.26,.32),.9,0,(.05,.016,.02)))
PK = {k: i for i, k in enumerate(PAL)}; pal = lambda k: np.array([(PK[k] % 8+.5)/8, (PK[k]//8+.5)/8])
def _img(name, a, nc=False):
    im = bpy.data.images.new(name, a.shape[1], a.shape[0]); im.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; b = np.ones((*a.shape[:2], 4), np.float32); b[..., :3] = a; im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im
def material(name, base=None, emis=None, mr=None, strength=1., rough=.8, metal=0., col=(.8,.8,.8), alpha=False):
    m = mat(name, col, metal, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = 0; L = nt.links.new
    def tx(i): k = nt.nodes.new('ShaderNodeTexImage'); k.image = i if not isinstance(i, str) else bpy.data.images.load(i); return k
    if base is not None: k = tx(base); L(k.outputs[0], b.inputs['Base Color'])
    if alpha: g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .45; L(k.outputs[1], g.inputs[0]); L(g.outputs[0], b.inputs['Alpha'])
    if emis is not None: L(tx(emis).outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = strength
    if mr is not None: s = nt.nodes.new('ShaderNodeSeparateColor'); L(tx(mr).outputs[0], s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    m.use_backface_culling = True; return m
def materials():
    sr = lambda x: np.where(x < .0031308, 12.92*x, 1.055*np.maximum(x, 1e-9)**(1/2.4)-.055); c, e, r = [np.zeros((64, 64, 3)) for _ in range(3)]; r[..., 0] = 1
    for k, i in PK.items(): y, x = i//8*8, i % 8*8; v = PAL[k]; c[y:y+8, x:x+8] = sr(np.array(v[0])); e[y:y+8, x:x+8] = sr(np.array(v[3]) if v[3] else np.zeros(3)); r[y:y+8, x:x+8] = (1, v[1], v[2])
    material('NeonPaint', _img('pal_c', c), _img('pal_e', e), _img('pal_r', r, True), 3.); material('WindowCity', TEX+'/city_c.png', TEX+'/city_e.png', None, 2.2, .55); material('WindowShop', TEX+'/shop_c.png', TEX+'/shop_e.png', None, 2.2, .5); material('NeonSign', None, TEX+'/sign_e.png', None, 3., .35, 0., (.02,.02,.022)); material('Pave', TEX+'/pave_c.png', None, None, 1, .42)
    for k, c_ in dict(Terrain=(.2,.17,.11), Road=(.05,.05,.05), Concrete=(.4,.38,.34), Steel=(.5,.5,.5), Curb=(.7,.7,.7), TunnelWall=(.4,.38,.34), Lamp=(1,.8,.5), White=(.78,.77,.74), Red=(.52,.03,.022), Dark=(.02,.02,.022)).items(): mat(k, c_)
class Geo:
    def __init__(s): s.B = []; s.lamps = []; s.boxes_h = []
    def quads(s, m, V, uv=None, col=None, tag=None, nrm=None, cd=None, lit=None):
        """V (n,4,3) counter-clockwise from outside; uv (n,4,2) or palette name; lit = extra artificial light; cd = full COLOR_0 override"""
        V = np.asarray(V, float).reshape(-1, 4, 3); n = len(V)
        if not n: return
        if col is not None: uv = np.broadcast_to(np.stack([pal(c) for c in col])[:, None] if not isinstance(col, str) else pal(col), (n, 4, 2))
        s.B.append(dict(m=m, V=V, uv=np.zeros((n, 4, 2)) if uv is None else np.broadcast_to(np.asarray(uv, float), (n, 4, 2)), tag=tag, nrm=nrm, cd=cd, lit=lit))
    def box(s, col, C, H, yaw=0., m='NeonPaint', taper=1., faces='xXyYzZ', tag=None, lit=None, uv=None):
        """boxes: centre (n,3), half size (n,3), yaw; open faces can be left out"""
        C, H = a3(C), a3(H); n = max(len(C), len(H), np.size(yaw)); C = np.broadcast_to(C, (n, 3)); H = np.broadcast_to(H, (n, 3)); yaw = np.broadcast_to(yaw, n); ca, sa = np.cos(yaw), np.sin(yaw); tp = np.broadcast_to(taper, n)
        def p(a, b, c): k = np.where(c > 0, tp, 1.); x, y = a*H[:, 0]*k, b*H[:, 1]*k; return np.stack([C[:, 0]+x*ca-y*sa, C[:, 1]+x*sa+y*ca, C[:, 2]+c*H[:, 2]], -1)
        Q = dict(y=[(-1,-1,-1), (1,-1,-1), (1,-1,1), (-1,-1,1)], X=[(1,-1,-1), (1,1,-1), (1,1,1), (1,-1,1)], Y=[(1,1,-1), (-1,1,-1), (-1,1,1), (1,1,1)], x=[(-1,1,-1), (-1,-1,-1), (-1,-1,1), (-1,1,1)], Z=[(-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)], z=[(-1,1,-1), (1,1,-1), (1,-1,-1), (-1,-1,-1)])
        for f in faces: s.quads(m, np.stack([p(*q) for q in Q[f]], 1), uv, col, tag, None, None, lit)
    def beam(s, col, A, B, r, r1=None, sides=4, m='NeonPaint', tag=None, lit=None, rot=.25):
        """prisms without caps from A to B"""
        A, B = a3(A), a3(B); n = max(len(A), len(B)); A = np.broadcast_to(A, (n, 3)); B = np.broadcast_to(B, (n, 3)); r = np.broadcast_to(r, n)[:, None]; r1 = r if r1 is None else np.broadcast_to(r1, n)[:, None]; t = B-A; t = t/np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); ref = np.where(np.abs(t[:, 2:]) > .95, [[1., 0, 0]], [[0, 0, 1.]]); u = np.cross(t, ref); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u)
        d = [u*math.cos(2*math.pi*(k+rot*2)/sides)+w*math.sin(2*math.pi*(k+rot*2)/sides) for k in range(sides+1)]
        for k in range(sides): s.quads(m, np.stack([A+d[k]*r, A+d[k+1]*r, B+d[k+1]*r1, B+d[k]*r1], 1)[:, ::-1], None, col, tag, None if sides < 5 else np.stack([d[k], d[k+1], d[k+1], d[k]], 1)[:, ::-1], None, lit)
    def poly(s, col, pts, r, **k): p = a3(pts); s.beam(col, p[:-1], p[1:], r, **k)
    def wall(s, m, p0, p1, z0, z1, uv, tag=None, lit=None):
        """vertical quads seen from the right-hand side of p0->p1 (outward normal = (p1-p0) x up); uv = (u0,v0,u1,v1) arrays"""
        p0, p1 = a3(p0), a3(p1); n = max(len(p0), len(p1), np.size(z0), np.size(z1)); z0, z1 = np.broadcast_to(z0, n), np.broadcast_to(z1, n); p0 = np.broadcast_to(p0[:, :2], (n, 2)); p1 = np.broadcast_to(p1[:, :2], (n, 2)); u0, v0, u1, v1 = [np.broadcast_to(np.asarray(v, float), n) for v in uv]
        s.quads(m, np.stack([np.c_[p0, z0], np.c_[p1, z0], np.c_[p1, z1], np.c_[p0, z1]], 1), np.stack([np.c_[u0, v0], np.c_[u1, v0], np.c_[u1, v1], np.c_[u0, v1]], 1), None, tag, None, None, lit)
    def sign(s, k, c, t, hw, z0, z1, thick=.0, side='dark', both=False, tag=None):
        """illuminated panel: c centre xy, t unit direction left->right seen from the front; box behind it if thick"""
        c = np.asarray(c, float)[:2]; t = np.asarray(t, float)[:2]; n = np.array([t[1], -t[0]]); f = c+n*thick/2; s.wall('NeonSign', f-t*hw, f+t*hw, z0, z1, UVS[k], tag)
        if both: b = c-n*thick/2; s.wall('NeonSign', b+t*hw, b-t*hw, z0, z1, UVS[k], tag)
        if thick: s.box(side, [[*c, (z0+z1)/2]], [[hw+.04, thick/2-.01, (z1-z0)/2+.04]], math.atan2(t[1], t[0]), faces='xXzZ' if both else 'xXzZY', tag=tag)
    def strip(s, m, i, prof, uvw=None, cdf=None, tag=None, flip=False, smooth=False, uvs=1., cons=None, col=None):
        """sweep [(lat, z)] along consecutive sample indices i; visible from the side where the profile runs right->left (flip reverses)"""
        i = np.asarray(i); L = np.array(prof, float); p = np.stack([at(i, np.full(len(i), l), z) for l, z in L], 1); d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; k = len(L); V = np.stack([p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]], 2); sd = i*DS
        U = np.zeros((len(i)-1, k-1, 4, 2)); u = d if uvw is None else np.asarray(uvw, float); U[:, :, (0, 3), 0] = u[:-1, None]; U[:, :, (1, 2), 0] = u[1:, None]; U[:, :, (0, 1), 1] = sd[:-1, None, None]*uvs; U[:, :, (2, 3), 1] = sd[1:, None, None]*uvs; nr = None
        if smooth:
            q = np.roll(p, -1, 1)-p; q[:, -1] = q[:, -2]; q0 = np.roll(q, 1, 1); q0[:, 0] = q[:, 0]; q = q+q0; tt = T[i % N][:, None]; vn = np.cross(q, np.broadcast_to(tt, q.shape)); vn /= np.linalg.norm(vn, axis=-1, keepdims=True)+1e-9; nr = np.stack([vn[:-1, :-1], vn[:-1, 1:], vn[1:, 1:], vn[1:, :-1]], 2)*(-1 if flip else 1)
        cd = None if cdf is None else (lambda c: np.stack([c[:-1, :-1], c[:-1, 1:], c[1:, 1:], c[1:, :-1]], 2).reshape(-1, 4, 4))(cdf(i, L))
        f = (lambda a: a.reshape(-1, 4, a.shape[-1])[:, ::-1]) if flip else (lambda a: a.reshape(-1, 4, a.shape[-1])); s.quads(m, f(V), f(U), col, tag, None if nr is None else f(nr), None if cd is None else (cd[:, ::-1] if flip else cd))
    def lamp(s, P_, I=1., h=8.): P_ = a3(P_); s.lamps.append(np.c_[P_, np.broadcast_to(I, len(P_)), np.broadcast_to(h, len(P_))])
    def blocker(s, c, half, yaw, z): s.boxes_h.append((c[0], c[1], half[0], half[1], yaw, z))
    # ------------------------------------------------------------ baking
    def bake_setup(s, GH, gx, gy, cell):
        s.GH, s.g0, s.cell = GH, (gx[0], gy[0]), cell; X, Y = np.meshgrid(gx, gy, indexing='ij'); H = GH.copy()
        for cx, cy, hx, hy, yw, z in s.boxes_h:
            r = math.hypot(hx, hy)+cell; i0, i1 = np.clip(((cx-r-gx[0])/cell, (cx+r-gx[0])/cell), 0, len(gx)-1).astype(int); j0, j1 = np.clip(((cy-r-gy[0])/cell, (cy+r-gy[0])/cell), 0, len(gy)-1).astype(int); dx, dy = X[i0:i1+1, j0:j1+1]-cx, Y[i0:i1+1, j0:j1+1]-cy; c, sn = math.cos(yw), math.sin(yw); k = (np.abs(dx*c+dy*sn) <= hx) & (np.abs(-dx*sn+dy*c) <= hy); H[i0:i1+1, j0:j1+1] = np.where(k, np.maximum(H[i0:i1+1, j0:j1+1], z), H[i0:i1+1, j0:j1+1])
        s.H = H; s.L = np.concatenate(s.lamps); s.lt = cKDTree(s.L[:, :3])
    def smp(s, x, y): return map_coordinates(s.H, [(x-s.g0[0])/s.cell, (y-s.g0[1])/s.cell], order=0, mode='nearest')
    def light(s, p, n, k=14, R=48.):
        """artificial light at points p with normals n: inverse square from the lamps, 1 = straight below a lamp"""
        d, i = s.lt.query(p, k=min(k, len(s.L)), distance_upper_bound=R); ok = np.isfinite(d); i = np.where(ok, i, 0); L = s.L[i]; v = L[..., :3]-p[:, None]; d = np.where(ok, np.maximum(d, 1.), 1e9); c = (v*n[:, None]).sum(-1)/d; a = L[..., 3]*np.clip(c*.85+.15, 0, 1)*(L[..., 4]/np.maximum(d, L[..., 4]*.55))**2*np.clip(1.25-d/R*1.25, 0, 1); return 1-np.exp(-np.where(ok, a, 0).sum(1)*1.1)
    def sky(s, p, n):
        o = np.zeros(len(p)); w = np.zeros(len(p)); q = p+n*3.
        for a in np.arange(8)*math.pi/4+.2:
            e = np.zeros(len(p)); c, sn = math.cos(a), math.sin(a)
            for d in (4, 9, 16, 26, 42, 70, 120): e = np.maximum(e, (s.smp(q[:, 0]+c*d, q[:, 1]+sn*d)-p[:, 2])/d)
            k = np.clip(.35+n[:, 0]*c+n[:, 1]*sn+n[:, 2]*.8, 0, None); o += k/(1+np.maximum(e, 0)**2); w += k
        return o/np.maximum(w, 1e-6)
    def moon(s, p, n):
        c, sn, t = math.cos(MOON_AZ), math.sin(MOON_AZ), math.tan(MOON_EL); v = np.ones(len(p)); q = p+n*2.5
        for d in np.geomspace(4, 260, 14): v = np.minimum(v, np.clip(.5+(q[:, 2]+d*t-s.smp(q[:, 0]+c*d, q[:, 1]+sn*d))/(d*.10+1), 0, 1))
        return v
    def export(s, path, chunk=240):
        from collections import defaultdict
        G_ = defaultdict(list); tot = 0
        for b in s.B:
            V = b['V']; c = V.mean(1); g = np.cross(V[:, 2]-V[:, 0], V[:, 3]-V[:, 1]); ln = np.linalg.norm(g, axis=1, keepdims=True); g = g/np.maximum(ln, 1e-9); nv = b['nrm'] if b['nrm'] is not None else np.repeat(g[:, None], 4, 1); far = b['tag'] and b['tag'].startswith('F')
            if b['cd'] is None:
                p, nn = V.reshape(-1, 3), nv.reshape(-1, 3)
                if far: cd = np.c_[np.ones((len(p), 3)), np.clip(.45-(p[:, 2]-5)/90, 0, .45)]
                else: cd = np.c_[s.moon(p, nn), s.sky(p, nn), np.ones(len(p)), s.light(p, nn)]
                if b['m'] in ('WindowCity', 'WindowShop'): cd[:, 3] *= .7
                if b['lit'] is not None: cd[:, 3] = np.maximum(cd[:, 3], np.broadcast_to(b['lit'], (len(V), 4)).ravel())
            else: cd = np.asarray(b['cd'], float).reshape(-1, 4)
            cd = cd.reshape(-1, 4, 4)
            if b['tag']: key = np.array([b['tag']]*len(V), object)
            else: key = np.array([f'{k//chunk}' for k in tree.query(c[:, :2])[1]], object)
            for k in np.unique(key): w = key == k; G_[(b['m'], k)].append((V[w], b['uv'][w], nv[w], cd[w], b['nrm'] is not None))
        obs = []
        for (m, k), L in sorted(G_.items(), key=lambda q: str(q[0])):
            V, U, NV, C = [np.concatenate([q[j] for q in L]).reshape(-1, d) for j, d in ((0, 3), (1, 2), (2, 3), (3, 4))]; n = len(V)//4; tot += n*2
            name = f'F_{m}_{k}' if k.startswith('F') else f'T_{k}' if m == 'Terrain' else f'{m}_{k}'; me = bpy.data.meshes.new(name); me.vertices.add(n*4); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); deg = np.abs(V.reshape(-1, 4, 3)[:, 3]-V.reshape(-1, 4, 3)[:, 0]).max(1) < 1e-6
            I = np.arange(n*4).reshape(-1, 4); lt = np.where(deg, 3, 4); li = np.concatenate([I[:, :3], np.where(deg, -1, I[:, 3])[:, None]], 1).ravel(); li = li[li >= 0]; me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li.astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt)[:-1]].astype(np.int32)); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv', U[li].astype(np.float32).ravel())
            a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.clip(C, 0, 1).astype(np.float32).ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; me.materials.append(bpy.data.materials[m])
            if any(q[4] for q in L): me.polygons.foreach_set('use_smooth', np.ones(n, bool)); me.normals_split_custom_set_from_vertices(NV.tolist())
            o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); obs.append(o)
        print('world tris', tot, 'meshes', len(obs)); save(path, obs)
def save(path, obs):
    for im in bpy.data.images: im.file_format = 'WEBP'
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=False, export_yup=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='WEBP', export_image_quality=int(os.environ.get('WQ', 78)))
