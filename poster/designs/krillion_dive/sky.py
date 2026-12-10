"""sky.png: boat, sun and clouds from the game's bg-sky, rearranged (uniform scale) to clear the title."""
from pathlib import Path
import numpy as np
from PIL import Image

here = Path(__file__).parent
src = Image.open(here / '../../assets/krillion/bg-sky.png').convert('RGB')
a = np.asarray(src, float)
clean = a[:, 1010]  # a column with no objects: the sky gradient
H, W = 432, 3456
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

paste((120, 140, 620, 315), 0, 10, .9)
paste((1020, 70, 1300, 340), 2090, 0, 1.35)
paste((720, 160, 1005, 280), 1990, 295, 1.2)
Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(here / 'sky.png')

# boat: opaque cut-out pasted over the sky, sitting on the waterline
boat = src.crop((330, 590, 496, 695)).convert('RGBA')
b = np.array(boat)
bgc = clean[590:695, None]
b[..., 3] = np.where(np.abs(b[..., :3] - bgc).sum(2) > 90, 255, 0)
boat = Image.fromarray(b).resize((166 * 3, 105 * 3), Image.NEAREST)
sky = Image.open(here / 'sky.png').convert('RGBA')
sky.alpha_composite(boat, (14, H - boat.height))
sky.convert('RGB').save(here / 'sky.png')
