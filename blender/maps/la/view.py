"""Preview renders: driver's-eye shots of the exported files (world.glb, props, scatter, foliage atlas) with stand-in materials.
usage: view.py out_prefix [i | i:lat:height:yawdeg | x,y,z>x,y,z] ... ; env RES=960x540 SPP=16 LENS=24 SCAT=radius"""
from layout import *
import json, sys
from collections import defaultdict
reset(); s = bpy.context.scene; O = os.environ.get
bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'world.glb'))
def attr(m, col, rough=.8, tex=None):
    m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; return nt, b
def simple(m):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; n = m.name.split('.')[0]; L = nt.links.new; N_ = nt.nodes.new
    def mix(f, a, c):
        k = N_('ShaderNodeMix'); k.data_type = 'RGBA'
        for i, v in ((0, f), (6, a), (7, c)):
            if isinstance(v, (tuple, float, int)): k.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) else v
            else: L(v, k.inputs[i])
        return k.outputs[2]
    def rng_(v, a, c): k = N_('ShaderNodeMapRange'); L(v, k.inputs[0]); k.inputs[1].default_value = a; k.inputs[2].default_value = c; k.interpolation_type = 'SMOOTHSTEP'; return k.outputs[0]
    pos = N_('ShaderNodeNewGeometry'); vc = N_('ShaderNodeVertexColor'); vc.layer_name = 'Color'
    for k in list(b.inputs['Base Color'].links) if n in ('Terrain', 'Road', 'Curb', 'Concrete', 'Steel', 'TunnelWall') else []: nt.links.remove(k)
    def noise(sc): k = N_('ShaderNodeTexNoise'); L(pos.outputs['Position'], k.inputs['Vector']); k.inputs['Scale'].default_value = sc; k.inputs['Detail'].default_value = 6; return k.outputs[0]
    b.inputs['Roughness'].default_value = .85
    for nd in list(nt.nodes):                             # the glTF importer multiplies COLOR_0 into the base colour: bypass
        if nd.type in ('VERTEX_COLOR', 'ATTRIBUTE') and nd != vc:
            for l in list(nd.outputs[0].links):
                mx = l.to_node; ot = [i for i in mx.inputs if i.type == 'RGBA' and i.links and i.links[0].from_node != nd]; ds = [q.to_socket for o_ in mx.outputs for q in o_.links]
                if ot: src = ot[0].links[0].from_socket; [L(src, d_) for d_ in ds]
                elif mx.type != 'SEPARATE_COLOR':
                    cst = [i for i in mx.inputs if i.type == 'RGBA' and not i.links]
                    for d_ in ds: nt.links.remove(d_.links[0]); d_.default_value = cst[0].default_value if cst else (.8,.8,.8,1)
    if n == 'Terrain':
        sx = N_('ShaderNodeSeparateXYZ'); L(pos.outputs['Normal'], sx.inputs[0]); vx = N_('ShaderNodeSeparateColor'); L(vc.outputs[0], vx.inputs[0])
        soil = mix(rng_(noise(.12), .4, .6), (.17,.13,.075), (.10,.11,.045)); rock = mix(rng_(noise(.5), .35, .65), (.20,.16,.12), (.38,.32,.25)); c = mix(rng_(sx.outputs[2], .85, .70), soil, rock); L(mix(rng_(vx.outputs[2], .55, .9), c, (.30,.26,.21)), b.inputs['Base Color'])
        bp = N_('ShaderNodeBump'); bp.inputs['Distance'].default_value = .8; L(noise(.7), bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    elif n == 'Road':
        uv = N_('ShaderNodeUVMap'); sx = N_('ShaderNodeSeparateXYZ'); L(uv.outputs[0], sx.inputs[0]); a = N_('ShaderNodeMath'); a.operation = 'ABSOLUTE'; L(sx.outputs[0], a.inputs[0]); e = N_('ShaderNodeMath'); e.operation = 'COMPARE'; L(a.outputs[0], e.inputs[0]); e.inputs[1].default_value = 7.2; e.inputs[2].default_value = .08
        L(mix(e.outputs[0], (.05,.05,.052), (.7,.7,.68)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6
    elif n == 'Curb': vx = N_('ShaderNodeSeparateColor'); L(vc.outputs[0], vx.inputs[0]); L(mix(vx.outputs[1], (.6,.6,.58), (.5,.03,.02)), b.inputs['Base Color'])
    elif n == 'Concrete': L(mix(rng_(noise(1.5), .3, .7), (.33,.31,.28), (.42,.40,.36)), b.inputs['Base Color'])
    elif n == 'TunnelWall': b.inputs['Base Color'].default_value = (.4,.38,.34,1)
    elif n == 'Steel': b.inputs['Base Color'].default_value = (.5,.5,.5,1); b.inputs['Metallic'].default_value = .9; b.inputs['Roughness'].default_value = .4
    elif n == 'White': b.inputs['Base Color'].default_value = (.7,.7,.7,1)
    elif n == 'Lamp': b.inputs['Emission Color'].default_value = (1,.75,.45,1); b.inputs['Emission Strength'].default_value = 12
    elif b.inputs['Emission Strength'].default_value > 0 or b.inputs['Emission Color'].links: b.inputs['Emission Strength'].default_value *= 2
def inst(proto, items):                                   # collection-free instancing: vertex instancing would lose scale, so link objects
    for (x, y, z, yaw, sc) in items:
        o = bpy.data.objects.new('i', proto); s.collection.objects.link(o); o.location = (x, -z, y); o.rotation_euler = (0, 0, yaw); o.scale = (sc,)*3
views = sys.argv[2:]; cams = []
for v in views:
    if '>' in v: a, b = [np.array([float(k) for k in q.split(',')]) for q in v.split('>')]
    else:
        f = [float(k) for k in v.split(':')]+[None]*3; i = int(f[0]) % N; a = at(i, f[1] or 0, f[2] or 1.5); d = T[i].copy(); y = math.radians(f[3] or 0); d = np.array([d[0]*math.cos(y)-d[1]*math.sin(y), d[0]*math.sin(y)+d[1]*math.cos(y), d[2]]); b = a+d*20
    cams.append((v, a, b))
CP_ = np.array([c[1] for c in cams]); R = float(O('SCAT', 260))
near_ = lambda x, z: np.min(np.hypot(CP_[:, 0]-x, CP_[:, 1]+z)) < R
pj = os.path.join(OUT, 'props.json')
if os.path.exists(pj) and os.path.exists(os.path.join(RAW, 'props.glb')):
    pre = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(RAW, 'props.glb')); new = [o for o in bpy.data.objects if o not in pre]; J = json.load(open(pj))
    for o in new:
        k = o.name.split('.')[0]
        if o.type == 'MESH' and k in J: inst(o.data, [q[:5] for q in J[k] if near_(q[0], q[2]) or q[4] > 1.6])
        o.hide_render = True
for m in bpy.data.materials:
    if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes: simple(m)
fj = os.path.join(OUT, 'foliage.json')
if os.path.exists(fj):
    FJ = json.load(open(fj)); m = bpy.data.materials.new('Foliage'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, 'foliage_c.webp')); nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .12; b.inputs['Roughness'].default_value = 1
    a = nt.nodes.new('ShaderNodeMath'); a.operation = 'GREATER_THAN'; a.inputs[1].default_value = .45; nt.links.new(t.outputs[1], a.inputs[0]); nt.links.new(a.outputs[0], b.inputs['Alpha'])
    nn = nt.nodes.new('ShaderNodeCombineXYZ'); nn.inputs[2].default_value = 1; nt.links.new(nn.outputs[0], b.inputs['Normal'])
    J = json.load(open(os.path.join(OUT, 'track.json'))); SC = np.fromfile(os.path.join(OUT, 'scatter.bin'), np.float32).reshape(-1, 7); V = []; F = []; U = []
    for k, x, y, z, r, r2, sun in SC:
        i = np.argmin(np.hypot(CP_[:, 0]-x, CP_[:, 1]+z)); q = FJ['kinds'].get(J['kinds'][int(k)])
        if not q or math.hypot(CP_[i, 0]-x, CP_[i, 1]+z) > (R if q['h'] > 3 else R*.6): continue
        d = np.array([x-CP_[i, 0], -z-CP_[i, 1]]); d /= np.linalg.norm(d); w = np.array([d[1], -d[0]]); sc = .75+.5*r; n = len(V); cw, ch = FJ['cell']; c = q.get('cell', [cw, ch]); vi = int(r2*q['views']) % q['views']; u0_ = vi*c[0]; v1 = 1-q.get('v', q['row']*ch); v0 = v1-c[1]
        for sx, zz in ((-.5, 0), (.5, 0), (.5, 1), (-.5, 1)): V.append((x+w[0]*sx*q['w']*sc, -z+w[1]*sx*q['w']*sc, y+zz*q['h']*sc-.05))
        U += [(u0_, v0), (u0_+c[0], v0), (u0_+c[0], v1), (u0_, v1)]; F.append((n, n+1, n+2, n+3))
    if V: o = mesh_obj('fol', V, F, [m], smooth=False); l = o.data.uv_layers.new(); l.data.foreach_set('uv', np.array(U, np.float32).ravel())
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; nt = w.node_tree; k = nt.nodes.new('ShaderNodeTexSky'); k.sky_type = 'MULTIPLE_SCATTERING'; k.sun_elevation = SUN_EL; k.sun_rotation = math.pi/2-SUN_AZ; k.sun_disc = True; k.sun_size = .02; k.sun_intensity = .5; k.aerosol_density = 1.5
nt.links.new(k.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(O('EXP', .28)); s.view_settings.view_transform = 'AgX'
sea = mat('Sea', (.01,.035,.05), rough=.12); nt = sea.node_tree; ns = nt.nodes.new('ShaderNodeTexNoise'); g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Position'], ns.inputs['Vector']); ns.inputs['Scale'].default_value = .4; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .5; nt.links.new(ns.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
mesh_obj('Sea', [(-2e4,-2e4,0),(2e4,-2e4,0),(2e4,2e4,0),(-2e4,2e4,0)], [(0,1,2,3)], [sea])
s.cycles.max_bounces = 3; s.cycles.transparent_max_bounces = 24; s.cycles.use_adaptive_sampling = True; s.render.use_persistent_data = True; bpy.context.preferences.edit.use_global_undo = False
res = tuple(int(v) for v in O('RES', '960x540').split('x'))
import re
for n, (v, a, b) in enumerate(cams):
    c = bpy.data.cameras; shot(sys.argv[1]+re.sub('[^0-9a-zA-Z-]+', '_', v)+'.png', a, b, float(O('LENS', 24)), res, int(O('SPP', 12)))
