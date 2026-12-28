"""Morning after rain over London: low stratocumulus field with blue gaps, higher altocumulus, sun at 25 degrees. Writes out/london/sky.npy (linear HDR, upper hemisphere)."""
from common import *
from scipy.ndimage import gaussian_filter1d
W = int(os.environ.get('W', 4096)); SPP = int(os.environ.get('SPP', 40)); SUN_EL, SUN_AZ = 25., -52.
reset(); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(SUN_EL); sky.sun_rotation = math.radians(90-SUN_AZ); sky.sun_disc = True; sky.sun_size = math.radians(1.2); sky.sun_intensity = .12
sky.air_density = 1.1; sky.aerosol_density = 1.1; sky.ozone_density = 1.6; bg = nt.nodes['Background']; nt.links.new(sky.outputs[0], bg.inputs[0])
def slab(name, z0, z1, scale, thr, dens, seed, stretch=1., R=170, rot=.5, detail=8, gain=9.):
    """cloud layer; 1 unit = 100 m"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0+z1)/2)); o = bpy.context.object; o.scale = (R*2, R*2, z1-z0)
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); N = t.nodes.new; L = t.links.new
    g = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed*.7, 0); mp.inputs['Rotation'].default_value = (0, 0, rot); mp.inputs['Scale'].default_value = (1, stretch, 1.15); L(g.outputs['Position'], mp.inputs[0])
    def noise(sc, d, r, di): n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; n.inputs['Distortion'].default_value = di; L(mp.outputs[0], n.inputs['Vector']); return n.outputs[0]
    a, b = noise(scale, detail, .58, .2), noise(scale*.2, 2, .5, 0); sx = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sx.inputs[0])
    def M(op, x, y):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    h = M('DIVIDE', M('SUBTRACT', sx.outputs[2], z0), z1-z0); prof = M('MULTIPLY', M('MINIMUM', M('MULTIPLY', h, 8.), 1.), M('SUBTRACT', 1., M('MULTIPLY', h, h)))
    v = M('SUBTRACT', M('ADD', M('MULTIPLY', a, .72), M('MULTIPLY', b, .5)), M('ADD', thr, M('MULTIPLY', M('SUBTRACT', 1., prof), .20))); d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', v, gain), 0.), 1.), dens)
    vs = N('ShaderNodeVolumeScatter'); vs.inputs['Anisotropy'].default_value = .45; vs.inputs['Color'].default_value = (1, 1, 1, 1); L(d, vs.inputs['Density']); L(vs.outputs[0], t.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m)
slab('cumulus', 10, 27, .075, float(os.environ.get('THR', .607)), .5, 41.7, 1.1, gain=16.); slab('alto', 48, 50, .13, .585, .22, 77., 1.8, 330, 1.1, 5, 6.)
c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = (0, 0, .2); o.rotation_euler = (math.pi/2, 0, -math.pi/2)
c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 1e5
s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = True; s.cycles.volume_bounces = 14; s.cycles.max_bounces = 16; s.cycles.sample_clamp_indirect = 20
s.render.resolution_x, s.render.resolution_y = W, W//2; s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, .5, 1
s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; s.render.filepath = RAW+'/sky.exr'
if not os.environ.get('REGRADE'): bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(RAW+'/sky.exr'); a = np.empty(im.size[0]*im.size[1]*im.channels, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3].copy(); H_ = len(a); e = 90*(1-(np.arange(H_)+.5)/H_); ref = gaussian_filter1d(a[np.argmin(np.abs(e-3.2))], W/40, axis=0, mode='wrap')*1.15
t = np.clip((e-1.2)/2., 0, 1)[:, None, None]; a = np.where(e[:, None, None] < 3.2, a*t+ref[None]*(1-t), a)      # calm the blown-out strip below the cloud layer
l = a.mean(-1, keepdims=True); sat = np.clip((a[..., 2:]-a[..., :1])/np.maximum(a[..., 2:], 1e-4), 0, 1); cl = np.clip(1.6-2.4*sat, 0, 1); m_ = np.median(l); g = 1.72*(l/m_+.10)**-.74; g = np.where(l < m_*2.4, np.maximum(g, 1), 1)      # grade: thin the cloud shadows, warm the lit cloud, keep the blue
g = gaussian_filter1d(gaussian_filter1d(g*cl+(1-cl)*1.12, 3, axis=1, mode='wrap'), 3, axis=0); a = a*g*(1+cl*np.array([.17, .055, -.08]))
a *= (.72+.80*np.clip((62-e)/34, 0, 1))[:, None, None]      # brighter towards the horizon, deeper blue overhead
np.save(RAW+'/sky.npy', a.astype(np.float32)); print('sky', a.shape, a.mean((0, 1)), np.median(a), a.max())
from PIL import Image
Image.fromarray((np.clip(a*.42/np.median(a)*.9, 0, 1)**(1/2.2)*255).astype(np.uint8)).save(os.environ.get('SHOTS', RAW)+'/sky.png')
