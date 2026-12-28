"""Trees and grass for the park hill and the street rows -> scatter.bin (kinds as in world.KINDS)."""
import __main__ as W
from geo import *
rng = np.random.default_rng(21); G, TZ = W.G, W.TZ; KIND = W.KINDS; SC = []
def put(k, x, y, sun=.7, z=None): SC.append((KIND.index(k), x, TZ(x, y) if z is None else z, -y, rng.random(), rng.random(), sun))
free = lambda x, y, m=2.: G.smp(np.array([x]), np.array([y]))[0] < TZ(x, y)+1.6
def fill(k, n, lo, hi, cond, pw=1.5):
    got = 0
    for _ in range(n*12):
        if got >= n: break
        i = int(rng.integers(500, tu[1]+14)); l = (lo+(hi-lo)*rng.random()**pw)*rng.choice([-1, 1]); x, y = (P[i]+LN[i]*l)[:2]; d, j = tree.query([x, y])
        if 556 < i < 748 and 16.7 < abs(l) < 19.4 or l > 19 and l < 46 and 546 < i < 648 or 888 < i: continue      # garden wall, town houses, tunnel wing walls
        if d < lo-.2 or (TUN[j] and d < 22 and k != 'grass' and k != 'bush') or shore(x, y) < 5 or not cond(x, y, l) or not free(x, y): continue
        put(k, x, y); got += 1
    print(k, got)
hill = lambda x, y: natural(x, y)-level(x, y) > 3; off = lambda x, y: np.hypot(x-PAGODA[0], y-PAGODA[1]) > 13 and np.hypot(x+672, y-60) > 20
fill('ginkgo', 330, 21, 200, lambda x, y, l: off(x, y) and (hill(x, y) or l < 0 and y < 330)); fill('pine', 120, 19.5, 120, lambda x, y, l: off(x, y) and y < 330); fill('bush', 900, 14.6, 60, lambda x, y, l: y < 330 and off(x, y), 1.8); fill('grass', 1800, 13.9, 34, lambda x, y, l: y < 300, 1.4)
for i in range(438, 545, 9): p = at(i, -15.4); put('ginkgo', p[0], p[1], .8, float(P[i, 2])-.15) if i > 462 else 0
for i in range(1870, N, 18): p = at(i, -14.6); put('ginkgo', p[0], p[1], .8, float(P[i, 2])-.15)
for i in range(900, 1000, 13): p = at(i, 15.6); put('pine', p[0], p[1], .8, float(P[i, 2])-.15)
np.array(SC, np.float32).tofile(ASSETS+'/scatter.bin'); print('scatter', len(SC))
