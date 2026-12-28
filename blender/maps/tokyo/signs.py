"""Sign atlas (emission only), 2048 px: 32 vertical signs 128x512, 12 fascias 512x128, 4 screens 512x320 (tex/screen*.png from screens.py), road signs, arch, lanterns.
Glyphs: IPA P Gothic. All shop names are invented. -> out/tokyo/tex/sign_e.png; geo.SIGN_UV has the cells."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'out', 'tokyo', 'tex'); JP = '/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf'; EN = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; X = 2
A = Image.new('RGB', (2048, 2048)); rng = np.random.default_rng(3)
RED, PNK, ORG, YEL, GRN, CYN, BLU, PUR, WHT, BLK = (255,36,28), (255,50,140), (255,120,20), (255,205,40), (40,230,110), (40,220,235), (40,90,255), (170,70,255), (255,246,232), (6,6,9)
def grad(w, h, a, b, ax=0): t = np.linspace(0, 1, h if ax == 0 else w)[:, None]; g = np.array(a)*(1-t)+np.array(b)*t; g = np.repeat(g[:, None] if ax == 0 else g[None], w if ax == 0 else h, 1 if ax == 0 else 0); return Image.fromarray(g.astype(np.uint8))
def glyph(ch, size, stroke, font=JP):
    f = ImageFont.truetype(font, size); m = Image.new('L', (size*2, size*2)); d = ImageDraw.Draw(m); d.text((size/2, size/2), ch, font=f, fill=255, stroke_width=stroke)
    if ch in 'ー～〜－': m = m.rotate(90)
    b = m.getbbox(); return m.crop(b) if b else m
def mask_text(t, w, h, vertical, stroke, font=JP, pad=.10, track=1.0):
    """white-on-black mask of the text fitted into w x h"""
    m = Image.new('L', (w, h)); n = len(t); W_, H_ = w*(1-2*pad), h*(1-2*pad*(w/h if vertical else 1))
    if vertical:
        c = min(W_, H_/n/track); y0 = (h-c*track*n)/2
        for i, ch in enumerate(t):
            g = glyph(ch, int(c*.96), stroke); small = ch in 'ッャュョ・'; k = min(1, c*.96/max(g.size)); g = g.resize((max(1, int(g.width*k)), max(1, int(g.height*k)))); m.paste(g, (int((w-g.width)/2+(c*.16 if small else 0)), int(y0+i*c*track+(c*track-g.height)/2)), g)
    else:
        s = int(H_); f = ImageFont.truetype(font, s); d = ImageDraw.Draw(m)
        while s > 6:
            b = d.textbbox((0, 0), t, font=f, stroke_width=stroke)
            if b[2]-b[0] <= W_ and b[3]-b[1] <= H_: break
            s -= 2; f = ImageFont.truetype(font, s)
        d.text(((w-b[0]-b[2])/2, (h-b[1]-b[3])/2), t, font=f, fill=255, stroke_width=stroke)
    return m
def sign(t, w, h, style, c1, c2, sub=None, icon=None):
    w, h = w*X, h*X; vert = h > w; R = 8*X
    if style == 'box':                                     # backlit acrylic: bright ground, dark or white letters
        im = grad(w, h, [v*.80 for v in c1], [v*.62 for v in c1]); d = ImageDraw.Draw(im); d.rectangle((0, 0, w-1, h-1), outline=tuple(int(v*.25) for v in c1), width=4*X); d.rectangle((6*X, 6*X, w-6*X, h-6*X), outline=c2, width=2*X)
    elif style == 'duo':                                   # two-tone box with a coloured head
        im = grad(w, h, c1, [v*.8 for v in c1]); d = ImageDraw.Draw(im); q = int(w*.95); (d.rectangle((0, 0, w, q), fill=c2) if vert else d.rectangle((0, 0, int(h*.95), h), fill=c2))
    else: im = Image.new('RGB', (w, h), BLK); d = ImageDraw.Draw(im)
    sub_h = int(h*.20) if sub and vert else 0; top = int(w*.95) if (style == 'duo' and vert) else (int(w*.9) if icon and vert else 0); left = int(h*.95) if (style == 'duo' or icon) and not vert else 0
    bw, bh = w-left, h-top-sub_h; st = (3 if style != 'neon' else 1)*X if vert or style == 'neon' else 3
    m = Image.new('L', (w, h)); m.paste(mask_text(t, bw, bh, vert, st, pad=.12), (left, top))
    if sub and vert: m.paste(mask_text(sub, w, sub_h, len(sub) < 4 and False, X, pad=.14), (0, h-sub_h))
    if icon: icon(ImageDraw.Draw(m), (w/2, top/2) if vert else (left/2, h/2), min(w, h)*.34)
    if style == 'neon':
        core = m.filter(ImageFilter.MaxFilter(3)); inner = core.filter(ImageFilter.MinFilter(5)); tube = ImageChops.subtract(core.filter(ImageFilter.MaxFilter(5)), inner); dd = ImageDraw.Draw(tube); dd.rounded_rectangle((7*X, 7*X, w-7*X, h-7*X), R, outline=255, width=3*X); glow = tube.filter(ImageFilter.GaussianBlur(7*X)); g2 = m.filter(ImageFilter.GaussianBlur(14*X))
        a = np.asarray(im, float)/255; T_ = np.asarray(tube.filter(ImageFilter.GaussianBlur(X*.6)), float)[..., None]/255; G = np.asarray(glow, float)[..., None]/255; H_ = np.asarray(g2, float)[..., None]/255; F = np.asarray(m, float)[..., None]/255; c = np.array(c1)/255; e = np.array(c2)/255; im = Image.fromarray((np.clip(a+G*c*1.1+H_*e*.35+F*e*.30+T_*(c*.75+.25), 0, 1)*255).astype(np.uint8))
    else: fg = c2 if style != 'duo' else (WHT if sum(c1) < 380 else BLK); g = m.filter(ImageFilter.GaussianBlur(5*X)); im = Image.composite(Image.new('RGB', im.size, fg), Image.composite(Image.new('RGB', im.size, tuple(int(v*.5) for v in c1)), im, g.point(lambda v: v//3)) if style == 'box' else im, m)
    return im.resize((w//X, h//X), Image.LANCZOS)
def star(d, c, r): d.polygon([(c[0]+r*(1 if i % 2 == 0 else .42)*np.sin(i*np.pi/5), c[1]-r*(1 if i % 2 == 0 else .42)*np.cos(i*np.pi/5)) for i in range(10)], fill=255)
def ring(d, c, r): d.ellipse((c[0]-r, c[1]-r, c[0]+r, c[1]+r), outline=255, width=int(r*.28)); d.ellipse((c[0]-r*.35, c[1]-r*.35, c[0]+r*.35, c[1]+r*.35), fill=255)
def note(d, c, r): d.ellipse((c[0]-r*.8, c[1]+r*.3, c[0]-r*.1, c[1]+r*.85), fill=255); d.rectangle((c[0]-r*.25, c[1]-r*.9, c[0]-r*.08, c[1]+r*.6), fill=255); d.polygon([(c[0]-r*.25, c[1]-r*.95), (c[0]+r*.7, c[1]-r*.55), (c[0]+r*.7, c[1]-r*.15), (c[0]-r*.1, c[1]-r*.5)], fill=255)
def moon(d, c, r): d.ellipse((c[0]-r, c[1]-r, c[0]+r, c[1]+r), fill=255); d.ellipse((c[0]-r*.35, c[1]-r*1.05, c[0]+r*1.35, c[1]+r*.75), fill=0)
def fish(d, c, r): d.ellipse((c[0]-r, c[1]-r*.45, c[0]+r*.55, c[1]+r*.45), fill=255); d.polygon([(c[0]+r*.4, c[1]), (c[0]+r, c[1]-r*.5), (c[0]+r, c[1]+r*.5)], fill=255); d.ellipse((c[0]-r*.72, c[1]-r*.18, c[0]-r*.5, c[1]+r*.04), fill=0)
def flame(d, c, r): d.polygon([(c[0]+r*x, c[1]+r*y) for x, y in ((0,-1), (.35,-.35), (.5,-.55), (.72,.1), (.62,.65), (.2,1), (-.3,1), (-.66,.6), (-.7,.05), (-.4,-.25), (-.25,.05))], fill=255)
V = [('カラオケ星空', 'neon', PNK, CYN, None, note), ('居酒屋風月', 'box', RED, WHT, None, None), ('焼肉炎屋', 'duo', BLK, RED, None, flame), ('ラーメン龍神堂', 'box', YEL, (150,10,5), None, None), ('ホテル銀河', 'neon', PUR, PNK, None, star), ('寿司波', 'box', BLU, WHT, None, fish), ('喫茶ミルク', 'box', (120,60,25), (255,235,200), None, None), ('ゲームアストロ', 'neon', CYN, BLU, None, star),
     ('薬ハナミ', 'box', (250,240,235), RED, None, None), ('麻雀東風荘', 'box', GRN, (10,40,10), None, None), ('まんが喫茶ねこ', 'box', ORG, BLK, '24時間', None), ('酒場三日月', 'neon', ORG, YEL, None, moon), ('天ぷら小春', 'box', WHT, (170,30,20), None, None), ('ビリヤード', 'neon', GRN, CYN, None, ring), ('質大吉', 'duo', (200,20,20), YEL, None, ring), ('パチンコ金星', 'neon', YEL, RED, None, star),
     ('歯科', 'box', (235,245,250), (20,110,200), '5F', None), ('英会話ソラ', 'box', CYN, (5,30,80), None, None), ('古着モカ', 'box', PNK, WHT, None, None), ('串焼とり源', 'box', (190,20,12), YEL, None, None), ('ダーツバー月光', 'neon', BLU, CYN, None, moon), ('占い星の館', 'neon', PUR, YEL, None, star), ('中華福々', 'duo', (215,20,12), YEL, None, ring), ('電器ムラサメ', 'box', (240,240,240), (225,15,15), None, None),
     ('サウナ湯けむり', 'box', (235,120,30), WHT, None, None), ('写真館光洋', 'box', (240,235,220), BLK, None, None), ('ジャズ喫茶蒼', 'neon', CYN, PUR, None, note), ('ちゃんこ山風', 'box', (20,30,90), WHT, None, None), ('スナック蘭', 'neon', RED, PNK, None, None), ('ボウリング', 'neon', CYN, RED, None, ring), ('お好み焼まる', 'box', (200,30,20), WHT, None, None), ('ホテルみなと', 'box', (30,60,170), WHT, None, moon)]
H = [('カラオケ 星空', 'neon', PNK, CYN, note), ('居酒屋 風月', 'box', (170,18,10), (255,230,180), None), ('東京マルシェ', 'box', (245,240,230), (15,60,40), None), ('ゲームシティ アストロ', 'neon', CYN, PNK, star), ('焼肉 炎屋', 'duo', BLK, RED, flame), ('ムラサメ電器', 'box', (225,20,20), WHT, None), ('NEO ネオン横丁', 'neon', YEL, RED, None), ('CLUB 蒼月', 'neon', BLU, PUR, moon), ('ホテル銀河', 'box', (90,30,150), WHT, star), ('光洋カメラ', 'box', (20,60,190), YEL, None), ('回転寿司 波', 'duo', (20,60,160), RED, fish), ('ドラッグ ハナミ', 'box', YEL, RED, None)]
UV = {}
def put(name, im, x, y): A.paste(im, (x, y)); UV[name] = (x/2048, 1-(y+im.height)/2048, (x+im.width)/2048, 1-y/2048)
for i, (t, s, a, b, sub, ic) in enumerate(V): put(f'v{i}', sign(t, 128, 512, s, a, b, sub, ic if s != 'duo' or ic else None), i % 16*128, i//16*512)
for i, (t, s, a, b, ic) in enumerate(H): put(f'h{i}', sign(t, 512, 128, s, a, b, None, ic), i % 4*512, 1024+i//4*128)
for i in range(4):
    f = f'{TEX}/screen{i}.png'
    if os.path.exists(f): im = Image.open(f).convert('RGB').resize((512, 320), Image.LANCZOS)
    else: im = grad(512, 320, [(255,40,120), (30,60,220), (255,150,30), (20,200,160)][i], (10,10,40)); im.paste(sign(['電脳都市', '新発売', '東京', '未来'][i], 512, 200, 'neon', WHT, CYN), (0, 60))
    put(f's{i}', im, i*512, 1408)
# expressway signs (green boards, own names), arch lettering, small cells
def board(w, h, fill, draw): im = Image.new('RGB', (w*X, h*X), fill); d = ImageDraw.Draw(im); d.rounded_rectangle((4*X, 4*X, (w-4)*X, (h-4)*X), 10*X, outline=(210,225,215), width=3*X); draw(d); return im.resize((w, h), Image.LANCZOS)
def T(d, t, x, y, s, c=(225,238,228), f=JP, st=1): d.text((x*X, y*X), t, font=ImageFont.truetype(f, s*X), fill=c, stroke_width=st*X, stroke_fill=c, anchor='mm')
G_ = (0, 74, 42)
def b0(d): T(d, '東京タワー', 150, 62, 48); T(d, 'Tokyo Tower', 150, 112, 24, f=EN, st=0); T(d, '渋谷', 380, 62, 48); T(d, 'Shibuya', 380, 112, 24, f=EN, st=0); d.line((270*X, 20*X, 270*X, 172*X), fill=(210,225,215), width=3*X); [d.polygon([((x-16)*X, 160*X), ((x+16)*X, 160*X), (x*X, 140*X)], fill=(225,238,228)) for x in (150, 380)]
def b1(d): T(d, '首都湾岸線', 250, 56, 56); T(d, 'Bayshore Route', 250, 106, 26, f=EN, st=0); T(d, '湾岸 B  出口 2 km', 250, 152, 30, (255,214,60))
put('road0', board(512, 192, G_, b0), 0, 1728); put('road1', board(512, 192, G_, b1), 512, 1728)
im = Image.new('RGB', (1024, 192), BLK); im.paste(sign('新星町一番街', 1024, 192, 'neon', RED, ORG), (0, 0)); put('arch', im, 1024, 1728)
def cell(k, fn, bg=BLK): im = Image.new('RGB', (128*X, 128*X), bg); fn(ImageDraw.Draw(im), im); put(k, im.resize((128, 128), Image.LANCZOS), CX[0]*128, 1920); CX[0] += 1
CX = [0]; L_ = lambda t, c: lambda d, im: (im.paste(grad(256, 256, [v*.75 for v in c], c)), [d.line((0, y, 256, y), fill=tuple(int(v*.7) for v in c), width=2) for y in range(12, 256, 22)], T(d, t, 64, 64, 60, (20,8,6), st=2))
cell('lant0', L_('祭', (255,190,110))); cell('lant1', L_('酒', (255,60,30))); cell('lant2', L_('桜', (255,225,190)))
cell('taxi', lambda d, im: (d.rounded_rectangle((8, 60, 248, 196), 30, fill=(255,240,200)), T(d, 'TAXI', 64, 64, 34, (20,20,60), EN, 1))); cell('kuu', lambda d, im: T(d, '空車', 64, 64, 50, (255,50,20), st=1))
for sg in (1, -1): cell('chev'+('L' if sg > 0 else 'R'), lambda d, im: [d.polygon([((64+sg*(x+22))*X, 14*X), ((64+sg*(x+46))*X, 14*X), ((64+sg*(x+8))*X, 64*X), ((64+sg*(x+46))*X, 114*X), ((64+sg*(x+22))*X, 114*X), ((64+sg*(x-16))*X, 64*X)], fill=(255,150,20)) for x in (-44, 6)], (40,6,0))
cell('stop', lambda d, im: (d.polygon([(10, 20), (246, 20), (128, 236)], fill=(190,10,10)), T(d, '止まれ', 64, 34, 26, WHT))); cell('bus', lambda d, im: (d.rectangle((0, 0, 256, 256), fill=(20,90,170)), T(d, 'のりば', 64, 64, 34, WHT))); cell('P', lambda d, im: (d.rectangle((0, 0, 256, 256), fill=(15,60,190)), T(d, 'P', 64, 62, 96, WHT, EN, 1)))
cell('shrine', lambda d, im: (d.rectangle((6, 6, 250, 250), outline=(200,150,50), width=8), T(d, '花', 64, 36, 48, (235,190,90), st=1), T(d, '守', 64, 90, 48, (235,190,90), st=1)), (30,16,10))
cell('g100', lambda d, im: (d.rectangle((0, 0, 256, 256), fill=(235,235,225)), T(d, '100', 64, 64, 56, (10,10,10), EN, 0))); cell('g50', lambda d, im: (d.rectangle((0, 0, 256, 256), fill=(235,235,225)), T(d, '50', 64, 64, 66, (10,10,10), EN, 0)))
A.save(TEX+'/sign_e.png'); import json; json.dump(UV, open(TEX+'/sign_uv.json', 'w')); print(len(UV), 'signs')
