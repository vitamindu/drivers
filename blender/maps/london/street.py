"""Street furniture atlas (1024 px, RGBA): palette, railings (alpha), bus / cab / phone box liveries, clock face, signs, banners -> out/london/tex/street_c.png. Units of 64 px, y up."""
from common import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
TEX = os.path.join(RAW, 'tex'); os.makedirs(TEX, exist_ok=True); K = 3; U = 64*K
FD = '/usr/share/fonts/truetype/'; FN = dict(serif=FD+'liberation/LiberationSerif-Bold.ttf', sans=FD+'liberation/LiberationSans-Bold.ttf', slab=FD+'dejavu/DejaVuSerif-Bold.ttf', soft=FD+'crosextra/Carlito-Bold.ttf', ital=FD+'liberation/LiberationSerif-Italic.ttf')
im = Image.new('RGBA', (16*U, 16*U), (90, 90, 88, 255)); d = ImageDraw.Draw(im); X = lambda x: x*U; Y = lambda y: (16-y)*U
def R(x, y, w, h, c, r=0, o=None, ow=0): d.rounded_rectangle((X(x), Y(y+h), X(x+w)-1, Y(y)-1), r*U, c, o, int(ow*U))
def E(x, y, r, c, r2=None): r2 = r2 or r; d.ellipse((X(x-r), Y(y+r2), X(x+r), Y(y-r2)), c)
def TX(t, x, y, h, c, f='sans', maxw=None, rot=0):
    F = ImageFont.truetype(FN[f], int(h*U)); b = F.getbbox(t); q = Image.new('L', (b[2]-b[0]+8, b[3]-b[1]+8)); ImageDraw.Draw(q).text((4-b[0], 4-b[1]), t, 255, font=F)
    if maxw and q.width > maxw*U: q = q.resize((int(maxw*U), int(q.height*max(.75, maxw*U/q.width))), Image.LANCZOS)
    im.paste(Image.new('RGBA', q.size, c), (int(X(x)-q.width/2), int(Y(y)-q.height/2)), q)
