"""Tiling ground textures: York stone paving (4 m) and mown lawn (10 m) -> out/london/tex/{paving,lawn}_{c,n,r}.png"""
from atlas import *
def out(name, c, z, ro, k, n=1024):
    zx, zy = (np.roll(z, -1, 1)-np.roll(z, 1, 1))/2*k, -(np.roll(z, -1, 0)-np.roll(z, 1, 0))/2*k; nn = np.stack([-zx, -zy, np.ones_like(z)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); s = np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 0, None)**(1/2.4)-.055); u = lambda a: Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8)); u(s).save(f'{TEX}/{name}_c.png'); u(nn*.5+.5).resize((512, 512), Image.LANCZOS).save(f'{TEX}/{name}_n.png'); u(np.stack([np.ones_like(ro), ro, 0*ro], -1)).resize((512, 512)).save(f'{TEX}/{name}_r.png')
n = 1024; ppm = n/4; Y, X = np.mgrid[:n, :n]/ppm; r = np.random.default_rng(2); z = np.zeros((n, n)); c = np.zeros((n, n, 3)); ro = np.full((n, n), .88); y = 0.
for h in (.6, .75, .5, .6, .55, .5, .5):                   # random-length flags in courses
    x = r.uniform(0, .5); m0 = (Y >= y) & (Y < y+h); xs = [x]
    while xs[-1] < x+4-.9: xs.append(xs[-1]+r.uniform(.6, 1.05))
    if x+4-xs[-1] < .3: xs.pop()
    for a, b in zip(xs, xs[1:]+[x+4]): X2 = (X-a) % 4; m = m0 & (X2 < b-a); t = r.uniform(.78, 1.15); e = np.minimum(np.minimum(X2, b-a-X2), np.minimum(Y-y, y+h-Y))[m]; c[m] = np.array((.205, .192, .170))*t*(1+r.normal(0, .02, 3))*(.5+.5*np.clip(e/.010, 0, 1))[:, None]; z[m] = np.clip(e/.012, 0, 1)*.02+r.normal(0, .002)
    y += h
a, b, f = nz(n, n, 70, 1), nz(n, n, 9, 2), nz(n, n, 1., 3); spots = np.clip(nz(n, n, 3, 4)-1.3, 0, 1); c *= (1+.12*a+.07*b+.06*f-.5*spots)[..., None]; ro += .06*b-.12*np.clip(a*.8+.1, 0, 1); out('paving', c, z+.0012*f, ro, 60)
a, b, f, g = nz(n, n, 80, 5), nz(n, n, 12, 6), nz(n, n, 1.1, 7), nz(n, n, (2.4, .8), 8); st = np.tanh(6*np.sin(np.arange(n)/n*2*np.pi))[None]*.10; k = np.clip(.5+.30*b+.25*a, 0, 1)[..., None]; c = np.array((.055, .115, .022))*(1-k)+np.array((.105, .165, .034))*k; c *= (1+st+.20*f+.25*g)[..., None]; out('lawn', c, .010*g+.006*f, np.full((n, n), .95), 90)
