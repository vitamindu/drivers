"""Vegetation impostors. Every plant is grown as real geometry (space-colonisation branching, individual leaves / needles / fronds)
and rendered with Cycles under a uniform white sky (= albedo x ambient occlusion, no sun), plus normal and translucency passes.
Atlas: 4 individuals per kind side by side, cell size per kind (see KINDS) -> foliage_{c,n}.webp + foliage.json with u0, v0, cell per kind"""
from common import *
import json
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
OUT = ASSETS; AW, AH = 2048, 3072; SPP = int(os.environ.get('SPP', 40)); ONLY = os.environ.get('ONLY'); SH = os.environ.get('SHOTS', RAW)+'/map'
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def noise3(p, f, seed, o=3):                               # smooth value noise from random plane waves
    r = np.random.default_rng(seed); s = 0; a = 1; n = 0
    for k in range(o):
        d = unit(r.normal(size=(7, 3)))*f*2**k*r.uniform(.6, 1.4, (7, 1)); s = s+a*np.sin(p@d.T*2*np.pi+r.uniform(0, 6.3, 7)).sum(1)/3.; n += a; a *= .5
    return s/n
class Plant:
    def __init__(s, seed): s.r = np.random.default_rng(seed); s.seed = seed; s.V = []; s.F = []; s.N = []; s.C = []; s.L = []; s.n = 0
    def quads(s, v, n, c, leaf):
        """v (k,m,3) strips of m/2 rungs (left,right pairs); n (k,3) or (k,m,3); c (k,3)"""
        k, m = v.shape[:2]; n = np.broadcast_to(n[:, None] if n.ndim == 2 else n, v.shape); s.V.append(v.reshape(-1, 3)); s.N.append(n.reshape(-1, 3)); s.C.append(np.repeat(c, m, 0) if c.ndim == 2 else c.reshape(-1, 3)); s.L.append(np.full(k*m, leaf))
        b = s.n+np.arange(k)[:, None]*m
        for j in range(0, m-2, 2): s.F.append(b+np.array([[j, j+1, j+3, j+2]]))
        s.n += k*m
    def leaves(s, p, d, up, ln, wd, nrm, c, leaf=1., curl=.0):
        """pointed leaves: 3 rungs. p base, d direction, up approximate normal"""
        w = unit(np.cross(d, up))*wd[:, None]*.5; u = unit(np.cross(w, d)); ln = ln[:, None]; e = p+d*ln-u*curl*ln
        s.quads(np.stack([p-w*.25, p+w*.25, p+d*ln*.45-w, p+d*ln*.45+w, e-w*.12, e+w*.12], 1), nrm, c, leaf)
    def tube(s, pts, r, col, seg=7):
        pts = np.asarray(pts, float); t = unit(np.gradient(pts, axis=0)); u = unit(np.cross(t, [.13, .99, .07])); w = np.cross(t, u); a = np.linspace(0, 2*np.pi, seg+1); ring = u[:, None]*np.cos(a)[None, :, None]+w[:, None]*np.sin(a)[None, :, None]
        X = pts[:, None]+ring*np.asarray(r)[:, None, None]
        ph = s.r.uniform(0, 9)
        for j in range(seg):
            v = np.stack([X[:-1, j], X[:-1, j+1], X[1:, j], X[1:, j+1]], 1); n = np.stack([ring[:-1, j], ring[:-1, j+1], ring[1:, j], ring[1:, j+1]], 1); q = v.reshape(-1, 3); ro = max(float(np.max(r)), .02); an = np.array([[j, j+1, j, j+1]])*1.9+ph; g = 1+.34*noise3(q*[1, 1, .28], .22/ro, 5, 3).reshape(-1, 4)+.13*np.sin(an); s.quads(v, n, np.clip(np.asarray(col)[None, None]*g[..., None], .01, 1), 0.)
    def skeleton(s, root, A, step, di, dk, iters=160, wig=.18, tropism=(0, 0, .12)):
        """space colonisation: grow from polyline root towards attraction points A"""
        X = [np.array(p, float) for p in root]; par = [-1]+list(range(len(root)-1)); alive = np.ones(len(A), bool)
        for _ in range(iters):
            d, i = cKDTree(np.array(X)).query(A[alive]); 
            k = d < di
            if not k.any(): break
            idx = np.where(alive)[0]; dirs = unit(A[idx[k]]-np.array(X)[i[k]]); acc = np.zeros((len(X), 3)); np.add.at(acc, i[k], dirs); g = np.where(np.abs(acc).sum(1) > 0)[0]
            nd = unit(unit(acc[g])+np.array(tropism)+s.r.normal(0, wig, (len(g), 3))); new = np.array(X)[g]+nd*step; far = cKDTree(np.array(X)).query(new)[0] > step*.45
            if not far.any(): break
            par += list(g[far]); X += list(new[far]); d2 = cKDTree(new).query(A[idx])[0]; alive[idx[d2 < dk]] = False
        X = np.array(X); par = np.array(par); w = np.zeros(len(X)); ch = np.zeros(len(X), int); np.add.at(ch, par[1:], 1); w[ch == 0] = 1.
        for i in range(len(X)-1, 0, -1): w[par[i]] += w[i]
        return X, par, w, ch
    def limbs(s, X, par, w, r0, rmin, col, ex=.45, seg=6):
        r = np.maximum(r0*(w/w[0])**ex, rmin); kids = [[] for _ in X]; [kids[p].append(i) for i, p in enumerate(par) if p >= 0]; st = [(0, None)]
        while st:
            i, p = st.pop(); ch = [i] if p is None else [p, i]
            while kids[i]:
                b = max(kids[i], key=lambda k: w[k]); st += [(k, i) for k in kids[i] if k != b]; ch.append(b); i = b
            if len(ch) > 1:
                q = X[ch].copy(); rr = r[ch].copy(); rr[0] = min(rr[0], rr[1]*1.25)
                if len(q) > 3: q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
                s.tube(q, rr, col, seg if rr[0] > .03 else 4)
        return r
    def obj(s, m):
        V = np.concatenate(s.V); V *= np.array([min(1, .485*s.W/np.abs(V[:, 0]).max())]*2+[min(1, .985*s.H/V[:, 2].max())]); F = np.concatenate(s.F); me = bpy.data.meshes.new('p'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32)*4)
        for k, d, t in (('col', np.c_[np.concatenate(s.C), np.ones(len(V))], 'FLOAT_COLOR'), ('nrm', np.concatenate(s.N), 'FLOAT_VECTOR'), ('leaf', np.concatenate(s.L), 'FLOAT')):
            a = me.attributes.new(k, t, 'POINT'); a.data.foreach_set({'FLOAT_COLOR': 'color', 'FLOAT_VECTOR': 'vector', 'FLOAT': 'value'}[t], np.clip(d, -1, 1).astype(np.float32).ravel())
        me.update(); me.validate(); me.materials.append(m); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o); return o
