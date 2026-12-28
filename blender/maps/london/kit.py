"""Mesh collector and architectural kit: textured quads per (material, track chunk), baked sun/sky visibility, houses, lathes, towers.
Walls run a -> b with the outside on the right hand; `band` = 'sheet.band' of the facade atlas."""
from layout import *
import json
TEX = os.path.join(RAW, 'tex'); BANDS = json.load(open(f'{TEX}/bands.json')); CHUNK = 220; ST = 16.
SW = {k: ((i+.5)/16, .5/16) for i, k in enumerate(('iron', 'white', 'red', 'blue', 'sky', 'gold', 'stone', 'green', 'rubber', 'glass', 'granite', 'lead', 'teal', 'wood', 'yellow', 'globe'))}      # palette row of the street atlas
def image(f, srgb=True): im = bpy.data.images.load(f'{TEX}/{f}.png', check_existing=True); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im
def tmat(name, tex, nrm=True, rough=None, mask=False, nk=1., spec=.4):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, rough=rough or .8); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = spec; L = nt.links.new
    def img(f, s=True): t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(f, s); return t
    c = img(tex+'_c'); L(c.outputs[0], b.inputs['Base Color'])
    if mask: q = nt.nodes.new('ShaderNodeMath'); q.operation = 'ROUND'; L(c.outputs[1], q.inputs[0]); L(q.outputs[0], b.inputs['Alpha'])
    if nrm: n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = nk; L(img(tex+'_n', False).outputs[0], n.inputs[1]); L(n.outputs[0], b.inputs['Normal'])
    if rough is None: s = nt.nodes.new('ShaderNodeSeparateColor'); L(img(tex+'_r', False).outputs[0], s.inputs[0]); L(s.outputs[1], b.inputs['Roughness']); L(s.outputs[2], b.inputs['Metallic'])
    return m
