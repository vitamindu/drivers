"""Trees and grass for the park hill and the street rows -> scatter.bin (kinds as in world.KINDS)."""
import __main__ as W
from geo import *
rng = np.random.default_rng(21); G, TZ = W.G, W.TZ; KIND = W.KINDS; SC = []
def put(k, x, y, sun=.7, z=None): SC.append((KIND.index(k), x, TZ(x, y) if z is None else z, -y, rng.random(), rng.random(), sun))
free = lambda x, y, m=2.: G.smp(np.array([x]), np.array([y]))[0] < TZ(x, y)+1.6
on_wall = lambda i, l: (I_T6+38 < i < I_T7-38 or I_T7+38 < i < I_T8-36 and l < 0) and 16.7 < abs(l)-W0 < 19.4
def fill(k, n, lo, hi, cond, pw=1.5, i0=I_T6+14, i1=I_RAMP-10):
    got = 0; lo += W0; hi += W0
    for _ in range(n*14):
        if got >= n: break
        i = int(rng.integers(i0, i1)); l = (lo+(hi-lo)*rng.random()**pw)*rng.choice([-1, 1]); x, y = (P[i]+LN[i]*l)[:2]; d, j = tree.query([x, y]); lj = float(latof(x, y, j))
        if d < lo-.2 or on_wall(j, lj) or TUN[j] and d < 20+W0 or min(abs(j-tu[0]), abs(j-tu[1])) < 9 and d < 40 or shore(x, y) < 6 or not cond(x, y, lj) or not free(x, y) or k in ('ginkgo', 'pine') and lj > 0 and abs(j-I_T8) < 40 and d < 70: continue
        put(k, x, y); got += 1
    print(k, got)
off = lambda x, y: np.hypot(x-PAGODA[0], y-PAGODA[1]) > 13 and np.hypot(x-HALL[0], y-HALL[1]) > 20; hill = lambda x, y: natural(x, y)-level(x, y) > 2.
fill('ginkgo', 360, 21, 120, lambda x, y, l: off(x, y) and hill(x, y)); fill('pine', 170, 19.5, 90, lambda x, y, l: off(x, y) and hill(x, y)); fill('bush', 700, 14.8, 48, lambda x, y, l: off(x, y) and y < 330 and hill(x, y), 1.8); fill('grass', 1200, 14., 30, lambda x, y, l: y < 330 and hill(x, y), 1.4)
for i in range(I_T4+100, I_TOWER+100, 9): p = at(i, -15.4-W0); put('ginkgo', p[0], p[1], .8, float(P[i, 2])-.15)      # ring of street trees around the tower hairpin
for i in range(I_NEON-30, N, 18): p = at(i, -14.6-W0); put('ginkgo', p[0], p[1], .8, float(P[i, 2])-.15)
for i in range(tu[1]+30, I_RAMP, 13): p = at(i, 15.6+W0); put('pine', p[0], p[1], .8, float(P[i, 2])-.15)
np.array(SC, np.float32).tofile(ASSETS+'/scatter.bin'); print('scatter', len(SC))