def ball(r, n): return unit(r.normal(size=(n, 3)))*r.random((n, 1))**(1/3)
def puff(p, cen, lobe, d, a=.35, b=.75):                  # lighting normal: lobe + crown + own leaf direction
    return unit(unit(p-cen)*a+unit(p-lobe)*b+d*.45)
def tint(r, base, k, dv=.22, dh=.08):
    c = np.array(base)[None]*(1+r.normal(0, dv, (k, 1))); c[:, 0] *= 1+r.normal(0, dh, k); c[:, 2] *= 1+r.normal(0, dh, k); return np.clip(c, .002, 1)

def fanpalm(seed, W, H):
    """Mexican fan palm: thin tapering trunk, small dense crown of palmate leaves, skirt of dead ones"""
    s = Plant(seed); r = s.r; ht = H-2.0; b = r.uniform(-.32, .32, 2); m = 90; t = np.linspace(0, 1, m); c1 = r.uniform(-.25, .25); tr = np.c_[b[0]*t**2+c1*np.sin(t*3.1)*.6, b[1]*t**2, t*ht]; rr = .155+.13*np.exp(-t*13)+.045*(1-t)+.006*(np.arange(m) % 2); s.tube(tr, rr, (.27, .215, .165), 10); top = tr[-1]
    def fan(o, d, pet, bl, col, droop, leaf=.9, n=30, spread=1.75):
        side = unit(np.cross(d, [0, 0, 1.])+1e-6); up = unit(np.cross(side, d)); e = o+d*pet; s.leaves(o[None], d[None], up[None], np.array([pet*1.08]), np.array([.045]), up[None], np.array([[.16, .15, .05]]) if leaf > .5 else col[None]*.8, .2)
        a = np.linspace(-spread, spread, n)+r.normal(0, .03, n); D = unit(d*np.cos(a)[:, None]+side*np.sin(a)[:, None]-up*(.10+.22*np.abs(a)[:, None])+r.normal(0, .05, (n, 3))); s.leaves(np.repeat(e[None], n, 0), D, np.repeat(up[None], n, 0)+r.normal(0, .25, (n, 3)), bl*(.70+.30*np.cos(a*.8))*r.uniform(.88, 1.08, n), np.full(n, .085), unit(up*.6+D*.5+unit(e-top+[0, 0, .3])*.5), tint(r, col, n, .16, .06), leaf, droop)
    nf = 46
    for f in range(nf): e = f/nf; az = f*2.39996+r.normal(0, .15); el = 1.45-2.15*e**1.05+r.normal(0, .08); d = np.array([math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)]); fan(top+[0, 0, .05-.35*e], d, r.uniform(.75, 1.05)*(.75+.35*math.sin(min(1, e*1.6)*math.pi/2)), r.uniform(.85, 1.05), np.array((.095, .125, .036))*(1.15-.35*e), .22+.35*e)
    ns = int(r.integers(26, 60)); sk = r.uniform(1.0, 3.4)
    for f in range(ns): az = r.uniform(0, 6.3); h = r.random()**1.3*sk; d = unit(np.array([.42*math.cos(az), .42*math.sin(az), -1.])); q = top+[0, 0, -.35-h]; q[0] = np.interp(q[2], tr[:, 2], tr[:, 0]); q[1] = np.interp(q[2], tr[:, 2], tr[:, 1]); fan(q+unit(d*[1, 1, 0])*.12, d, r.uniform(.35, .55), r.uniform(.6, .85), np.array((.27, .185, .095))*r.uniform(.7, 1.15), .05, .3, 16, .9)
    return s
