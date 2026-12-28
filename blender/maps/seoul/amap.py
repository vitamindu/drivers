"""Texture atlas layout shared by atlas.py (painting) and the geometry scripts. uv helpers return (u0, v0, u1, v1) with v up."""
E = 1/2048
# facade.png: 64 x 64 m at 32 px/m; rows hold 4 variants of 16 m each. name: (y0, height, floors, floor height)
FAC = {'glass': (0., 15., 4, 3.75), 'comm': (15., 14., 4, 3.5), 'offi': (29., 9., 3, 3.), 'apt': (38., 11.2, 4, 2.8), 'gable': (49.2, 11.2, 4, 2.8), 'gold': (60.4, 3.6, 4, .9)}
def fac(row, var, flip=False, x0=0., x1=16., y0=0., y1=None):
    a, h, _, _ = FAC[row]; y1 = h if y1 is None else y1; u0, u1 = (var*16+x0)/64+E*.7, (var*16+x1)/64-E*.7; u0, u1 = (u1, u0) if flip else (u0, u1); return (u0, (a+y0)/64+E*.7, u1, (a+y1)/64-E*.7)
# street.png 2048 x 2048, used as base colour and emission. Pixel boxes (x0, y0, x1, y1), y down
ST = {f'shop{i}': (i % 2*1024, i//2*320, i % 2*1024+1024, i//2*320+320) for i in range(8)}
ST |= {f'v{i}': (i*64, 1280, i*64+64, 1664) for i in range(20)}                       # vertical signs 1 x 6 m
ST |= {f'led{i}': (1280+i*256, 1280, 1536+i*256, 1536) for i in range(3)}             # media screens
ST |= {f'h{i}': (1280+i % 3*256, 1536+i//3*64, 1536+i % 3*256, 1600+i//3*64) for i in range(6)}      # horizontal signs 4 x 1 m
ST |= {f'road{i}': (i*384, 1664, i*384+384, 1856) for i in range(5)}                  # overhead road signs 6 x 3 m
ST |= {'chev_l': (1920, 1664, 2048, 1792), 'chev_r': (1920, 1792, 2048, 1920), 'gantry': (0, 1856, 1536, 1984), 'check': (0, 1984, 1024, 2048), 'tower': (1536, 1856, 1600, 1984), 'warm': (1604, 1860, 1628, 1884), 'white': (1636, 1860, 1660, 1884), 'red': (1668, 1860, 1692, 1884), 'cyan': (1700, 1860, 1724, 1884), 'dark': (1732, 1860, 1756, 1884), 'amber': (1764, 1860, 1788, 1884), 'grey': (1796, 1860, 1820, 1884), 'crown': (1604, 1892, 1916, 1980), 'rain': (1024, 1984, 2048, 2048)}
def st(name, x0=0., x1=1., y0=0., y1=1.):
    a, b, c, d = ST[name]; e = .8; a, b, c, d = a+e, b+e, c-e, d-e; w, h = c-a, d-b; return ((a+w*x0)/2048, 1-(d-h*y0)/2048, (a+w*x1)/2048, 1-(d-h*y1)/2048)
# hanok.png: 16 x 16 m, rows repeat along u. name: (y0, height)
HAN = {'giwa': (0., 4.), 'stone': (4., 3.), 'wall': (7., 3.), 'dan': (10., 2.), 'gate': (12., 4.)}
def han(row, x0, x1, y0=0., y1=None):
    a, h = HAN[row]; y1 = h if y1 is None else y1; e = .02; return (x0/16, (a+y0+e)/16, x1/16, (a+y1-e)/16)
