"""Los Angeles golden hour: hazy, nearly cloudless physical atmosphere with thin high cirrus, rendered with Cycles.
Outputs: sky.jpg/webp (upper hemisphere, sqrt encoded, for the backdrop) and env.bin (small RGBE map for image based light)."""
from common import *
W = int(os.environ.get('W', 4096)); SPP = int(os.environ.get('SPP', 40))
STORM = os.environ.get('STORM') == '1'; NAME = 'sky_storm' if STORM else 'sky'
SUN_EL, SUN_AZ = (32. if STORM else 6.8), 215.0        # degrees; azimuth measured from +X towards +Y (see track.py: sea is to the south-west)
reset(); s = bpy.context.scene
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(SUN_EL)
sky.sun_rotation = math.radians(90-SUN_AZ); sky.sun_disc = True; sky.sun_size = math.radians(1.2); sky.sun_intensity = .25
sky.air_density = 1.35; sky.aerosol_density = 3.4; sky.ozone_density = 1.6
bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.

# cloud slabs. 1 unit = 100 m
def slab(name, z0, z1, scale, thr, dens, seed, stretch=1., R=170):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0+z1)/2)); o = bpy.context.object; o.scale = (R*2, R*2, z1-z0); o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF'])
    N = lambda k: t.nodes.new(k); L = t.links.new
    g = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed*.7, 0); mp.inputs['Rotation'].default_value = (0, 0, .6); mp.inputs['Scale'].default_value = (1, stretch, 1); L(g.outputs['Position'], mp.inputs[0])
    a = N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = scale; a.inputs['Detail'].default_value = 7; a.inputs['Roughness'].default_value = .56; a.inputs['Distortion'].default_value = .25; L(mp.outputs[0], a.inputs['Vector'])
    b = N('ShaderNodeTexNoise'); b.inputs['Scale'].default_value = scale*.18; b.inputs['Detail'].default_value = 2; L(mp.outputs[0], b.inputs['Vector'])
    sx = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sx.inputs[0])
    def M(op, x, y, z=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    h = M('DIVIDE', M('SUBTRACT', sx.outputs[2], z0), z1-z0)
    prof = M('MULTIPLY', M('MINIMUM', M('MULTIPLY', h, 7.), 1.), M('SUBTRACT', 1., M('MULTIPLY', h, h)))     # flat base, eroded top
    v = M('SUBTRACT', M('ADD', M('MULTIPLY', a.outputs[0], .72), M('MULTIPLY', b.outputs[0], .5)), M('ADD', thr, M('MULTIPLY', M('SUBTRACT', 1., prof), .20)))
    d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', v, 9.), 0.), 1.), dens)
    vs = N('ShaderNodeVolumeScatter'); vs.inputs['Anisotropy'].default_value = .55; vs.inputs['Color'].default_value = (1, 1, 1, 1); L(d, vs.inputs['Density'])
    L(vs.outputs[0], t.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m); return o
if STORM: slab('stratus', 11, 17, .075, .47, .75, 23.7, 1.7); slab('veil', 24, 27, .02, .30, .16, 5., 1., 260)
else: slab('cirrus', 62, 64, .040, .575, .085, 17., 4.2, 400); slab('streaks', 40, 41, .05, .66, .16, 63., 5.5, 300)

c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o
o.location = (0, 0, .2); o.rotation_euler = (math.pi/2, 0, -math.pi/2)        # image centre looks along +X
c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 1e5
s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = True; s.cycles.volume_bounces = 6; s.cycles.max_bounces = 8
s.cycles.sample_clamp_indirect = 20
s.render.resolution_x, s.render.resolution_y = W, W//2
s.render.use_border = True; s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, .5, 1
s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'
s.render.filepath = RAW+f'/{NAME}.exr'; 
if not os.environ.get('GRADE'): bpy.ops.render.render(write_still=True)          # GRADE=1: only grade the last render again
im = bpy.data.images.load(RAW+f'/{NAME}.exr'); a = np.empty(im.size[0]*im.size[1]*im.channels, np.float32); im.pixels.foreach_get(a)
a = a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3]
# smog: the lowest 25 degrees turn to peach and gold, the blue above is milky
el = (1-(np.arange(a.shape[0])+.5)/a.shape[0])[:, None, None]*90; lum = (a*[.25, .6, .15]).sum(-1, keepdims=True); t = np.exp(-(el/15)**1.15)
a = a+(lum*[.98, 1.0, 1.10]-a)*.12; a = a+(lum*1.25*[1.62, .90, .46]-a)*.80*t
np.save(RAW+f'/{NAME}.npy', a.astype(np.float32)); print('sky', a.shape, a.mean((0, 1)), a.max())
