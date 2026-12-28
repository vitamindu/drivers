"""Night panorama over Tokyo Bay: violet dusk-blue air, low clouds lit from below by the city, moon and a few stars. 1 unit = 100 m. -> out/tokyo/sky.npy"""
from common import *
W = int(os.environ.get('W', 2048)); SPP = int(os.environ.get('SPP', 40)); MOON_EL, MOON_AZ = math.radians(34), math.radians(205)
reset(); s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
def slab(name, z0, z1, scale, thr, dens, seed, stretch=1., R=260):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0+z1)/2)); o = bpy.context.object; o.scale = (R*2, R*2, z1-z0); m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); N = t.nodes.new; L = t.links.new
    g = N('ShaderNodeNewGeometry'); mp = N('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed*.7, 0); mp.inputs['Rotation'].default_value = (0, 0, .5); mp.inputs['Scale'].default_value = (1, stretch, 1); L(g.outputs['Position'], mp.inputs[0]); a, b = N('ShaderNodeTexNoise'), N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = scale; a.inputs['Detail'].default_value = 7; a.inputs['Roughness'].default_value = .57; a.inputs['Distortion'].default_value = .3; L(mp.outputs[0], a.inputs['Vector']); b.inputs['Scale'].default_value = scale*.2; b.inputs['Detail'].default_value = 2; L(mp.outputs[0], b.inputs['Vector']); sx = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], sx.inputs[0])
    def M(op, x, y):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)): 
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    h = M('DIVIDE', M('SUBTRACT', sx.outputs[2], z0), z1-z0); prof = M('MULTIPLY', M('MINIMUM', M('MULTIPLY', h, 6.), 1.), M('SUBTRACT', 1., M('MULTIPLY', h, h))); v = M('SUBTRACT', M('ADD', M('MULTIPLY', a.outputs[0], .72), M('MULTIPLY', b.outputs[0], .5)), M('ADD', thr, M('MULTIPLY', M('SUBTRACT', 1., prof), .2))); d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', v, 8.), 0.), 1.), dens)
    vs = N('ShaderNodeVolumeScatter'); vs.inputs['Anisotropy'].default_value = .35; vs.inputs['Color'].default_value = (1, 1, 1, 1); L(d, vs.inputs['Density']); L(vs.outputs[0], t.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m)
slab('low', 7.5, 13, .075, .575, .55, 14.2, 1.5)
def glow(c, r, col, e):                                    # city districts as discs of upward light
    bpy.ops.mesh.primitive_circle_add(radius=r, fill_type='NGON', location=(*c, -.6)); m = mat(f'g{c}{r}', (0, 0, 0), emit=col, estr=e); bpy.context.object.data.materials.append(m)
glow((0, 30), 34, (1., .50, .26), 1.5); glow((-60, 20), 30, (1., .30, .45), 1.1); glow((70, 45), 40, (.75, .50, 1.), .9); glow((0, 120), 80, (1., .55, .30), .8); glow((-10, 4), 9, (1., .55, .4), 3.5); glow((-120, -30), 60, (1., .5, .3), .5); glow((120, -40), 50, (1., .5, .35), .45)
l = bpy.data.lights.new('m', 'SUN'); l.energy = .55; l.color = (.55, .68, 1); l.angle = .01; o = bpy.data.objects.new('m', l); s.collection.objects.link(o); o.rotation_euler = (math.pi/2-MOON_EL, 0, MOON_AZ+math.pi/2)
c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; o.location = (0, 0, .2); o.rotation_euler = (math.pi/2, 0, -math.pi/2); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 1e5
s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = True; s.cycles.volume_bounces = 3; s.cycles.max_bounces = 5; s.cycles.sample_clamp_indirect = 8; s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = W, W//2; s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, .5, 1
s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'; s.render.filepath = RAW+'/sky.exr'; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(RAW+'/sky.exr'); a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1]; np.save(RAW+'/sky_clouds.npy', a)
# air, stars and moon behind the clouds
from scipy.ndimage import zoom, gaussian_filter
H4, W4 = 1024, 4096; a = np.stack([zoom(a[..., k], (H4/a.shape[0], W4/a.shape[1]), order=1) for k in range(4)], -1); el = (np.arange(H4)[::-1]+.5)/H4*math.pi/2; az = (np.arange(W4)+.5)/W4*2*math.pi; EL, U = np.meshgrid(el, az, indexing='ij'); AZ = math.pi-U   # image centre = +X, u grows clockwise
d = np.stack([np.cos(EL)*np.cos(AZ), np.cos(EL)*np.sin(AZ), np.sin(EL)], -1); m = np.array([math.cos(MOON_EL)*math.cos(MOON_AZ), math.cos(MOON_EL)*math.sin(MOON_AZ), math.sin(MOON_EL)]); mu = np.arccos(np.clip(d@m, -1, 1)); e = EL[..., None]
city = .55+.45*np.clip(np.sin(AZ), -1, 1)[..., None]       # brighter to the north, over the city
sky = np.array([.045, .062, .165])*(.55+.45*np.exp(-e*1.2))+np.array([.20, .105, .20])*np.exp(-e/.42)*(.35+.65*city)+np.array([.62, .27, .16])*np.exp(-e/.13)*(.15+.85*city)
r = np.random.default_rng(8); st = np.zeros((H4, W4)); n = 1500; v = (np.arcsin(r.uniform(.12, 1, n))/(math.pi/2)*H4).astype(int).clip(0, H4-1); st[H4-1-v, r.integers(0, W4, n)] = r.pareto(1.6, n).clip(.15, 7)*.55; st = gaussian_filter(st, .65)*2.4; sky += st[..., None]*np.array([.85, .92, 1.])*np.clip(np.sin(EL)*1.6-.15, 0, 1)[..., None]
R_ = math.radians(.95); disc = np.clip((R_-mu)/math.radians(.10)+.5, 0, 1); from numpy import exp; mare = 1-.35*(gaussian_filter(r.normal(size=(H4, W4)), 5)*18).clip(0, 1); sky += (disc*6.5*mare)[..., None]*np.array([1., .95, .86])+(exp(-mu/.055)*.20+exp(-mu/.22)*.05)[..., None]*np.array([.75, .85, 1.])
o_ = sky*(1-np.clip(a[..., 3:], 0, 1))+a[..., :3]; np.save(RAW+'/sky.npy', o_.astype(np.float32)); print('sky', o_.shape, 'median', np.median(o_), 'cover', a[..., 3].mean())
from PIL import Image; Image.fromarray((np.clip(o_*1.2, 0, 1)**(1/2.2)*255).astype(np.uint8)).resize((2048, 512)).save(os.environ.get('SHOTS', RAW)+'/sky.png')
