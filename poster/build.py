"""build.py <theme>: writes build/<theme>/poster.html (plus sky.png, and charts if the colors are new).

Canvas is 3456 x 2304 CSS px (36in x 24in). Words live in content.py, colors in themes/, styling in style.css.
"""
import sys
from importlib import import_module
from pathlib import Path

import content as T
import plots
import sky

ROOT = Path(__file__).resolve().parent
W, H = 3456, 2304
A = '../../assets/'

# Where things go. Boxes are (x, y, w, h); other pairs are (width, height) or (left, top). 07 has no number here.
BOXES = {1: (40, 500, 912, 536), 2: (972, 500, 1000, 536), 3: (1992, 500, 1424, 536),
         4: (40, 1056, 912, 528), 5: (972, 1056, 1000, 528), 6: (1992, 1056, 1424, 528),
         7: (40, 1604, 1932, 576), 8: (1992, 1604, 702, 576), 9: (2714, 1604, 702, 576)}
SEA_TOP = 504
# parts of section 07: shrimp (cx, cy, size), spectrum plot height, the rest (left, top) or (left, top, width)
S7 = dict(shrimp=(762, 1900, 390), story=(70, 1708, 560), tone=(905, 1614), sub=(1535, 1640), spec=(850, 1808),
          note=(600, 2103, 1350), plot_h=212)

SPEAKER = ['.....kk......', '....kkk...k..', '...kkkk....k.', 'kkkkkkk.k..k.', 'kkkkkkk..k..k',
           'kkkkkkk..k..k', 'kkkkkkk.k..k.', '...kkkk....k.', '....kkk...k..', '.....kk......']


def sprite(rows, s):
    out = []
    for j, r in enumerate(rows):
        i = 0
        while i < len(r):
            n = 1
            while i + n < len(r) and r[i + n] == r[i]:
                n += 1
            if r[i] == 'k':
                out.append(f'<rect x="{i*s}" y="{j*s}" width="{n*s+.5}" height="{s+.5}" fill="#0b1626"/>')
            i += n
    return ''.join(out)


def img(name, cx, cy, size):
    """Square game sprite, mirrored, centred on (cx, cy); the PNGs have ~20% transparent padding."""
    return (f'<image href="{A}krillion/{name}.png" x="{cx-size/2}" y="{cy-size/2}" width="{size}" height="{size}" '
            f'transform="translate({2*cx},0) scale(-1,1)" style="image-rendering:pixelated"/>')


