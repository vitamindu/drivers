"""sky.npy (linear HDR) -> public/assets/sky.webp: sqrt-encoded, 1.0 == 16x scene units (storm: 4x, finer steps; uSkyR in world.js)."""
import numpy as np, os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = os.environ.get('MAP', '')      # MAP=<id>: that map's own sky
IN = os.path.join(R, 'blender', 'out', M); OUT = os.path.join(R, 'public', 'assets', *(['maps', M] if M else []))
N = sys.argv[1] if len(sys.argv) > 1 else 'sky'; storm = N == 'sky_storm'
a = np.load(IN+f'/{N}.npy'); a = a*((.58 if storm else .42)/np.median(a))
if storm: a = a*.1+a.mean(-1, keepdims=True)*np.array([.93, 1., 1.09])*.9      # neutral, slightly cold overcast; a = np.nan_to_num(a)
w = a.shape[1]//14; t = np.linspace(0, 1, w)[None, :, None]; t = t*t*(3-2*t)          # hide the 360 degree seam: cross-fade the edge into its mirror
d = (a[:, :1]-a[:, -1:])/2; a[:, :w] -= d*(1-t); a[:, -w:] += d*t; a = np.maximum(a, 1e-4)
lum = a.mean(-1, keepdims=True); a = a*np.minimum(1, 14/np.maximum(lum, 1e-6))
im = np.sqrt(np.clip(a/(4 if storm else 16), 0, 1))*255; rng = np.random.default_rng(0); im = im+rng.random(im.shape[:2]+(1,))
im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); im.resize((2048, 512) if storm else (4096, 1024), Image.LANCZOS).save(OUT+f'/{N}.webp', quality=98, method=4)
print(im.size, os.path.getsize(OUT+f'/{N}.webp'))