V2 = lambda p: np.asarray(p, float)[:2]
class Builder:
    def __init__(s): s.d = {}; s.far = False; s.key = None
    def quad(s, m, pts, uv, sky=1., sun=None, smooth=False):
        """convex polygon; sun None = bake later"""
        n = len(pts); P_ = np.array(pts, float).reshape(n, 3); k = s.key if s.key is not None else 'F' if s.far else int(tree.query(P_[:, :2].mean(0))[1])//CHUNK
        d = s.d.setdefault((m, k), dict(V=[], U=[], S=[], N=[], F=[], sm=[], n=0)); d['V'].append(P_); d['U'].append(np.array(uv, float).reshape(n, 2)); d['S'].append(np.stack([np.full(n, np.nan if sun is None else sun), np.broadcast_to(sky, n).astype(float)], 1)); d['F'].append(tuple(range(d['n'], d['n']+n))); d['sm'].append(smooth); d['n'] += n
    def grid(s, m, V, F, U, sky=1., sun=None, smooth=True):
        for f in F: s.quad(m, [V[i] for i in f], [U[i] for i in f], sky if not hasattr(sky, '__len__') else [sky[i] for i in f], sun, smooth)
    # ---- walls
    def wall(s, band, a, b, z0, z1=None, u0=0., sky=1., rep=None, u1=None, zb=None):
        """vertical quad; z1 None = natural storey height; zb = z0 at b for sloping ground"""
        sh, bn = band.split('.'); v0, v1, h = BANDS[sh][bn]; e = .4/2048; z1 = z0+h if z1 is None else z1; L = math.dist(V2(a), V2(b)); u1 = u0+L if u1 is None else u1; a, b = V2(a), V2(b); zb = z0 if zb is None else zb; s0, s1 = sky if hasattr(sky, '__len__') else (sky, sky)
        s.quad(sh, [(*a, z0), (*b, zb), (*b, z1), (*a, z1)], [(u0/32, v0+e), (u1/32, v0+e), (u1/32, v1-e), (u0/32, v1-e)], (s0, s0, s1, s1)); return z1
    def tiled(s, band, a, b, z0, z1, u0=0., sky=1.):
        """repeat a storey vertically, cropping the last one"""
        sh, bn = band.split('.'); v0, v1, h = BANDS[sh][bn]; z = z0; e = .4/2048; L = math.dist(V2(a), V2(b)); a, b = V2(a), V2(b); s0, s1 = sky if hasattr(sky, '__len__') else (sky, sky)
        while z < z1-.02: t = min(h, z1-z); f = lambda q: s0+(s1-s0)*(q-z0)/(z1-z0); vt = v0+(v1-v0)*t/h-e; s.quad(sh, [(*a, z), (*b, z), (*b, z+t), (*a, z+t)], [(u0/32, v0+e), ((u0+L)/32, v0+e), ((u0+L)/32, vt), (u0/32, vt)], (f(z), f(z), f(z+t), f(z+t))); z += t
    def flat(s, band, q, z, sky=1.):
        """horizontal polygon textured with a blank band; z scalar or per point"""
        sh, bn = band.split('.'); v0, v1, h = BANDS[sh][bn]; q = [V2(p) for p in q]; zz = np.broadcast_to(z, len(q)); u = (q[1]-q[0])/max(1e-6, math.dist(q[0], q[1])); w = np.array([-u[1], u[0]]); s.quad(sh, [(*p, c) for p, c in zip(q, zz)], [((p-q[0])@u/32, v0+(v1-v0)*(.1+.8*np.clip(abs((p-q[0])@w)/12, 0, 1))) for p in q], sky)
    def box(s, band, c, t, hx, hy, z0, z1, top=True, sky=(.75, 1.), tb=None, taper=1., tile=True, bottom=False):
        t = V2(t)/np.linalg.norm(V2(t)); u = np.array([-t[1], t[0]]); c = V2(c); q = [c+t*a*hx+u*b*hy for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; uu = 0
        if taper == 1.:
            for i in range(4): (s.tiled if tile else s.wall)(band, q[i], q[(i+1) % 4], z0, z1, uu, sky); uu += math.dist(q[i], q[(i+1) % 4])
            q1 = q
        else: q1 = [c+(p-c)*taper for p in q]; [s.slope(band, q[i], q[(i+1) % 4], q1[(i+1) % 4], q1[i], z0, z1) for i in range(4)]
        if top: s.flat(tb or band, q1, z1)
        if bottom: s.flat(tb or band, q[::-1], z0, .4)
        return q
    def slope(s, band, a, b, c, d, z0, z1, u0=0., sky=1.):
        """a,b lower edge; c,d upper edge"""
        sh, bn = band.split('.'); v0, v1, h = BANDS[sh][bn]; a, b, c, d = map(V2, (a, b, c, d)); L = math.dist(a, b); t = (b-a)/max(L, 1e-6); H_ = min(1, math.hypot(z1-z0, math.dist((a+b)/2, (c+d)/2))/h); s.quad(sh, [(*a, z0), (*b, z0), (*c, z1), (*d, z1)] if math.dist(c, d) > 1e-4 else [(*a, z0), (*b, z0), (*c, z1)], [(u0/32, v0), ((u0+L)/32, v0), ((u0+(c-a)@t)/32, v0+(v1-v0)*H_), ((u0+(d-a)@t)/32, v0+(v1-v0)*H_)][:4 if math.dist(c, d) > 1e-4 else 3], sky)
    def ledge(s, band, a, b, z, h, p, sky=1., ends=True):
        """projecting course: front, top and underside"""
        a, b = V2(a), V2(b); L = math.dist(a, b); t = (b-a)/L; n = np.array([t[1], -t[0]])*p; sh, bn = band.split('.'); v0, v1, bh = BANDS[sh][bn]; v = v0+(v1-v0)*.30; dv = (v1-v0)*min(.4, h/bh); U_ = [(0, v), (L/32, v), (L/32, v+dv), (0, v+dv)]
        s.quad(sh, [(*(a+n), z), (*(b+n), z), (*(b+n), z+h), (*(a+n), z+h)], U_, sky); s.quad(sh, [(*(a+n), z+h), (*(b+n), z+h), (*b, z+h), (*a, z+h)], U_, sky); s.quad(sh, [(*a, z), (*b, z), (*(b+n), z), (*(a+n), z)], U_, .35*sky)
        if ends: e = p/32; s.quad(sh, [(*a, z), (*(a+n), z), (*(a+n), z+h), (*a, z+h)], [(0, v), (e, v), (e, v+dv), (0, v+dv)], sky); s.quad(sh, [(*(b+n), z), (*b, z), (*b, z+h), (*(b+n), z+h)], [(0, v), (e, v), (e, v+dv), (0, v+dv)], sky)
    # ---- plain coloured parts (palette of the street atlas)
    def pbox(s, col, c, t, hx, hy, z0, z1, taper=1., sky=1., top=True):
        t = V2(t)/np.linalg.norm(V2(t)); u = np.array([-t[1], t[0]]); c = V2(c); q = [c+t*a*hx+u*b*hy for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; q1 = [c+(p-c)*taper for p in q]; U_ = [SW[col]]*4
        for i in range(4): j = (i+1) % 4; s.quad('street', [(*q[i], z0), (*q[j], z0), (*q1[j], z1), (*q1[i], z1)], U_, sky)
        if top: s.quad('street', [(*p, z1) for p in q1], U_, sky)
    def beam(s, col, p, q, w, h=None, sky=1., up=(0, 0, 1), mat_='street', uv=None):
        """box section between two 3D points"""
        p, q = np.array(p, float), np.array(q, float); d = q-p; d /= np.linalg.norm(d); a = np.cross(d, up); a = np.cross(d, (1, 0, 0)) if np.linalg.norm(a) < .05 else a; a /= np.linalg.norm(a); b = np.cross(a, d); h = h or w; c = [a*w/2+b*h/2, -a*w/2+b*h/2, -a*w/2-b*h/2, a*w/2-b*h/2]
        for i in range(4): j = (i+1) % 4; s.quad(mat_, [p+c[i], p+c[j], q+c[j], q+c[i]], uv or [SW[col]]*4, sky)
    def lathe(s, band, c, prof, seg=16, sky=1., a0=0., a1=2*math.pi, smooth=True, k=1., rib=None):
        """revolve [(radius, z)] with a storey band wrapped around; band 'street.<colour>' = plain"""
        sh, bn = band.split('.'); c = V2(c); an = np.linspace(a0, a1, seg+1); d = np.c_[np.cos(an), np.sin(an)]
        if sh == 'street': v0 = v1 = SW[bn][1]; h = 1
        else: v0, v1, h = BANDS[sh][bn]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            l = min(1, math.hypot(r1-r0, z1-z0)/h) if rib is None else rib; R = max(r0, r1)*k
            for i in range(seg):
                U_ = [SW[bn]]*4 if sh == 'street' else [(R*an[i]/32, v0), (R*an[i+1]/32, v0), (R*an[i+1]/32, v0+(v1-v0)*l), (R*an[i]/32, v0+(v1-v0)*l)]; q = [(*(c+d[i]*r0), z0), (*(c+d[i+1]*r0), z0), (*(c+d[i+1]*r1), z1), (*(c+d[i]*r1), z1)]
                if r1 < 1e-3: q, U_ = q[:3], U_[:3]
                elif r0 < 1e-3: q, U_ = [q[0], q[2], q[3]], [U_[0], U_[2], U_[3]]
                s.quad(sh, q, U_, sky, None, smooth)
    # ---- buildings
    def house(s, a, b, z, rows, depth=12., roof='flat', side='stone.plain', ends=(True, True), base=1.5, u0=0., us=1., zb=None, ledges=(), rh=3.2, chim=0, rb='stone.mansard', col=None, reg=True, face=(False, False), pu=4., back=False):
        """front a -> b (outside right), rows = storeys from the ground up; returns the eaves height"""
        a, b = V2(a), V2(b); L = math.dist(a, b); t = (b-a)/L; n = np.array([t[1], -t[0]]); c, d = b-n*depth, a-n*depth; zt = z; H_ = sum(BANDS[r.split('.')[0]][r.split('.')[1]][2] for r in rows); f = lambda q: .62+.38*min(1, (q-z)/max(8, H_))
        g = min(z, z if zb is None else zb)-base; sh, bn = side.split('.'); s.wall(side if rows[0].split('.')[1] not in ('ware', 'rag', 'gothic') else rows[0], a, b, g, z, u0, .5)
        for k, r in enumerate(rows): z1 = s.wall(r, a, b, zt, None, u0, (f(zt), f(zt+3)), u1=u0+L*us); zt = z1
        for k, h_, p_ in ledges: zz = z+sum(BANDS[r.split('.')[0]][r.split('.')[1]][2] for r in rows[:k]); s.ledge(col or side, a, b, zz-h_, h_, p_)
        for e, p, q in ((0, d, a), (1, b, c)):                  # end walls: the street front turned round the corner, or a blank party wall
            if face[e]:
                zz = z; w = max(1, round(depth/pu))*pu; s.wall(side, p, q, g, z, u0, .5)
                for r in rows: zz = s.wall(r, p, q, zz, None, u0, (f(zz), f(zz+3)), u1=u0+w)
                for k, h_, p_ in ledges: zz = z+sum(BANDS[r.split('.')[0]][r.split('.')[1]][2] for r in rows[:k]); s.ledge(col or side, p, q, zz-h_, h_, p_)
            elif ends[e]: s.tiled(side, p, q, g, zt, 0, (.6, 1))
        if back == 'plain': s.tiled(side, c, d, g, zt, 0, (.6, 1))
        elif back:
            zz = z; s.wall(side, c, d, g, z, u0, .5)
            for r in rows: zz = s.wall(r, c, d, zz, None, u0, (f(zz), f(zz+3)))
        if roof == 'flat': s.flat('mark.lead', [a, b, c, d], zt-.7); top = zt
        elif roof == 'mansard': i, j = a-n*1.3, b-n*1.3; s.slope(rb, a-n*.25, b-n*.25, j, i, zt, zt+2.5, u0); i2, j2 = d+n*1.3, c+n*1.3; s.slope(rb, c+n*.25, d+n*.25, i2, j2, zt, zt+2.5, u0); s.flat('mark.lead', [i, j, j2, i2], zt+2.5); top = zt+2.5; v_ = BANDS[sh][bn]; [s.quad(sh, [(*p, z_) for p, z_ in q], [(0, v_[0]), (depth/32, v_[0]), (depth/32, v_[1]*.9+v_[0]*.1), (.04, v_[1]*.9+v_[0]*.1)], 1.) for q in ([(d+n*.25, zt), (a-n*.25, zt), (i, zt+2.5), (i2, zt+2.5)], [(b-n*.25, zt), (c+n*.25, zt), (j2, zt+2.5), (j, zt+2.5)])]
        elif roof == 'gable':                             # ridge parallel to the street
            m0, m1 = a-n*depth/2, b-n*depth/2; o = n*.35; s.slope(rb if rb != 'stone.mansard' else 'mark.lead', a+o, b+o, m1, m0, zt-.1, zt+rh, u0); s.slope('mark.lead', c-o, d-o, m0, m1, zt-.1, zt+rh); v = BANDS[sh][bn]; top = zt+rh
            for p, q, r_ in ((d, a, m0), (b, c, m1)): s.quad(sh, [(*p, zt), (*q, zt), (*r_, zt+rh)], [(0, v[0]), (depth/32, v[0]), (depth/64, v[1])], 1.)
        elif roof == 'front':                             # decorated gable facing the street (mansion blocks)
            w = L; k = 0; m = (a+b)/2; e = BANDS[sh][bn]; s.quad(sh, [(*(a+t*w*.12), zt), (*(b-t*w*.12), zt), (*(b-t*w*.22), zt+rh*.55), (*(m+t*w*.07), zt+rh), (*(m-t*w*.07), zt+rh), (*(a+t*w*.22), zt+rh*.55)], [(x/32, e[0]+(e[1]-e[0])*y) for x, y in ((0, 0), (w, 0), (w*.9, .5), (w*.6, 1), (w*.4, 1), (w*.1, .5))], 1.); s.slope('mark.lead', a, a, m-n*depth/2, m-n*depth/2, zt, zt); s.quad('mark', [(*a, zt), (*(m), zt+rh*.9), (*(m-n*depth), zt+rh*.9), (*d, zt)], [(0, BANDS['mark']['lead'][0]), (.2, BANDS['mark']['lead'][1]), (.5, BANDS['mark']['lead'][1]), (.5, BANDS['mark']['lead'][0])], 1.); s.quad('mark', [(*m, zt+rh*.9), (*b, zt), (*c, zt), (*(m-n*depth), zt+rh*.9)], [(0, BANDS['mark']['lead'][1]), (.2, BANDS['mark']['lead'][0]), (.5, BANDS['mark']['lead'][0]), (.5, BANDS['mark']['lead'][1])], 1.); s.quad(sh, [(*c, zt), (*d, zt), (*(m-n*depth), zt+rh*.9)], [(0, e[0]), (w/32, e[0]), (w/64, e[1])], 1.); top = zt+rh*.6
        for k in range(chim):                             # chimney stacks on the party walls
            p = (a if k == 0 else b)-n*depth*(.35 if roof == 'gable' else .22)+t*(.8 if k == 0 else -.8); zc = (zt+rh*.55 if roof == 'gable' else top)-1.; s.box('brick.plain', p, n, 1.3, .42, zt-.2 if roof == 'front' else zc, zc+2.9, True, 1.); [s.lathe('street.wood', p+n*q, [(.16, zc+2.9), (.13, zc+3.65)], 5) for q in (-.9, -.3, .3, .9)]
        if reg: occ_poly([a, b, c, d], top)
        return zt
    def corner(s, band, c, r0, z0, z1, seg=8): s.lathe(band, c, [(r0, z0), (r0, z1)], seg, smooth=seg > 9)
    # ---- output
    def flush(s, mats, sunfn=sunvis):
        out = []
        for (m, k), d in s.d.items():
            V, U_, C = [np.concatenate(d[q]) for q in 'VUS']; F = d['F']; nn = np.empty_like(V)
            for f in F: p = V[list(f)]; q = np.cross(p[1]-p[0], p[2]-p[0]); q = np.cross(p[2]-p[0], p[-1]-p[0]) if np.linalg.norm(q) < 1e-9 else q; nn[list(f)] = q/max(np.linalg.norm(q), 1e-9)
            q = np.isnan(C[:, 0]); 
            if q.any(): W_ = V[q]+nn[q]*1.3; C[q, 0] = sunfn(W_[:, 0], W_[:, 1], W_[:, 2]+.6) if k != 'F' else 1.
            nm = ('F_' if k == 'F' else '')+f'{m}_{k}'; o = mesh_obj(nm, V, F, [mats[m]], smooth=False); me = o.data; me.polygons.foreach_set('use_smooth', d['sm']); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); me.uv_layers.new(name='UVMap').data.foreach_set('uv', U_[li].astype(np.float32).ravel())
            a = me.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c = np.ones((len(V), 4), np.float32); c[:, :2] = np.clip(C, 0, 1); a.data.foreach_set('color', c.ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0
            if any(d['sm']):                               # merge smooth vertices with the same uv so that normals are shared
                bm = bmesh.new(); bm.from_mesh(me); vs = [v for v in bm.verts if any(f.smooth for f in v.link_faces)]; bmesh.ops.remove_doubles(bm, verts=vs, dist=1e-4); bm.to_mesh(me); bm.free()
            out.append(o)
        return out