def page(t):
    vars(T).update(t.get('text', {}))  # a design may replace strings from content.py
    sizes = {**plots.SIZES, **t.get('sizes', {})}  # and resize charts
    L = t.get('layout', {})  # and move things around
    boxes = L.get('boxes', BOXES)
    sea_top = L.get('sky_h', SEA_TOP)
    p7 = {**S7, **L.get('s7', {})}
    charts = '../../charts/' + plots.ensure(t, sizes).name

    def chart(file, size_key, alt, extra=''):
        w, h = sizes[size_key]
        return f'<img src="{charts}/{file}.png" style="width:{w}px;height:{h}px;display:block{extra}" alt="{alt}">'

    def box(n, title, inner, cls=''):
        x, y, w, h = boxes[n]
        return (f'<section id="b{n}" class="box {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
                f'<b class="num">{n:02}</b><h2>{title}</h2>{inner}</section>')

    questions = ''.join(f'\n<li><i>{i}.</i><span>{q}</span></li>' for i, q in enumerate(T.QUESTIONS, 1))
    b1 = box(1, T.H1, f'\n<p>{T.INTRO}</p>\n<ol class="q">{questions}\n</ol>')

    facts = ''.join(f'<tr class="{"key" if key else ""}"><th>{a}</th><td>{b}</td></tr>' for a, b, key in T.FACTS)
    b2 = box(2, T.H2, f'''
<div style="display:flex;gap:26px">
<figure class="map"><img src="{A}map_stellwagen.png" alt="{T.MAP_ALT}"><figcaption>{T.MAP_CREDIT}</figcaption></figure>
<table>{facts}</table></div>
<p class="cap" style="margin-top:20px">{T.DATA_NOTE}</p>''')

    b3 = box(3, T.H3, f'''
<p>{T.HEAT_TEXT}</p>
{chart('heatmaps', 'heat', T.HEAT_ALT, ';margin:2px 0')}
{f'<p class="cap">{T.HEAT_NOTE}</p>' if T.HEAT_NOTE else ''}''')

    # method diagram: input/output, then one color per way
    colors = list(zip(t['flow_fill'], t['flow_line']))
    line = colors[0][1]

    def node(x, y, w, h, lines, col):
        fill, stroke = col
        text = ''.join(f'<text x="{x+w/2}" y="{y+h/2+13+(i-(len(lines)-1)/2)*44}">{s}</text>' for i, s in enumerate(lines))
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="4"/>{text}'

    arrows = ''.join(f'<path d="M222 90 L300 {y}" /><path d="M590 {y} L668 90" />' for y in (32, 90, 148))
    ways = ''.join(node(304, y, 282, 52, [s], c) for y, s, c in zip((6, 64, 122), T.FLOW_WAYS, colors[1:]))
    flow = f'''<svg width="856" height="164" viewBox="0 0 940 180" style="display:block;margin:8px auto">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L10 5L0 10z" fill="{line}"/></marker></defs>
<g stroke="{line}" stroke-width="4" fill="none" marker-end="url(#a)">{arrows}</g>
<g font-family="Atk" font-size="36" fill="{t['ink']}" text-anchor="middle">
{node(6, 36, 212, 110, T.FLOW_IN, colors[0])}{ways}{node(674, 36, 260, 110, T.FLOW_OUT, colors[0])}</g></svg>'''
    b4 = box(4, T.H4, f'\n<p>{T.METHOD_TEXT}</p>\n<div>{flow}</div>\n<p>{T.METHOD_NOTE}</p>')

    top = max(v for _, v in T.MATCHES)
    bars = ''.join(f'<div class="bar"><label>{n}</label><div><s style="width:{v/top*L.get("bar_px", 110):.0f}px;background:{c}"></s><em>{v}%</em></div></div>'
                   for (n, v), c in zip(T.MATCHES, t['bars']))
    b5 = box(5, T.H5, f'''
<p>{T.MATCH_TEXT}</p>
<div style="display:flex;gap:16px;margin:8px 0 16px;height:186px">
<div style="width:512px"><div class="bars">{bars}</div><div class="axis">{T.MATCH_AXIS}</div></div>
<div class="stat"><div>{T.STAT}</div><p>{T.STAT_TEXT}</p></div></div>
<p>{T.MOTIFS}</p>''')

    b6 = box(6, T.H6, (f'<p>{T.VESSEL_NOTE}</p>' if T.VESSEL_NOTE else '') + chart('vessel', 'vessel', T.VESSEL_ALT))

    # 07: spectrum plot. The curve image is a 2234 x 824 source px crop.
    PW, PH, left = 970, p7['plot_h'], 118
    grow = PH - 212
    s = t['s7']
    sx, sy = PW / 2234, PH / 824
    X = lambda f: left + ((398 + (f - 360) * 22.35) - 178) * sx
    Y = lambda d: 6 + ((78 - d * 13.76) - 10) * sy
    spec = [f'<svg width="1100" height="{300+grow}" viewBox="0 0 1100 {300+grow}" font-family="Atk" fill="{s["ink"]}" font-size="28" style="display:block">']
    for d in (0, -20, -40):
        spec.append(f'<path d="M{left} {Y(d):.0f}H{left+PW}" stroke="{s["axis"]}" opacity=".25" stroke-width="2"/><text x="{left-10}" y="{Y(d)+10:.0f}" text-anchor="end">{d}</text>')
    for f in (360, 380, 400, 420, 440):
        spec.append(f'<text x="{X(f):.0f}" y="{PH+38}" text-anchor="middle">{f}</text>')
    spec.append(f'<image href="{charts}/spectrum.png" x="{left}" y="6" width="{PW}" height="{PH}" preserveAspectRatio="none"/>')
    spec.append(f'<path d="M{left} 6V{6+PH}H{left+PW}" fill="none" stroke="{s["axis"]}" stroke-width="3"/>')
    spec.append(f'<text x="{X(402)-22:.0f}" y="40" text-anchor="end" font-size="28" fill="{s["gold"]}">{T.TONE}</text>')
    spec.append(f'<g font-size="28"><rect x="140" y="38" width="50" height="10" fill="{s["sb01"]}"/><text x="202" y="56">{T.SITES[0]}</text><rect x="330" y="38" width="50" height="10" fill="{s["sb02"]}"/><text x="392" y="56">{T.SITES[1]}</text></g>')
    spec.append(f'<text x="{left+PW/2}" y="{PH+74}" text-anchor="middle">{T.SPEC_X}</text><g text-anchor="middle" font-size="26"><text transform="translate(24,{PH//2+16}) rotate(-90)">{T.SPEC_Y[0]}</text><text transform="translate(52,{PH//2+16}) rotate(-90)">{T.SPEC_Y[1]}</text></g></svg>')

    # the gold shrimp goes with the outlier, drawn above the section 07 title
    sx7, sy7, size = p7['shrimp']
    shrimp = (f'<circle cx="{sx7+10}" cy="{sy7-16}" r="{size*165//390}" fill="url(#lure)"/>'
              + img('krillion-gold', sx7, sy7, size))
    at = {k: f'left:{v[0]}px;top:{v[1]}px' + (f';width:{v[2]}px' if len(v) > 2 else '')
          for k, v in p7.items() if k not in ('shrimp', 'plot_h')}
    b7 = box(7, T.H7, '', 'open') + f'''<svg width="{W}" height="{H}" style="pointer-events:none">{shrimp}</svg>
<div class="s7">
<div class="story" style="{at["story"]}">
<p><strong class="lead">{T.STORY_LEAD}</strong><br>{T.STORY_1}</p>
<p style="margin-top:20px">{T.STORY_2}</p></div>
<div class="tone" style="{at["tone"]}">{T.TONE}</div>
<div class="sub" style="{at["sub"]}">{T.TONE_SUB}</div>
<div style="position:absolute;{at["spec"]}">{''.join(spec)}</div>
<p class="cap" style="position:absolute;{at["note"]};text-align:center">{T.SPEC_NOTE}</p></div>'''
    # second shrimp jumping out of the splash drawn by sky.py
    jx, jy, jsize = L.get('jump', (2050, 255, 340))
    jump = f'<g transform="rotate(-24 {jx} {jy})">{img("krillion-gold", jx, jy, jsize)}</g>'

    b8 = box(8, T.H8, f'''
<p>{T.RARE_TEXT}</p>
{chart('rarity', 'rare', T.RARE_ALT, ';margin:2px 0')}
<p class="cap">{T.RARE_NOTE}</p>''', 'two')

    ethics = ''.join(f'\n<li>{e}</li>' for e in T.ETHICS)
    b9 = box(9, T.H9, f'\n<ul class="eth">{ethics}\n</ul>', 'two')

    listen = f'''<div class="listen">
<div class="lt">{T.LISTEN_TITLE}</div>
<svg class="spk" width="156" height="120" viewBox="0 0 130 100">{sprite(SPEAKER, 10)}</svg>
<p>{T.LISTEN_TEXT}</p>
</div>'''

    # every string in the theme is also a CSS variable; section 07 overrides some of them
    def variables(d):
        return ';'.join(f'--{k}:{v}' for k, v in d.items() if isinstance(v, str))

    css = (ROOT / 'style.css').read_text()
    stops = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip(L.get('sea_stops', ('0', '.4', '1')), t['sea']))

    return f'''<!doctype html><meta charset="utf-8"><title>{T.TITLE}</title>
<style>
:root{{{variables(t)}}}
.s7{{{variables(s)}}}
{css}{L.get('css', '')}</style>
<svg width="{W}" height="{H}"><defs>
<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>
<radialGradient id="lure"><stop offset="0" stop-color="#ffd966" stop-opacity="0.65"/><stop offset="1" stop-color="#ffd966" stop-opacity="0"/></radialGradient>
</defs><rect y="{sea_top}" width="{W}" height="{H-sea_top}" fill="url(#sea)"/>{jump}</svg>
<div class="head"><div class="eye">{T.EYEBROW}</div>
<h1>{T.HEADLINE}</h1>
<div class="auth">{T.AUTHORS}</div></div>
{listen}{b1}{b2}{b3}{b4}{b5}{b6}{b7}{b8}{b9}
<footer><img src="{A}noaa_logo.png" alt="NOAA"><p>{T.FOOTER}</p></footer>
'''


if __name__ == '__main__':
    name = sys.argv[1]
    theme = import_module(f'themes.{name}').theme
    out = ROOT / 'build' / name
    out.mkdir(parents=True, exist_ok=True)
    sky.draw(out / 'sky.png', theme.get('layout', {}).get('sky_h', SEA_TOP))
    html = page(theme)
    assert '—' not in html and '&mdash;' not in html
    (out / 'poster.html').write_text(html)
