"""Header art: boat and sky from the game's bg-sky, plus a pixel-art ocean surface. draw(path) writes the PNG."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W, H = 3456, 504
P = 8  # one art pixel, in poster px

# breaking crest: w foam, l pale spray, d shade under the lip
CREST = ['.......wwwww......',
         '.....wwwwwwwww....',
         '...wwwwlllwwwww...',
         '..wwwll....dwwww..',
         '.wwll.......d.www.',
         'wwl............w.w']

# splash where the shrimp left the water (art pixels around x=2040)
SPLASH = ['..........o.................o.........',
          '....o.........................o.......',
          '.......ww..........o.......ww.........',
          '.o.....www................www.....o...',
          '........www....ww....ww..www..........',
          '...ww....www...ww....ww.www.....ww....',
          '...wwww...wwww.www..wwwwww....wwww....',
          '.....wwww..wwwwwwwwwwwwwww..wwwww.....',
          '......wwwwwwwwwwwwwwwwwwwwwwwwww......',
          '..llwwwwwwwwwwwllwwwwwllwwwwwwwwwwll..',
          'llllllwwwwwlllllllwllllllwwwwwllllllll']

def draw(path, height=H):
    """A height under 504 makes a short header: water moves up, art shrinks, sun and splash move right."""
    lift = height - H  # 0 or negative
    short = lift < 0
    src = Image.open(Path(__file__).parent / 'assets/krillion/bg-sky.png').convert('RGB')
    a = np.asarray(src, float)
    clean = a[:, 1010]  # a column with no objects: the day sky, also used to cut out sprites
    sky = day_sky(a, clean, height)
    pen = ImageDraw.Draw(sky)

    def px(i, j, color, w=1, h=1):
        pen.rectangle([i * P, j * P, (i + w) * P - 1, (j + h) * P - 1], fill=color)

    def wave(base, amp, length, phase, water, foam, pale, shade):
        """A swell leaning into each crest, with a curl stamped on top. Units: poster px."""
        def top(i):
            t = ((i * P + phase) % length) / length            # crest at .68
            s = (t / .68) ** 2.2 if t < .68 else ((1 - t) / .32) ** 1.3
            return round((base + lift - amp * s) / P)
        for i in range(W // P):
            y = top(i)
            px(i, y, water, h=height // P + 1 - y)
            px(i, y, foam)
        for k in range(-1, W // length + 2):
            c = round((k * length + .68 * length - phase) / P)  # crest column
            y = round((base + lift - amp) / P) - 1
            for r, row in enumerate(CREST):
                for q, ch in enumerate(row):
                    if ch != '.':
                        px(c - 10 + q, y + r, {'w': foam, 'l': pale, 'd': shade}[ch])
            for dx, dy, n in [(-17, 7, 4), (-8, 8, 3), (9, 8, 2), (-24, 10, 2)]:  # ripples
                px(c + dx, y + dy, pale, n)
            px(c + 10, y + 1, foam); px(c + 12, y + 3, foam)     # spray

    # boat: opaque cut-out
    b = np.array(src.crop((330, 590, 496, 695)).convert('RGBA'))
    b[..., 3] = np.where(np.abs(b[..., :3] - clean[590:695, None]).sum(2) > 90, 255, 0)
    k = 1.75 if short else 3
    boat = Image.fromarray(b).resize((round(166 * k), round(105 * k)), Image.NEAREST)

    wave(466, 40, 288, 40, '#4dbfe0', '#effcff', '#a5e6f5', '#2fa3cd')
    wave(488, 40, 376, 220, '#2493c0', '#e2f8fd', '#78d0e8', '#1a7dab')
    sky.alpha_composite(boat, (14, 478 + lift - boat.height))  # hull dips into the front wave
    pen = ImageDraw.Draw(sky)
    wave(498, 36, 312, 120, '#11678f', '#c4effa', '#4dbfe0', '#0d577c')
    # splash where the shrimp left the water (art pixels around x=2040)
    for r, row in enumerate(SPLASH):
        for q, ch in enumerate(row):
            if ch != '.':
                px((2570 if short else 2040) // P - 19 + q, (368 + lift) // P + r, {'w': '#ffffff', 'o': '#2493c0', 'l': '#a5e6f5'}[ch])
    sky.convert('RGB').save(path)


def day_sky(a, clean, H):
    rows = np.linspace(120, 695, H).astype(int)
    out = np.repeat(clean[rows][:, None], W, 1)

    def paste(box, x, y, s):
        """Add the crop's difference from the plain sky, so there are no seams."""
        x0, y0, x1, y1 = box
        d = a[y0:y1, x0:x1] - clean[y0:y1, None]
        d[np.abs(d).max(2) < 4] = 0
        # feather edges (sun glow)
        h, w = d.shape[:2]
        f = np.minimum(1, np.minimum.outer(np.minimum(np.arange(h), np.arange(h)[::-1]),
                                           np.minimum(np.arange(w), np.arange(w)[::-1])) / 12)
        d = d * f[..., None]
        size = (round(w * s), round(h * s))
        d = np.stack([np.asarray(Image.fromarray(d[..., i].astype(np.float32)).resize(size, Image.NEAREST)) for i in range(3)], 2)
        d = d[:H - y, :W - x]
        out[y:y + d.shape[0], x:x + d.shape[1]] += d

    if H < 504:
        paste((120, 140, 620, 315), 0, 2, .55)
        paste((1020, 70, 1300, 340), 2410, 0, .95)
        paste((720, 160, 1005, 280), 1900, 170, .7)
    else:
        paste((120, 140, 620, 315), 0, 10, .9)
        paste((1020, 70, 1300, 340), 2090, 0, 1.35)
        paste((720, 160, 1005, 280), 2180, 262, 1.15)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert('RGBA')