PAL = dict(iron='141517', white='d8d6cf', red='b3141a', blue='2f6f9f', sky='a9c6d6', gold='c89a3a', stone='c9c0a8', green='1f3d2c', rubber='151516', glass='28323a', granite='8b8984', lead='6b7274', teal='2f5f57', wood='4f3a28', yellow='f0b810', globe='f3ead2')
for i, (k, c) in enumerate(PAL.items()): R(i, 0, 1, 1, '#'+c)
# railings: 64 spear-headed bars, 9.6 m per repeat, 1.2 m high
d.rectangle((0, Y(2.5), 16*U, Y(1)), (20, 21, 23, 0))
for i in range(64): x = (i+.5)/4; big = i % 16 == 0; w = .055 if big else .034; d.rectangle((X(x-w), Y(2.42), X(x+w), Y(1)), (20, 21, 23, 255)); d.polygon([(X(x-w*1.9), Y(2.30)), (X(x), Y(2.5)), (X(x+w*1.9), Y(2.30)), (X(x), Y(2.22))], (20, 21, 23, 255))
for y, h in ((2.12, .07), (1.12, .07)): d.rectangle((0, Y(y+h), 16*U, Y(y)), (24, 25, 27, 255))
RED, GL, WH = '#b0131a', '#1d262d', '#ece8dc'
def pane(x, y, w, h, c=GL): R(x, y, w, h, c, .05); d.polygon([(X(x+w*.55), Y(y+h)), (X(x+w*.8), Y(y+h)), (X(x+w*.45), Y(y)), (X(x+w*.2), Y(y))], '#3a4851'); R(x, y+h*.72, w, .04, '#8d1218')
# double-decker: side (front to the right), front, back
R(0, 2.5, 8, 3, RED); R(0, 2.5, 8, .22, '#3a0a0c'); R(0, 3.92, 8, .07, WH)
for k in range(7): pane(.18+k*1.1, 4.42, .98, .72)
for k in range(5): pane(.18+k*1.1, 3.12, .98, .74)
R(5.72, 2.72, .62, 1.12, GL, .05); R(6.0, 2.72, .05, 1.12, RED); pane(6.55, 3.05, 1.25, .8); R(1.0, 4.0, 4.6, .36, '#0f3b2e'); TX('PEMBERLEY TEA  -  a proper brew', 3.3, 4.18, .24, '#f3dfa0', 'ital', 4.3); TX('LONDON CIRCLE LINE', 2.6, 2.90, .16, WH, 'sans')
for x in (1.55, 6.55): E(x, 2.55, .42, '#1a0506'); E(x, 2.5, .34, '#121213'); E(x, 2.5, .16, '#8b8b88')
for x0, back in ((8, 0), (10, 1)):
    R(x0, 2.5, 2, 3, RED); R(x0, 2.5, 2, .25, '#3a0a0c'); pane(x0+.12, 4.45, 1.76, .72); 
    if not back: R(x0+.25, 4.0, 1.5, .34, '#0c0c0d', .03); TX('24  KINGSBRIDGE', x0+1, 4.17, .24, '#ffc23a', 'sans', 1.4); pane(x0+.1, 3.12, 1.8, .82); [E(x0+q, 2.86, .13, '#fff6da') for q in (.28, 1.72)]; R(x0+.7, 2.62, .6, .16, '#f2f2ee'); TX('LN72 KBR', x0+1, 2.7, .12, '#111111')
    else: pane(x0+.5, 3.3, 1.0, .6); R(x0+.1, 2.9, .2, .5, '#ff4a2a'); R(x0+1.7, 2.9, .2, .5, '#ff4a2a'); R(x0+.35, 4.0, 1.3, .32, '#f1ede0'); TX('ALBION TYRES', x0+1, 4.16, .2, '#12305a', 'sans', 1.2); R(x0+.7, 2.62, .6, .16, '#f0c419')
# phone box side
x0 = 12; R(x0, 2.5, 1.2, 3, '#a80f16'); R(x0, 5.0, 1.2, .08, '#7d0b10'); R(x0+.14, 4.68, .92, .26, '#f2ead0'); TX('TELEPHONE', x0+.6, 4.81, .17, '#111111', 'serif', .86); R(x0+.14, 2.86, .92, 1.72, '#5c0a0e')
for i in range(3):
    for j in range(8): R(x0+.18+[0, .16, .72][i], 2.9+j*.21, [.12, .52, .12][i], .175, '#41545c' if (i+j) % 3 else '#6a7f86')
