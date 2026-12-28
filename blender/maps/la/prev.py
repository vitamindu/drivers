"""Top view and profile check of the height field (fast, no Blender render)."""
from layout import *
from PIL import Image, ImageDraw
H, FH = fields(); K_ = 3
def shade(A, c, sc):
    g = np.gradient(A, c); sh = np.clip(.62-(g[0]*sd[0]+g[1]*sd[1])*.55, .1, 1.3); t = np.clip(A/160, 0, 1)[..., None]; im = sh[..., None]*((1-t)*np.array([190, 165, 110])+t*np.array([215, 190, 150])); im[A < 0] = (30, 80, 120); return Image.fromarray(im.clip(0, 255).astype(np.uint8).transpose(1, 0, 2)[::-1]).resize((A.shape[0]*sc, A.shape[1]*sc))
im = shade(H, CELL, K_); d = ImageDraw.Draw(im); pt = lambda x, y: ((x-x0)/CELL*K_, (y1-y)/CELL*K_)
for i in range(N): d.line([pt(*P[i, :2]), pt(*P[(i+1) % N, :2])], fill=(255, 60, 40) if TUN[i] else (60, 220, 255) if BRI[i] else (255, 255, 255), width=4)
for i in range(0, N, 100): d.text(pt(*(P[i, :2]+LN[i, :2]*-28)), str(i), fill=(0, 0, 0))
for i in range(0, H.shape[0], 24):
    for j in range(0, H.shape[1], 24): d.text(pt(gx[i], gy[j]), str(int(H[i, j])), fill=(90, 20, 90))
im.save(os.environ['SHOTS']+'/map.png'); shade(FH, FC, 5).save(os.environ['SHOTS']+'/far.png')
for i in list(range(0, N, 60)): print(i, P[i].round(), 'L', [int(v) for v in ground(*np.array([(P[i]+LN[i]*l)[:2] for l in (20, 40, 60, 90, 130)]).T)], 'R', [int(v) for v in ground(*np.array([(P[i]-LN[i]*l)[:2] for l in (20, 40, 60, 90, 130)]).T)])