def euc(seed, W, H):
    """blue gum: pale smooth trunk that forks low, high open crown of drooping sickle leaves in clumps"""
    s = Plant(seed); r = s.r; hb = H*.22; nl = 15; lean = r.uniform(-.5, .5, 2); R = W*.44; root = [np.array([lean[0]*t*t+.10*math.sin(t*5+seed), lean[1]*t*t, t*hb]) for t in np.linspace(0, 1, 8)]
    zc = H*np.linspace(.40, .90, nl)+r.normal(0, H*.02, nl); a = np.arange(nl)*2.39996+r.uniform(0, 6); q = np.sin(np.clip((zc/H-.25)/.75, 0, 1)*math.pi)**.7*r.uniform(.45, 1.0, nl); ctr = np.c_[lean[0]+q*R*.72*np.cos(a), lean[1]+q*R*.72*np.sin(a), zc]; rad = R*r.uniform(.24, .42, nl); rad = np.minimum(rad, H*.985-ctr[:, 2]); A = np.concatenate([c+ball(r, 150)*[e, e, e*.95] for c, e in zip(ctr, rad)])
    X, par, w, ch = s.skeleton(root, A, .38, 7., .55, wig=.14, tropism=(0, 0, .16)); s.limbs(X, par, w, .30, .010, (.46, .39, .31), ex=.46); tips = X[(w <= 6) & (X[:, 2] > H*.30)]; k = 52; Q = np.repeat(tips, k, 0)+r.normal(0, .24, (len(tips)*k, 3))*[1, 1, 1.2]; Q[:, 2] = np.minimum(Q[:, 2], H*.985)
    lob = np.concatenate([ctr[np.argmin((((c[:, None]-ctr)/rad[:, None])**2).sum(-1), 1)] for c in np.array_split(Q, 12)])-[0, 0, .3]; D = unit(unit(Q-lob)*.35+r.normal(0, .38, Q.shape)+[0, 0, -.85]); n = len(Q); cl = 1+.26*noise3(Q, .4, seed+3)[:, None]; c = tint(r, (.098, .118, .055), n, .24, .07); y = r.random(n) < .12; c[y] *= [1.6, 1.25, .9]
    s.leaves(Q, D, unit(Q-lob)+r.normal(0, .8, Q.shape), r.uniform(.16, .27, n), r.uniform(.030, .045, n), puff(Q, np.array([lean[0], lean[1], H*.5]), lob, D), np.clip(c*cl, .003, 1), 1., .12); return s
