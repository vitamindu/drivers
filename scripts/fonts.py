"""Builds src/fonts/ and src/styles/fonts.css. Needed again only when new Korean text should load with the first file
(anything else still shows, from the split files).
  python3 scripts/fonts.py <wanted-sans npm package dir> <@fontsource-variable/sofia-sans-extra-condensed package dir>      needs: fonttools, brotli
Both fonts are under the SIL Open Font License; "Drivers Display" is our narrowed, slanted cut of Wanted Sans Black."""
import glob, math, os, re, shutil, sys
from fontTools import subset
from fontTools.misc.transform import Transform
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, SO = sys.argv[1:3]; OUT = R + '/src/fonts'
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT + '/split')
text = ''.join(open(f, encoding='utf8').read() for f in glob.glob(R + '/src/app/**/*.js', recursive=True) + glob.glob(R + '/src/*.js') + glob.glob(R + '/src/game/*.js') + [R + '/index.html'])
chars = sorted({ord(c) for c in text if ord(c) >= 32} | set(range(32, 127)) | {ord(c) for c in '·×…–—‘’“”°→←₩'})
def cut(font, path, cps, feats=('kern', 'liga', 'calt', 'ccmp', 'tnum', 'locl', 'mark', 'mkmk')):
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = list(feats); o.hinting = False; o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17, 25]; o.notdef_outline = True
    s = subset.Subsetter(o); s.populate(unicodes=cps); s.subset(font); font.flavor = 'woff2'; font.save(path); print(os.path.basename(path), os.path.getsize(path), len(font.getBestCmap()))
def rng(cps):
    out = []; cps = sorted(cps); i = 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1: j += 1
        out.append(f'U+{cps[i]:x}' + (f'-{cps[j]:x}' if j > i else '')); i = j + 1
    return ','.join(out)
var = glob.glob(W + '/fonts/webfonts/variable/complete/woff2/*.woff2')[0]
def rename(f, name):      # the licence reserves the original name for unchanged files
    for n in f['name'].names:
        if n.nameID in (1, 3, 4, 6, 16, 25): n.string = name.replace(' ', '') if n.nameID in (6, 25) else name
have = [c for c in chars if c in TTFont(var).getBestCmap()]; f = TTFont(var); rename(f, 'Drivers Text')
cut(f, OUT + '/drivers-text.woff2', have)
# display cut: weight 900, 86 % wide, 9 degrees
f = instancer.instantiateVariableFont(TTFont(var), {'wght': 900}); t = Transform(.86, 0, math.tan(math.radians(9)) * 1, 1, 0, 0); gs = f.getGlyphSet(); new = {}
hang = [c for c in have if c >= 0x2000 or c in range(32, 127)]
keep = set(f.getBestCmap()[c] for c in hang) | {'.notdef'}
for g in f.getGlyphOrder():
    pen = TTGlyphPen(None); rec = DecomposingRecordingPen(gs); gs[g].draw(rec); rec.replay(TransformPen(pen, t)); new[g] = pen.glyph()
for g, o in new.items(): f['glyf'][g] = o; a, l = f['hmtx'][g]; o.recalcBounds(f['glyf']); f['hmtx'][g] = (round(a * .86), getattr(o, 'xMin', 0) or 0)
for tag in ('GPOS', 'GSUB', 'GDEF', 'STAT'):
    if tag in f: del f[tag]
rename(f, 'Drivers Display')
f['post'].italicAngle = -9
cut(f, OUT + '/drivers-display.woff2', hang, ())
css = open(W + '/fonts/webfonts/variable/split/WantedSansVariable.css', encoding='utf8').read(); faces = []
for b in re.findall(r'@font-face\s*{(.*?)}', css, re.S):
    u = os.path.basename(re.search(r'url\(["\']?([^"\')]+)', b)[1]); r = re.search(r'unicode-range:\s*([^;}]+)', b)[1]
    shutil.copy(W + '/fonts/webfonts/variable/split/woff2/' + u, OUT + '/split/' + u); faces.append((f'split/{u}', re.sub(r'\s+', '', r)))
faces.append(('drivers-text.woff2', rng(have)))      # last: preferred for every character it has
L = [f"@font-face {{ font-family: 'Drivers Text'; font-weight: 400 1000; font-display: swap; src: url('../fonts/{u}') format('woff2'); unicode-range: {r} }}" for u, r in faces]
for st in ('normal', 'italic'):      # the display cut is slanted already: serve it for both
    L.append(f"@font-face {{ font-family: 'Drivers Display'; font-style: {st}; font-weight: 100 1000; font-display: swap; src: url('../fonts/drivers-display.woff2') format('woff2'); unicode-range: U+20-7e,U+b7,U+2013-2026,U+3131-318e,U+ac00-d7a3 }}")
    n = f'sofia-sans-extra-condensed-latin-wght-{st}.woff2'; shutil.copy(f'{SO}/files/{n}', OUT + '/' + n)
    L.append(f"@font-face {{ font-family: 'Sofia Sans Extra Condensed'; font-style: {st}; font-weight: 1 1000; font-display: swap; src: url('../fonts/{n}') format('woff2'); unicode-range: U+20-7e,U+a0-ff,U+2013,U+2014,U+2018-201d,U+2026 }}")
shutil.copy(W + '/fonts/OFL.txt', OUT + '/OFL-Wanted-Sans.txt'); shutil.copy(SO + '/LICENSE', OUT + '/OFL-Sofia-Sans.txt')
open(R + '/src/styles/fonts.css', 'w').write('/* made by scripts/fonts.py */\n' + '\n'.join(L) + '\n')
