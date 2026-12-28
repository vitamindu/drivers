"""Colour grade of the rendered sky (sky_raw.npy): deeper zenith, warm afterglow band over the sun azimuth, city glow; writes sky.npy and sky.webp (sqrt encoding, 1.0 == 16)."""
from common import *
from PIL import Image
ZEN = float(os.environ.get('ZEN', .42)); a = np.load(RAW+'/sky_raw.npy').astype(np.float64); h, w = a.shape[:2]; el = (1-(np.arange(h)+.5)/h)*90; az = 180-(np.arange(w)+.5)/w*360     # centre = +X, left = +Y (Blender azimuth)
PAD = 240; blur = lambda q: np.asarray(Image.fromarray(np.pad(q, ((0, 0), (PAD, PAD)), 'wrap')).resize(((w+2*PAD)//24, h//24), Image.BOX).resize((w+2*PAD, h), Image.BICUBIC))[:, PAD:-PAD]      # wraps round
rows = a.reshape(h, w, 3); k = h//18                                                       # the cloud slab ends above the horizon: repeat the last cloudy rows with fading
lum = rows.mean(-1, keepdims=True); base = np.median(lum, axis=1, keepdims=True); det = np.clip(lum/np.maximum(blur(lum[..., 0].astype(np.float32))[..., None], 1e-4), .4, 2.2)
E_, A_ = np.meshgrid(el, az, indexing='ij'); da = np.radians((A_-196+180) % 360-180); near = np.exp(-(da/.95)**2); wide = .5+.5*np.cos(da)
f = np.clip(E_/90, 0, 1)[..., None]; zen, mid = np.array([.028, .08, .33]), np.array([.105, .215, .52]); c = mid*(1-f**.45)+zen*f**.45
c = c*(1+.5*wide[..., None]*np.exp(-E_/28)[..., None])
c = c+near[..., None]*(np.exp(-(E_/5.5))[..., None]*np.array([2.5, .78, .10])+np.exp(-(E_/15))[..., None]*np.array([.66, .22, .10]))+wide[..., None]*np.exp(-(E_/9))[..., None]*np.array([.34, .20, .20])
c = c+np.exp(-(E_/4))[..., None]*np.array([.13, .10, .09])                                 # city glow all round
dk = np.clip((1-det)*1.1, -.35, .55)*np.clip(E_/3-.4, 0, 1)[..., None]; lit = near[..., None]*np.exp(-(E_/16))[..., None]        # clouds: dark blue-grey silhouettes, rosy where the glow reaches them
c = c*(1-dk*.8)+np.maximum(dk, 0)*lit*np.array([.55, .16, .14]); c = c*(ZEN/np.median(c)); c = np.maximum(c, 1e-4); np.save(RAW+'/sky.npy', c.astype(np.float32))
im = np.sqrt(np.clip(c/16, 0, 1))*255; im = Image.fromarray(np.clip(im+np.random.default_rng(0).random((h, w, 1)), 0, 255).astype(np.uint8)); q = 48; im = Image.fromarray(np.pad(np.asarray(im), ((0, 0), (q, q), (0, 0)), 'wrap')).resize(((w+2*q)*4//3, 1024), Image.LANCZOS)
im.crop((q*4//3, 0, q*4//3+4096, 1024)).save(ASSETS+'/sky.webp', quality=97, method=4)
t = np.clip(c*1.6/(1+c), 0, 1)**(1/2.2); Image.fromarray((t*255).astype(np.uint8)).resize((1600, 400)).save(os.environ.get('SHOTS', RAW)+'/sky.png'); print(c.shape, np.median(c), c.max(), os.path.getsize(ASSETS+'/sky.webp'))