# pillar box
x0 = 13.25; R(x0, 2.5, 1.0, 2.6, '#a80f16'); R(x0, 2.5, 1, .3, '#141414'); R(x0, 4.75, 1, .1, '#7d0b10'); R(x0+.25, 4.42, .5, .12, '#160405'); R(x0+.28, 3.8, .44, .45, '#f2ead0'); [R(x0+.32, 3.86+k*.09, .36, .03, '#555555') for k in range(4)]; TX('E R', x0+.5, 3.4, .22, '#d8b24a', 'serif')
# zebra pole + beacon stripes, shop awning stripes
for k in range(8): R(14.4, 2.5+k*.375, .5, .375, '#111213' if k % 2 == 0 else '#e8e6df')
for k in range(8): R(15+k*.125, 2.5, .125, 3, '#17503a' if k % 2 == 0 else '#ece6d6')
# clock face
E(2, 7.5, 2., '#b58a34'); E(2, 7.5, 1.9, '#1a1d22'); E(2, 7.5, 1.82, '#f1ecd9')
for k in range(60): a = k*math.pi/30; r0 = 1.62 if k % 5 else 1.52; d.line((X(2+r0*math.sin(a)), Y(7.5+r0*math.cos(a)), X(2+1.76*math.sin(a)), Y(7.5+1.76*math.cos(a))), '#15171a', int(U*(.03 if k % 5 else .08)))
for k, t in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')): a = k*math.pi/6; TX(t, 2+1.24*math.sin(a), 7.5+1.24*math.cos(a), .42, '#15171a', 'serif')
for r in (.92, .55): d.ellipse((X(2-r), Y(7.5+r), X(2+r), Y(7.5-r)), None, '#8d8468', int(U*.03))
for a, l, w in ((math.radians(305), .95, .13), (math.radians(60), 1.55, .085)): u, v = np.array([math.sin(a), math.cos(a)]), np.array([math.cos(a), -math.sin(a)]); q = [np.array([2, 7.5])+p for p in (-u*.35-v*w, -u*.35+v*w, u*l*.75+v*w*.8, u*l, u*l*.75-v*w*.8)]; d.polygon([(X(p[0]), Y(p[1])) for p in q], '#0c1420')
E(2, 7.5, .13, '#0c1420')
# black cab: side, front, back
R(4, 5.5, 4, 1.5, '#121315'); d.polygon([(X(4.75), Y(6.35)), (X(5.15), Y(6.93)), (X(6.75), Y(6.93)), (X(7.2), Y(6.35))], '#2b363d'); [R(q, 6.33, .07, .62, '#121315') for q in (5.6, 6.3)]; R(4, 6.18, 4, .05, '#2b2d31'); R(4.02, 6.0, .14, .14, '#b01818'); R(7.8, 5.95, .16, .16, '#fff3cf'); [E(q, 5.66, .30, '#050505') or E(q, 5.63, .25, '#1b1b1c') or E(q, 5.63, .14, '#9a9a98') for q in (4.85, 7.15)]
for x0, back in ((4, 0), (5.75, 1)):
    R(x0, 7, 1.75, 1.5, '#121315'); R(x0+.25, 7.85, 1.25, .5, '#2b363d', .08); R(x0+.55, 8.38, .65, .12, '#ffb21a'); TX('TAXI', x0+.87, 8.44, .12, '#1a1000'); 
    if back: [R(x0+q, 7.45, .16, .25, '#c01a18') for q in (.1, 1.49)]; R(x0+.6, 7.35, .55, .14, '#f0c419')
    else: [E(x0+q, 7.55, .15, '#fff3cf') for q in (.24, 1.51)]; R(x0+.5, 7.42, .75, .32, '#5b5d60'); R(x0+.6, 7.15, .55, .14, '#f2f2ee')
# station sign, fascia, street names, flag
R(8, 5.5, 2.5, 2.5, '#ece8dc'); E(9.25, 6.75, 1.12, '#1c3f7c'); E(9.25, 6.75, .72, '#ece8dc'); R(8.05, 6.48, 2.4, .54, '#b3141a'); TX('KINGSBRIDGE', 9.25, 6.75, .34, '#ffffff', 'sans', 2.25)
R(10.5, 5.5, 5.5, 1.1, '#7d1218'); R(10.5, 5.55, 5.5, .05, '#d9b25a'); R(10.5, 6.5, 5.5, .05, '#d9b25a'); TX('KINGSBRIDGE STATION', 13.25, 6.06, .5, '#f5ecd2', 'serif', 5.1)
for k, t in enumerate((('REGENCY CRESCENT', 'W1'), ('CASTLE HILL', 'EC3'))): x0 = 10.5+k*2.75; R(x0, 6.65, 2.7, .7, '#e9e6dc', 0, '#1a1a1a', .03); TX(t[0], x0+1.12, 7.0, .25, '#15171a', 'sans', 1.95); TX(t[1], x0+2.4, 7.0, .25, '#b0131a', 'sans', .45)
x0, y0, w, h = 8, 8., 3., 1.5; R(x0, y0, w, h, '#12245c')
def diag(c, t, off=0):
    for (ax, ay, bx, by) in ((0, 0, 1, 1), (0, 1, 1, 0)): p, q = np.array([x0+ax*w, y0+ay*h]), np.array([x0+bx*w, y0+by*h]); n = np.array([-(q-p)[1], (q-p)[0]]); n /= np.linalg.norm(n); p, q = p+n*off, q+n*off; d.polygon([(X(v[0]), Y(v[1])) for v in (p-n*t, q-n*t, q+n*t, p+n*t)], c)
