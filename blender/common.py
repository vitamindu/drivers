"""Shared helpers for the asset scripts (run with the `bpy` pip module or `blender -b -P`)."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A script in blender/maps/<id>/ (or MAP=<id> in the environment) works on that map's own folders.
_d = os.path.dirname(os.path.abspath(sys.argv[0]))
MAP = os.environ.get('MAP') or (os.path.basename(_d) if os.path.basename(os.path.dirname(_d)) == 'maps' else '')
RAW = os.path.join(ROOT, 'blender', 'out', MAP)     # uncompressed intermediate files (git-ignored)
ASSETS = os.path.join(ROOT, 'public', 'assets', *(['maps', MAP] if MAP else []))      # what the game loads
os.makedirs(RAW, exist_ok=True); os.makedirs(ASSETS, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color=(.8, .8, .8), metal=0., rough=.5, coat=0., emit=None, estr=1., alpha=1.):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .03
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return m

def mesh_obj(name, verts, faces, mats=(), fmat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    for m in mats: me.materials.append(m)
    if fmat is not None: me.polygons.foreach_set('material_index', np.asarray(fmat, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o

def active(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o

def apply_mods(o):
    active(o)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)

def fix_normals(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

def join(objs, name):
    active(objs[0])
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); objs[0].name = name; return objs[0]

def prism(name, pts, axis, a, b, m, bevel=0., taper=1.):
    """Extrude 2D polygon `pts` along `axis` from a to b. pts are the two remaining axes in xyz order."""
    n = len(pts); P = np.array(pts, float); c = P.mean(0); V = []
    for t, k in ((a, 1.), (b, taper)):
        for p in c + (P - c) * k:
            v = list(p); v.insert('xyz'.index(axis), t); V.append(v)
    F = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)]
    o = mesh_obj(name, V, F, [m], smooth=False); fix_normals(o)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
        apply_mods(o)
    return o

def shade_auto(o, deg=35):
    active(o); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))

def tube(name, pts, r, m, seg=8, closed=False):
    P = np.array(pts, float); n = len(P); V = []; F = []
    for i in range(n):
        t = P[(i+1) % n] - P[i-1] if closed else P[min(i+1, n-1)] - P[max(i-1, 0)]
        t = Vector(t).normalized(); u = t.orthogonal() if abs(t.z) > .95 else t.cross(Vector((0, 0, 1))); u.normalize(); w = t.cross(u)
        rr = r[i] if hasattr(r, '__len__') else r
        for k in range(seg):
            a = k/seg*2*math.pi; V.append(P[i] + np.array(u*math.cos(a) + w*math.sin(a))*rr)
    for i in range(n if closed else n-1):
        j = (i+1) % n
        for k in range(seg): F.append((i*seg+k, i*seg+(k+1) % seg, j*seg+(k+1) % seg, j*seg+k))
    if not closed: F += [tuple(range(seg-1, -1, -1)), tuple(range((n-1)*seg, n*seg))]
    return mesh_obj(name, V, F, [m])

def studio(sun=(55, 0, 40)):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; s = nt.nodes.new('ShaderNodeTexSky'); s.sky_type = 'MULTIPLE_SCATTERING'
    s.sun_elevation = math.radians(22); s.sun_rotation = math.radians(sun[2]); s.sun_intensity = .5
    nt.links.new(s.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .12

def shot(path, loc, target, lens=50, res=(1200, 675), samples=48, ortho=None):
    s = bpy.context.scene; c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.lens = lens
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    s.camera = o; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.filepath = path; s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o)

def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_yup=True, export_tangents=False,
        export_vertex_color='ACTIVE', export_all_vertex_colors=False)