def broad(seed, W, H, olive=False):
    s = Plant(seed); r = s.r; hb = H*(.17 if olive else .20); nl = 9 if olive else 12; R = W*.46
    lean = r.uniform(-.35, .35, 2); root = [np.array([lean[0]*t*t+.10*math.sin(t*6+seed)*olive, lean[1]*t*t, t*hb]) for t in np.linspace(0, 1, 7)]
    a = np.arange(nl)*2.39996+r.uniform(0, 6); q = np.sqrt((np.arange(nl)+.4)/nl); zc = H*.56+H*.24*(1-q**2)*r.uniform(.6, 1.25, nl)-H*.10*q*r.random(nl); ctr = np.c_[lean[0]+q*R*.70*np.cos(a), lean[1]+q*R*.70*np.sin(a), zc]; rad = R*r.uniform(.30, .47, nl); rad = np.minimum(rad, (H-ctr[:, 2])*1.15)
    A = np.concatenate([c+ball(r, 260)*[e, e, e*.78] for c, e in zip(ctr, rad)]); A = A[noise3(A, .45, seed) > -.42]
    X, par, w, ch = s.skeleton(root, A, .30, 6., .40, wig=.26 if olive else .2, tropism=(0, 0, .04)); s.limbs(X, par, w, .30 if olive else .24, .008, (.19, .165, .135) if olive else (.15, .12, .095), ex=.48)
    tw = (w <= 7) & (X[:, 2] > hb*1.15); tips = X[tw]; k = 62 if olive else 74; Q = np.repeat(tips, k, 0)+r.normal(0, .19, (len(tips)*k, 3)); ld = np.argmin((((Q[:, None, :]-ctr)/rad[:, None])**2).sum(-1), 1) if len(Q) < 4e4 else np.concatenate([np.argmin((((c[:, None, :]-ctr)/rad[:, None])**2).sum(-1), 1) for c in np.array_split(Q, 12)])
    lob = ctr[ld]-[0, 0, 1]*rad[ld][:, None]*.25; D = unit(unit(Q-lob)*.5+r.normal(0, .7, Q.shape)+[0, 0, -.1]); cl = 1+.24*noise3(Q, .5, seed+3)[:, None]
    if olive: c = tint(r, (.135, .155, .088), len(Q), .25, .05); sl = r.random(len(Q)) < .33; c[sl] = c[sl]*[1.55, 1.5, 1.7]; ln, wd = r.uniform(.09, .15, len(Q)), np.full(len(Q), .034)
    else: c = tint(r, (.066, .082, .026), len(Q), .28, .10); y = r.random(len(Q)) < .10; c[y] = c[y]*[1.9, 1.55, 1.2]; ln, wd = r.uniform(.08, .14, len(Q)), r.uniform(.05, .075, len(Q))
    s.leaves(Q, D, unit(Q-lob)+r.normal(0, .8, Q.shape), ln, wd, puff(Q, np.array([lean[0], lean[1], H*.45]), lob, D), np.clip(c*cl, .003, 1)); return s
