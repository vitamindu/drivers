"""sky.npy (linear HDR) -> public/assets/sky.webp: sqrt-encoded, 1.0 == 16x scene units."""
import numpy as np, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = np.load(R+'/blender/out/sky.npy'); a = a*(.42/np.median(a)); a = np.nan_to_num(a)
lum = a.mean(-1, keepdims=True); a = a*np.minimum(1, 14/np.maximum(lum, 1e-6))
im = np.sqrt(np.clip(a/16, 0, 1))*255; rng = np.random.default_rng(0); im = im+rng.random(im.shape[:2]+(1,))
im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); im.resize((4096, 1024), Image.LANCZOS).save(R+'/public/assets/sky.webp', quality=93, method=5)
print(im.size, os.path.getsize(R+'/public/assets/sky.webp'))
