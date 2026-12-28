"""Is a lap worth driving? python lapcheck.py <map> [--track]: measures the centre line of blender/maps/<map>/layout.py (P, K, DS; Blender axes),
or of the finished track.json with --track, prints PASS/FAIL per rule and draws the plan with numbered corners."""
import sys, os, json, math; import numpy as np
m = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); HW = 17.
if '--track' in sys.argv:
    t = json.load(open(f'{HERE}/../public/assets/maps/{m}/track.json')); P = np.c_[t['x'], -np.array(t['z']), t['y']]; DS = t['ds']; HW = t['half']
    T = np.roll(P, -1, 0)-np.roll(P, 1, 0); a = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = ((np.roll(a, -1)-np.roll(a, 1)+np.pi) % (2*np.pi)-np.pi)/(2*DS)
else:
    sys.path[:0] = [f'{HERE}/maps/{m}', HERE]; import layout as L; P, K, DS = np.asarray(L.P, float), np.asarray(L.K, float), L.DS
N = len(P); k = np.convolve(np.r_[K[-3:], K, K[:3]], np.ones(7)/7, 'valid'); res = []
def rule(name, val, ok, want): res.append(ok); print(('PASS ' if ok else 'FAIL ')+f'{name:34s} {val}   (want {want})')
r0 = int(np.argmin(np.abs(k)+1e3*(np.abs(k) > 1e-3)*0)); idx = np.arange(N)
# corners: runs of the same sign with |R| < 320 m and at least 25 degrees
cor = []; i = 0; st = int(np.where(np.abs(k) < 1/320)[0][0]); order = (idx+st) % N; run = []
for j in list(order)+[None]:
    g = 0 if j is None or abs(k[j]) < 1/320 else (1 if k[j] > 0 else -1)
    if run and g != run[0]:
        ang = math.degrees(sum(k[q] for q in run[1])*DS)
        if abs(ang) >= 25: cor.append((run[1][0], run[1][-1], ang, 1/max(abs(k[q]) for q in run[1]), len(run[1])*DS))
        run = []
    if g: run = run or [g, []]; run[1].append(j)
cor.sort(); print(f'{m}: {N*DS:.0f} m, {N} samples'); [print(f'  T{n+1:<2d} {"left " if c[2] > 0 else "right"} {abs(c[2]):4.0f} deg  min R {c[3]:4.0f} m  {c[4]:4.0f} m long  samples {c[0]}-{c[1]}') for n, c in enumerate(cor)]
def runs(f):
    out = []; c = 0
    s0 = int(np.where(~f)[0][0]) if (~f).any() else 0
    for j in range(N):
        q = (s0+j) % N
        if f[q]: c += 1
        elif c: out.append((c*DS, (q-c) % N)); c = 0
    if c: out.append((c*DS, (s0-c) % N))
    return sorted(out, reverse=True)
sr = runs(np.abs(k) < 1/450); L_ = N*DS
rule('lap length', f'{L_:.0f} m', 4000 <= L_ <= 5400, '4000..5400')
rule('corners of 25 deg or more', len(cor), len(cor) >= 15, '>= 15')
rule('hairpins of 135 deg or more', sum(abs(c[2]) >= 135 for c in cor), sum(abs(c[2]) >= 135 for c in cor) >= 2, '>= 2')
rule('total turning', f'{np.abs(k).sum()*DS*180/math.pi:.0f} deg', np.abs(k).sum()*DS*180/math.pi >= 1350, '>= 1350')
rule('left and right', f'{sum(c[2] > 0 for c in cor)} / {sum(c[2] < 0 for c in cor)}', min(sum(c[2] > 0 for c in cor), sum(c[2] < 0 for c in cor)) >= 5, 'at least 5 each')
alt = best = 1
for a, b in zip(cor, cor[1:]): alt = alt+1 if a[2]*b[2] < 0 and (b[0]-a[1])*DS < 90 else 1; best = max(best, alt)
rule('longest esses (alternating corners)', best, best >= 4, '>= 4 with < 90 m between')
rule('share of straight road (R > 450)', f'{100*np.mean(np.abs(k) < 1/450):.0f} %', np.mean(np.abs(k) < 1/450) <= .40, '<= 40 %')
rule('longest straight', f'{sr[0][0]:.0f} m at {sr[0][1]}', sr[0][0] <= 430, '<= 430')
rule('second longest straight', f'{sr[1][0]:.0f} m at {sr[1][1]}', sr[1][0] <= 270, '<= 270')
rule('straight before / after the line', f'{next((n for n in range(400) if abs(k[-n-1]) > 1/450), 400)*DS:.0f} / {next((n for n in range(400) if abs(k[n]) > 1/450), 400)*DS:.0f} m', all(abs(k[-n]) < 1/450 for n in range(1, int(90/DS))) and all(abs(k[n]) < 1/450 for n in range(int(140/DS))), '>= 90 / >= 140')
rule('smallest radius', f'{1/np.abs(k).max():.0f} m', 1/np.abs(k).max() >= 42, '>= 42')
gr = np.abs(np.roll(P[:, 2], -3)-np.roll(P[:, 2], 3))/(6*DS); rule('steepest grade', f'{100*gr.max():.1f} %', gr.max() <= .085, '<= 8.5 %')
rule('height difference', f'{np.ptp(P[:, 2]):.0f} m', np.ptp(P[:, 2]) >= 12, '>= 12')
lat = np.abs(np.roll(K, -1)-K).max()/DS; rule('curvature steps (m^-2)', f'{lat:.5f}', lat < .0014, '< .0014, ease in and out')
near = []; ex = int(150/DS)
for q in range(0, N, 3):
    d = np.hypot(P[:, 0]-P[q, 0], P[:, 1]-P[q, 1]); sep = np.minimum((idx-q) % N, (q-idx) % N); f = (sep > ex) & (d < 2*HW+22) & (np.abs(P[:, 2]-P[q, 2]) < 9)
    if f.any(): near.append((round(float(d[f].min())), q))
rule('other parts of the lap too close', min(near) if near else 'none', not near, f'none under {2*HW+22:.0f} m apart unless 9 m higher')
print('ALL PASS' if all(res) else f'{res.count(False)} FAILED')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
f, ax = plt.subplots(figsize=(13, 9)); th = np.arctan2(*(np.roll(P, -1, 0)-np.roll(P, 1, 0))[:, 1::-1].T); n_ = np.c_[-np.sin(th), np.cos(th)]
for s in (HW, -HW): q = P[:, :2]+n_*s; ax.plot(*np.r_[q, q[:1]].T, 'k', lw=.8)
sc = ax.scatter(P[:, 0], P[:, 1], c=P[:, 2], s=5, cmap='viridis'); plt.colorbar(sc, label='height m', shrink=.6); ax.plot(*P[0, :2], 'r^', ms=12)
for n, c in enumerate(cor): q = ((c[0]+((c[1]-c[0]) % N)//2) % N); ax.text(P[q, 0], P[q, 1], f'T{n+1}', color='crimson', fontsize=11, weight='bold')
for q in range(0, N, 200): ax.text(P[q, 0]+n_[q, 0]*30, P[q, 1]+n_[q, 1]*30, str(q), fontsize=7, color='gray')
ax.set_aspect('equal'); ax.set_title(m); o = os.environ.get('SHOTS', '.')+'/lap.png'; f.savefig(o, dpi=90); print(o)