def palm(seed, W, H):
    s = Plant(seed); r = s.r; ht = H*.70; b = r.uniform(-.5, .5, 2); m = 60; t = np.linspace(0, 1, m); tr = np.c_[b[0]*t**2, b[1]*t**2, t*ht]; rr = .19+.10*np.exp(-t*9)+.05*np.exp(-(1-t)*14)+.018*(np.arange(m) % 2); s.tube(tr, rr, (.20, .155, .115), 10); top = tr[-1]
    nb = 260; tb = r.uniform(.05, 1, nb); a = r.uniform(0, 6.3, nb); o = np.c_[np.cos(a), np.sin(a), 0*a]; p = np.c_[b[0]*tb**2, b[1]*tb**2, tb*ht]+o*.17; s.leaves(p, unit(o*.5+[0, 0, 1]), o, np.full(nb, .20), np.full(nb, .16), o, tint(r, (.23, .175, .125), nb, .25), 0.)
    nf = 64
    for f in range(nf):
        e = f/nf; az = f*2.39996+r.normal(0, .12); el = 1.38-2.35*e**1.05+r.normal(0, .07); dry = e > .88; L = W*.5*r.uniform(1.0, 1.13)*(.80+.45*math.sin(min(1, e*1.7)*math.pi/2))*(.72 if dry else 1); n = 26; u = np.linspace(0, 1, n); an = el-(.55+.75*max(0, math.cos(el)))*u**1.5
        st = np.c_[np.cos(an)*math.cos(az), np.cos(an)*math.sin(az), np.sin(an)]*L/n; q = top+[0, 0, .1]+np.cumsum(st, 0); tq = unit(st); g = (.34, .26, .13) if dry else (.17, .19, .07); s.tube(q, .026*(1-u*.8), g, 4)
        k = 88; v = np.linspace(.10, 1, k)**.95; ii = v*(n-1); P0 = np.stack([np.interp(ii, np.arange(n), q[:, j]) for j in range(3)], 1); tt = unit(np.stack([np.interp(ii, np.arange(n), tq[:, j]) for j in range(3)], 1)); side = unit(np.cross(tt, [0, 0, 1.])); up = np.cross(side, tt)
        for sg in (1, -1):
            d = unit(side*sg*.85+tt*(.45+.5*v[:, None])+up*r.normal(.28, .16, (k, 1))+r.normal(0, .06, (k, 3))); ln = .62*np.sin(np.clip(v*.86+.10, 0, 1)*math.pi)**.6*r.uniform(.85, 1.1, k)*(.6 if dry else 1); mid = P0+d*ln[:, None]*.55; dr = unit(d+[0, 0, -.42]); w = unit(np.cross(d, up))*.021; end = mid+dr*ln[:, None]*.5
            c = tint(r, (.30, .22, .11) if dry else (.085, .135, .035), k, .14, .06)*(1.2-.5*e if not dry else 1); s.quads(np.stack([P0-w*.6, P0+w*.6, mid-w, mid+w, end-w*.15, end+w*.15], 1), unit(up*.8+d*.45+unit(P0-top)*.4), c, .9)
    return s