diag('#eeeae0', .15); diag('#b3141a', .05); R(x0, y0+h/2-.25, w, .5, '#eeeae0'); R(x0+w/2-.25, y0, .5, h, '#eeeae0'); R(x0, y0+h/2-.15, w, .3, '#b3141a'); R(x0+w/2-.15, y0, .3, h, '#b3141a')
R(0, 9.5, 16, 6.5, '#5a5a58')
# chevrons, distance boards on the free strip
for k, s in enumerate((-1, 1)):
    x0 = 11.2+k*1.2; R(x0, 7.6, 1.15, 1.15*1.5, '#17181a')
    for j in range(2): c = x0+.57; y = 7.75+j*.85; d.polygon([(X(c+s*q), Y(y+v)) for q, v in ((-.4, 0), (-.05, 0), (.4, .35), (-.05, .7), (-.4, .7), (.05, .35))], '#f4f1e6')
for k, t in enumerate(('100', '50')): x0 = 13.7+k*1.15; R(x0, 7.6, 1.1, 1.1, '#f0ede2', 0, '#b3141a', .08); TX(t, x0+.55, 8.15, .5, '#15171a', 'sans', .85)
# banners 8 x 2
for k, (t, u_, bg, fg, f, ac) in enumerate((('THAMES GRAND PRIX', 'LONDON STREET CIRCUIT', '#13284f', '#f4f1e6', 'sans', '#b3141a'), ('ALBION TYRES', 'GRIP FOR EVERY WEATHER', '#e8b90f', '#17181a', 'sans', '#17181a'), ('Pemberley Tea', 'since 1874', '#0f3b2e', '#f0dc9c', 'ital', '#c89a3a'), ('HALCYON GIN', 'DISTILLED BY THE RIVER', '#d9e4e2', '#1d4a55', 'serif', '#1d4a55'))):
    x0, y0 = (k % 2)*8, 9.5+(k//2)*2; R(x0, y0, 8, 2, bg); R(x0, y0, 8, .14, ac); R(x0, y0+1.86, 8, .14, ac); TX(t, x0+4, y0+1.18, .92, fg, f, 7.2); TX(u_, x0+4, y0+.42, .34, fg, 'sans', 5.5)
R(0, 13.5, 16, 2.5, '#101f40'); R(0, 13.5, 16, .16, '#b3141a'); R(0, 13.72, 16, .06, '#f4f1e6'); TX('LONDON', 3.6, 14.95, 1.4, '#f4f1e6', 'sans', 5.6); TX('THAMES STREET CIRCUIT', 11.3, 15.1, .72, '#f4f1e6', 'sans', 8); TX('START  -  FINISH', 11.2, 14.3, .5, '#f0b810', 'sans', 5)
im = im.resize((1024, 1024), Image.LANCZOS); a = np.asarray(im).astype(float); r = np.random.default_rng(0); from scipy.ndimage import gaussian_filter
g = 1+.05*gaussian_filter(r.normal(size=(1024, 1024)), 6)*8+.02*r.normal(size=(1024, 1024)); g[-64:] = 1; a[..., :3] *= np.clip(g, .75, 1.2)[..., None]; q = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); q.save(f'{TEX}/street_c.png'); b = Image.new('RGBA', q.size, (150, 160, 150, 255)); b.alpha_composite(q); b.convert('RGB').save(os.environ.get('SHOTS', RAW)+'/street.png')
