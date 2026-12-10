"""sky.png: night sky with moon and stars, boat and clouds from the game's bg-sky, plus a pixel-art ocean surface along the bottom."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

here = Path(__file__).parent
src = Image.open(here / '../../assets/krillion/bg-sky.png').convert('RGB')
a = np.asarray(src, float)
clean = a[:, 1010]  # a column with no objects: the day sky, used to cut out sprites
H, W = 504, 3456
# night gradient
stops = [0, .55, 1]
cols = np.array([(7, 16, 38), (13, 31, 63), (24, 55, 92)], float)
t = np.linspace(0, 1, H)
grad = np.stack([np.interp(t, stops, cols[:, i]) for i in range(3)], 1)
sky = Image.fromarray(np.repeat(grad[:, None], W, 1).astype(np.uint8)).convert('RGBA')

def cloud(box, x, y, s, color, alpha):
    """A game cloud as a flat dim shape."""
    x0, y0, x1, y1 = box
    m = np.abs(a[y0:y1, x0:x1] - clean[y0:y1, None]).sum(2) > 25
    m = Image.fromarray((m * alpha).astype(np.uint8))
    m = m.resize((round(m.width * s), round(m.height * s)), Image.NEAREST)
    layer = Image.new('RGBA', m.size, color)
    layer.putalpha(m)
    sky.alpha_composite(layer, (x, y))

cloud((120, 140, 620, 315), 0, 30, .9, '#4a5f92', 55)
cloud((720, 160, 1005, 280), 2200, 270, 1.4, '#6a5f98', 75)
cloud((720, 160, 1005, 280), 1880, 330, .9, '#4a5f92', 55)
cloud((720, 160, 1005, 280), 3180, 350, 1.1, '#4a5f92', 50)

P = 8  # one art pixel, in poster px
draw = ImageDraw.Draw(sky)

def px(i, j, color, w=1, h=1):
    draw.rectangle([i * P, j * P, (i + w) * P - 1, (j + h) * P - 1], fill=color)

# stars: single dots and a few plus-shaped twinkles
rng = np.random.default_rng(7)
for n in range(170):
    i, j = int(rng.integers(0, W // P)), int(rng.integers(0, 50))
    c = (200, 225, 255)
    size = 4 if rng.random() < .75 else 8
    dim = rng.uniform(.35, .9)
    base = grad[j * P]
    col = tuple(int(base[k] + (c[k] - base[k]) * dim) for k in range(3))
    draw.rectangle([i * P, j * P, i * P + size - 1, j * P + size - 1], fill=col)
for x, y in [(70, 90), (440, 56), (1960, 110), (2096, 300), (2424, 70), (2456, 250), (3432, 200)]:
    i, j = x // P, y // P
    px(i, j - 1, '#9fc4e8', h=3); px(i - 1, j, '#9fc4e8', w=3); px(i, j, '#ffffff')

# crescent moon: a disc minus an offset disc, on the art-pixel grid
MX, MY, R = 2272 // P, 176 // P, 11
for j in range(-R, R + 1):
    for i in range(-R, R + 1):
        if i * i + j * j <= R * R + 4 and (i - 7) ** 2 + (j + 3) ** 2 > 81:
            px(MX + i, MY + j, '#f2f7ff')

# breaking crest: w foam, l pale spray, d shade under the lip
CREST = ['.......wwwww......',
         '.....wwwwwwwww....',
         '...wwwwlllwwwww...',
         '..wwwll....dwwww..',
         '.wwll.......d.www.',
         'wwl............w.w']

def wave(base, amp, length, phase, water, foam, pale, shade):
    """A swell leaning into each crest, with a curl stamped on top. Units: poster px."""
    def top(i):
        t = ((i * P + phase) % length) / length            # crest at .68
        s = (t / .68) ** 2.2 if t < .68 else ((1 - t) / .32) ** 1.3
        return round((base - amp * s) / P)
    for i in range(W // P):
        y = top(i)
        px(i, y, water, h=H // P - y)
        px(i, y, foam)
    for k in range(-1, W // length + 2):
        c = round((k * length + .68 * length - phase) / P)  # crest column
        y = round((base - amp) / P) - 1
        for r, row in enumerate(CREST):
            for q, ch in enumerate(row):
                if ch != '.':
                    px(c - 10 + q, y + r, {'w': foam, 'l': pale, 'd': shade}[ch])
        for dx, dy, n in [(-17, 7, 4), (-8, 8, 3), (9, 8, 2), (-24, 10, 2)]:  # ripples
            px(c + dx, y + dy, pale, n)
        px(c + 10, y + 1, foam); px(c + 12, y + 3, foam)     # spray

wave(466, 40, 288, 40, '#163a5c', '#3d6a8e', '#264f73', '#122f4d')
wave(488, 40, 376, 220, '#102e4d', '#305a7e', '#1e4366', '#0c2540')

# boat: cut-out turned into a dim silhouette, flag stays pink
b = np.array(src.crop((330, 590, 496, 695)).convert('RGBA'))
b[..., 3] = np.where(np.abs(b[..., :3] - clean[590:695, None]).sum(2) > 90, 255, 0)
r, g, bl = (b[..., i].astype(int) for i in range(3))
flag = (r > 180) & (r - g > 60)
b[..., :3] = np.where(flag[..., None], (232, 90, 128), (5, 13, 28))
boat = Image.fromarray(b).resize((166 * 3, 105 * 3), Image.NEAREST)
sky.alpha_composite(boat, (14, 478 - boat.height))
draw = ImageDraw.Draw(sky)

wave(498, 36, 312, 120, '#0c2745', '#254c70', '#163758', '#091f38')
sky.convert('RGB').save(here / 'sky.png')