def bush(seed, W, H, kind):
    s = Plant(seed); r = s.r; base = [(.092, .098, .040), (.150, .150, .100), (.19, .145, .080), (.062, .105, .030)][kind]; nl = 9; a = np.arange(nl)*2.39996; q = np.sqrt((np.arange(nl)+.3)/nl); ctr = np.c_[q*W*.33*np.cos(a), q*W*.33*np.sin(a), H*(.56-.36*q**2)*r.uniform(.75, 1.15, nl)]; ctr = np.r_[ctr, np.c_[W*.27*np.cos(a), W*.27*np.sin(a), H*r.uniform(.10, .22, nl)]]; rad = np.minimum(W*r.uniform(.14, .21, 2*nl), (H*.99-ctr[:, 2])); A = np.concatenate([c+ball(r, 150)*e for c, e in zip(ctr, rad)]); A = A[A[:, 2] > -.02]
    root = [np.array([0, 0, z]) for z in (-.05, -.02, .01)]; X, par, w, ch = s.skeleton(root, A, .07, 3., .085, wig=.3); s.limbs(X, par, w, .035, .0035, (.17, .125, .09), seg=4); tips = X[(w <= 9) & (X[:, 2] > -.02)]; k = [22, 34, 26, 22][kind]; Q = np.repeat(tips, k, 0)+r.normal(0, .040, (len(tips)*k, 3)); ld = np.concatenate([np.argmin(((c[:, None]-ctr)**2).sum(-1), 1) for c in np.array_split(Q, 10)]); lob = ctr[ld]-[0, 0, .1]; D = unit(unit(Q-lob)*.7+r.normal(0, .6, Q.shape)+[0, 0, .25*(kind in (1, 2))]); n = len(Q)
    c = tint(r, base, n, .25, .08)*(1+.25*noise3(Q, 1.8, seed)[:, None]); ln = r.uniform(*[(.040, .065), (.045, .075), (.05, .09), (.045, .075)][kind], n); wd = ln*[.52, .14, .16, .45][kind]
    if kind in (2, 3):
        fl = (r.random(n) < (.32 if kind == 2 else .60)*np.clip(.75+1.3*noise3(Q, 1.3, seed+9), 0, 1.4)) & (((Q-ctr[ld])**2).sum(1)**.5 > rad[ld]*.55); m = int(fl.sum()); c[fl] = tint(r, (.25, .15, .080) if kind == 2 else (.50, .045, .20), m, .16, .12); ln[fl] *= .55 if kind == 2 else .72; wd[fl] = ln[fl]*.8
    s.leaves(Q, D, unit(Q-lob)+r.normal(0, .7, Q.shape), ln, wd, puff(Q, np.array([0, 0, H*.25]), lob, D), np.clip(c, .003, 1)); return s
def agave(seed, W, H):
    s = Plant(seed); r = s.r; n = 46; e = np.arange(n)/n; az = np.arange(n)*2.39996+r.normal(0, .1, n); el = 1.45-1.35*e+r.normal(0, .06, n); d = np.c_[np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)]; L = W*.50*r.uniform(.85, 1.0, n); L = np.minimum(L, H*.96/np.maximum(d[:, 2], .05)); up = unit(np.array([0, 0, 1.])-d*d[:, 2:]); side = unit(np.cross(d, up)); X = []
    for u, w in ((0, .05), (.25, .075), (.55, .066), (.85, .028), (1, .003)): c = np.array([0, 0, .03])+d*L[:, None]*u+up*(.10*u*u*L[:, None]); X += [c-side*w+up*.022, c+side*w+up*.022]
    s.quads(np.stack(X, 1), unit(up*.8+d*.5), tint(r, (.165, .215, .165), n, .10, .04), .25); s.leaves(np.array([[0, 0, .03]]*n)+d*L[:, None]*1.09+up*.12*L[:, None], -d, up, np.full(n, .05), np.full(n, .010), up, tint(r, (.12, .05, .03), n, .1), 0.); return s
def grass(seed, W, H, kind):
    if kind == 2: return agave(seed, W, H)
    s = Plant(seed); r = s.r; n = [420, 300, 380, 340][kind]; a = r.uniform(0, 6.3, n); q = r.random(n)**.7*W*.24; p = np.c_[q*np.cos(a), q*np.sin(a), 0*a]; o = np.c_[np.cos(a), np.sin(a), 0*a]; ln = H*r.uniform(.45, 1.04, n)*(1-.3*q/(W*.24)); lean = r.uniform(.05, .62, n)[:, None]*(.5+q[:, None]/(W*.24)); X = []; w0 = np.cross(o, [0, 0, 1])+r.normal(0, .7, (n, 3)); w0[:, 2] = 0; w0 = unit(w0)*r.uniform(.0035, .0075, n)[:, None]
    for u in np.linspace(0, 1, 6): c_ = p+[0, 0, 1]*ln[:, None]*(u-.22*lean*u**3)+o*ln[:, None]*lean*u**2.1; X += [c_-w0*(1.05-u), c_+w0*(1.05-u)]
    dry = [(.42, .30, .125), (.38, .28, .11), (.12, .155, .045), (.31, .235, .10)][kind]; c = tint(r, dry, n, .22, .08); g = r.random(n) < (.05 if kind != 3 else .16); c[g] = tint(r, (.10, .14, .04), int(g.sum()), .2); s.quads(np.stack(X, 1), unit(o*.5+[0, 0, .8]+r.normal(0, .2, (n, 3))), c, 1.)
    tip = (X[-1]+X[-2])/2; dt = unit(tip-(X[-4]+X[-3])/2); sel = np.where(r.random(n) < [.30, .16, .05, .12][kind])[0]
    for j in range(9): e = tip[sel]-dt[sel]*.011*j; s.leaves(e, unit(dt[sel]+r.normal(0, .35, (len(sel), 3))), r.normal(size=(len(sel), 3)), np.full(len(sel), .030), np.full(len(sel), .011), unit(o[sel]+[0, 0, .8]), tint(r, (.42, .32, .17), len(sel), .15), 1.)
    return s
KINDS = {'fanpalm': (5.0, 26., fanpalm, 0, 0, 256, 1024), 'eucalyptus': (8.4, 18., euc, 1024, 0, 256, 1024), 'canary': (7.6, 11., palm, 0, 1024, 512, 512), 'oak': (8.5, 7.5, lambda s, W, H: broad(s, W, H, False), 0, 1536, 512, 512),        # width, height (m), builder, atlas x, y, cell width, height (px)
    'bush': (2.6, 1.7, lambda s, W, H: bush(s, W, H, s % 4), 0, 2048, 512, 512), 'grass': (1.1, .8, lambda s, W, H: grass(s, W, H, s % 4), 0, 2560, 512, 512)}

if __name__ == '__main__':
    reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = False; s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2; s.cycles.transmission_bounces = 2; s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '32'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); c.type = 'ORTHO'; co.rotation_euler = (math.pi/2, 0, 0); s.camera = co
    def material(mode):
        m = bpy.data.materials.new(mode); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; out = N('ShaderNodeOutputMaterial')
        def at_(k): a = N('ShaderNodeAttribute'); a.attribute_name = k; return a
        if mode == 'col':
            a = at_('col'); d = N('ShaderNodeBsdfDiffuse'); L(a.outputs['Color'], d.inputs[0]); tr = N('ShaderNodeBsdfTranslucent'); L(a.outputs['Color'], tr.inputs[0]); mx = N('ShaderNodeMixShader'); f = N('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = .35; L(at_('leaf').outputs['Fac'], f.inputs[0]); L(f.outputs[0], mx.inputs[0]); L(d.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
        else:
            a = at_(mode); e = N('ShaderNodeEmission'); L(a.outputs['Vector' if mode == 'nrm' else 'Fac'], e.inputs[0]); L(e.outputs[0], out.inputs[0])
            if mode == 'nrm':                              # pack to 0..1, view space (camera looks along +Y): x, z, -y; faces turned away are flipped
                vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = vm.inputs[2].default_value = (.5,)*3; L(a.outputs['Vector'], vm.inputs[0]); L(vm.outputs[0], e.inputs[0])
        return m
    MT = {k: material(k) for k in ('col', 'nrm', 'leaf')}
    def rend(o, k, w_, h_, spp):
        o.data.materials[0] = MT[k]; s.cycles.samples = spp; s.render.resolution_x, s.render.resolution_y = w_, h_; f = RAW+f'/_fol{os.getpid()}.exr'; s.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f, check_existing=False); a = np.empty(w_*h_*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(f); return a.reshape(h_, w_, 4)[::-1].copy()
    def down(a, n, h): 
        ch = [np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((n, h), Image.LANCZOS)) for k in range(a.shape[-1])]; return np.stack(ch, -1)
    def fill(c, a):                                       # push colour outwards into transparent texels (premultiplied blur pyramid)
        o = c.copy(); w0 = a[..., None]; done = np.clip(a*4, 0, 1)[..., None]; acc = c*done; tot = done.copy()
        for sg in (1.5, 4, 12, 40, 120):
            k = 1-np.clip(tot, 0, 1); b = np.stack([gaussian_filter(c[..., i]*a, sg) for i in range(c.shape[-1])], -1)/np.maximum(gaussian_filter(a, sg), 1e-5)[..., None]; q = np.clip(gaussian_filter(a, sg)*30, 0, 1)[..., None]; acc += b*k*q; tot += k*q
        return acc/np.maximum(tot, 1e-5)
    srgb = lambda x: np.where(x <= .0031308, x*12.92, 1.055*np.clip(x, 0, None)**(1/2.4)-.055); nk = len(KINDS); AC = np.zeros((AH, AW, 4), np.float32); AN = np.zeros_like(AC); cache = os.path.join(RAW, 'foliage.npz')
    if ONLY and os.path.exists(cache): z = np.load(cache); AC, AN = z['c'], z['n']
    for row, (k, (W, H, fn, ax_, ay_, cw, ch_)) in enumerate(KINDS.items()):
        if ONLY and k not in ONLY.split(','): continue
        hp = max(1024, int(1.6*ch_)); wp = max(256, round(hp*W/H/4)*4); hp, wp = (hp, wp) if wp <= 1400 else (round(1400*H/W), 1400); c.ortho_scale = max(W, H)
        for v in range(4):
            p = fn(100+row*40+v, W, H); p.W, p.H = W, H; o = p.obj(MT['col']); co.location = (0, -60, H/2); c.clip_end = 200
            A = rend(o, 'col', wp, hp, SPP); B = rend(o, 'nrm', wp, hp, 24); D = rend(o, 'leaf', wp, hp, 24); print(k, v, 'faces', len(o.data.polygons), 'cover', round(float(A[..., 3].mean()), 3), 'edges', [round(float(q.max()), 2) for q in (A[0, :, 3], A[:, 0, 3], A[:, -1, 3])], flush=True)
            A, B, D = [down(q, cw, ch_) for q in (A, B, D)]; a = np.clip(A[..., 3], 0, 1); al = np.maximum(a, 1e-3)[..., None]; col = np.clip(A[..., :3]/al, 0, 1); nn = B[..., :3]/al*2-1; tr = D[..., :1]/al
            nn = np.stack([nn[..., 0], nn[..., 2], -nn[..., 1]], -1); nn[..., 2] = np.abs(nn[..., 2])*.8+.25; nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-4)
            a2 = np.clip(a*1.35, 0, 1); m = 3; edge = np.ones_like(a); edge[:2] = edge[:, :m] = edge[:, -m:] = 0; edge[-1:] = 1; a2 = a2*edge; col = fill(col, a); nn = fill(nn, a); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)+1e-6; tr = fill(tr, a)*(.4 if k == 'grass' else 1)
            sl = (slice(ay_, ay_+ch_), slice(ax_+v*cw, ax_+(v+1)*cw)); AC[sl] = np.concatenate([col, a2[..., None]], -1); AN[sl] = np.concatenate([nn*.5+.5, np.clip(tr, 0, 1)], -1); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    np.savez(cache, c=AC, n=AN); C8 = np.concatenate([srgb(AC[..., :3]), AC[..., 3:]], -1); u8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8)
    Image.fromarray(u8(C8)).save(OUT+'/foliage_c.webp', quality=78, method=6, exact=True, alpha_quality=80); Image.fromarray(u8(AN)).save(OUT+'/foliage_n.webp', quality=56, method=6, exact=True, alpha_quality=40)
    json.dump({'cell': [.25, 1/6], 'kinds': {k: {'row': i, 'views': 4, 'w': W, 'h': H, 'u0': x/AW, 'v0': y/AH, 'cell': [cw/AW, ch/AH]} for i, (k, (W, H, _, x, y, cw, ch)) in enumerate(KINDS.items())}}, open(OUT+'/foliage.json', 'w'), separators=(',', ':'))
    im = Image.fromarray(u8(C8)); bg = Image.new('RGBA', im.size, (150, 165, 185, 255)); bg.alpha_composite(im); os.makedirs(SH, exist_ok=True); bg.convert('RGB').save(SH+'/fol.png'); Image.fromarray(u8(AN[..., :3])).save(SH+'/fol_n.png'); print([os.path.getsize(OUT+f'/foliage_{q}.webp') for q in 'cn'])
