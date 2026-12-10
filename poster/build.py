"""build.py <theme>: writes build/<theme>/poster.html (plus sky.png, and charts if the colors are new).

Canvas is 3456 x 2304 CSS px (36in x 24in). Words live in content.py, colors in themes/.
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

# Where things go in each layout. Boxes are (x, y, w, h); other pairs are (width, height) or (left, top).
LAYOUTS = {
    'wave': dict(
        sea_top=504,
        boxes={1: (40, 500, 912, 536), 2: (972, 500, 1000, 536), 3: (1992, 500, 1424, 536),
               4: (40, 1056, 912, 528), 5: (972, 1056, 1000, 528), 6: (1992, 1056, 1424, 528),
               8: (1992, 1604, 702, 576), 9: (2714, 1604, 702, 576)},
        pink=(1, 5, 7),  # pink section numbers
        flow=(856, 164),
        story=(70, 1708, 560), tone=(905, 1614), sub=(1535, 1640), spec=(850, 1808), spec_note=(600, 2103, 1350),
    ),
    # wave styling on dive's columns and gutters, pushed down to clear the waves and the footer bar
    'wave_dive': dict(
        sea_top=504,
        boxes={1: (80, 520, 880, 512), 2: (1024, 520, 960, 512), 3: (2048, 520, 1328, 512),
               4: (80, 1088, 880, 486), 5: (1024, 1088, 960, 486), 6: (2048, 1088, 1328, 486),
               8: (2048, 1630, 632, 574), 9: (2744, 1630, 632, 574)},
        pink=(1, 5, 7),
        flow=(816, 150),
        story=(80, 1736, 520), tone=(930, 1640), sub=(1570, 1655), spec=(895, 1838), spec_note=(600, 2136, 1384),
    ),
    'dive': dict(
        sea_top=432,
        boxes={1: (80, 476, 880, 524), 2: (1024, 476, 960, 524), 3: (2048, 476, 1328, 524),
               4: (80, 1056, 880, 498), 5: (1024, 1056, 960, 498), 6: (2048, 1056, 1328, 498),
               8: (2048, 1610, 632, 588), 9: (2744, 1610, 632, 588)},
        pink=(),
        flow=(816, 156),
        story=(80, 1730, 520), tone=(930, 1630), sub=(1570, 1645), spec=(895, 1840), spec_note=(600, 2136, 1384),
    ),
}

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
    name = t['layout']
    wave = name.startswith('wave')  # wave styling; 'wave_dive' has the dive's box shapes
    L = LAYOUTS[name]
    charts = '../../charts/' + plots.ensure(t).name
    sizes = plots.SIZES[name]

    def chart(file, size_key, alt, extra=''):
        w, h = sizes[size_key]
        return f'<img src="{charts}/{file}.png" style="width:{w}px;height:{h}px;display:block{extra}" alt="{alt}">'

    def box(n, title, inner, cls=''):
        x, y, w, h = L['boxes'][n]
        return (f'<section class="box {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
                f'<b class="num{" pink" if n in L["pink"] else ""}">{n:02}</b><h2>{title}</h2>{inner}</section>')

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
<p class="cap">{T.HEAT_NOTE}</p>''')

    # method diagram: wave gives each way its own color, dive uses one
    colors = list(zip(t['flow_fill'], t['flow_line'])) if wave else [('none', t['sb01'])] * 4
    line = colors[0][1]

    def node(x, y, w, h, lines, col):
        fill, stroke = col
        text = ''.join(f'<text x="{x+w/2}" y="{y+h/2+13+(i-(len(lines)-1)/2)*44}">{s}</text>' for i, s in enumerate(lines))
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="4"/>{text}'

    arrows = ''.join(f'<path d="M222 90 L300 {y}" /><path d="M590 {y} L668 90" />' for y in (32, 90, 148))
    ways = ''.join(node(304, y, 282, 52, [s], c) for y, s, c in zip((6, 64, 122), T.FLOW_WAYS, colors[1:]))
    fw, fh = L['flow']
    flow = f'''<svg width="{fw}" height="{fh}" viewBox="0 0 940 180" style="display:block;margin:8px auto">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L10 5L0 10z" fill="{line}"/></marker></defs>
<g stroke="{line}" stroke-width="4" fill="none" marker-end="url(#a)">{arrows}</g>
<g font-family="Atk" font-size="36" fill="{t['ink']}" text-anchor="middle">
{node(6, 36, 212, 110, T.FLOW_IN, colors[0])}{ways}{node(674, 36, 260, 110, T.FLOW_OUT, colors[0])}</g></svg>'''
    b4 = box(4, T.H4, f'\n<p>{T.METHOD_TEXT}</p>\n<div>{flow}</div>\n<p>{T.METHOD_NOTE}</p>')

    bar_colors = t['bars'] if wave else (t['sb02'], t['sb01'], t['sb01'])
    top = max(v for _, v in T.MATCHES)
    bars = ''.join(f'<div class="bar"><label>{n}</label><div><s style="width:{v/top*110:.0f}px;background:{c}"></s><em>{v}%</em></div></div>'
                   for (n, v), c in zip(T.MATCHES, bar_colors))
    b5 = box(5, T.H5, f'''
<p>{T.MATCH_TEXT}</p>
<div style="display:flex;gap:16px;margin:8px 0 16px;height:186px">
<div style="width:512px"><div class="bars">{bars}</div><div class="axis">{T.MATCH_AXIS}</div></div>
<div class="stat"><div>{T.STAT}</div><p>{T.STAT_TEXT}</p></div></div>
<p>{T.MOTIFS}</p>''')

    b6 = box(6, T.H6, chart('vessel', 'vessel', T.VESSEL_ALT))

    # 07: spectrum plot. The curve image is a 2234 x 824 source px crop.
    PW, PH, left = 970, 212, 118
    s = t.get('s7', t)  # section 07's colors, if it sits on a different background than the boxes
    sx, sy = PW / 2234, PH / 824
    X = lambda f: left + ((398 + (f - 360) * 22.35) - 178) * sx
    Y = lambda d: 6 + ((78 - d * 13.76) - 10) * sy
    spec = [f'<svg width="1100" height="300" viewBox="0 0 1100 300" font-family="Atk" fill="{s["ink"]}" font-size="28" style="display:block">']
    for d in (0, -20, -40):
        spec.append(f'<path d="M{left} {Y(d):.0f}H{left+PW}" stroke="{s["axis"]}" opacity=".25" stroke-width="2"/><text x="{left-10}" y="{Y(d)+10:.0f}" text-anchor="end">{d}</text>')
    for f in (360, 380, 400, 420, 440):
        spec.append(f'<text x="{X(f):.0f}" y="250" text-anchor="middle">{f}</text>')
    spec.append(f'<image href="../../charts/{plots.ensure(s).name}/spectrum.png" x="{left}" y="6" width="{PW}" height="{PH}" preserveAspectRatio="none"/>')
    spec.append(f'<path d="M{left} 6V{6+PH}H{left+PW}" fill="none" stroke="{s["axis"]}" stroke-width="3"/>')
    spec.append(f'<text x="{X(402)-22:.0f}" y="40" text-anchor="end" font-size="28" fill="{s["gold"]}">{T.TONE}</text>')
    spec.append(f'<g font-size="28"><rect x="140" y="38" width="50" height="10" fill="{s["sb01"]}"/><text x="202" y="56">{T.SITES[0]}</text><rect x="330" y="38" width="50" height="10" fill="{s["sb02"]}"/><text x="392" y="56">{T.SITES[1]}</text></g>')
    spec.append(f'<text x="{left+PW/2}" y="286" text-anchor="middle">{T.SPEC_X}</text><g text-anchor="middle" font-size="26"><text transform="translate(24,122) rotate(-90)">{T.SPEC_Y[0]}</text><text transform="translate(52,122) rotate(-90)">{T.SPEC_Y[1]}</text></g></svg>')

    (x, y, w), (tx, ty), (ux, uy), (px, py), (nx, ny, nw) = L['story'], L['tone'], L['sub'], L['spec'], L['spec_note']
    story = f'''<div class="story" style="left:{x}px;top:{y}px;width:{w}px">
<p><strong class="lead">{T.STORY_LEAD}</strong><br>{T.STORY_1}</p>
<p style="margin-top:20px">{T.STORY_2}</p></div>
<div class="tone" style="left:{tx}px;top:{ty}px">{T.TONE}</div>
<div class="sub" style="left:{ux}px;top:{uy}px">{T.TONE_SUB}</div>
<div style="position:absolute;left:{px}px;top:{py}px">{''.join(spec)}</div>
<p class="cap" style="position:absolute;left:{nx}px;top:{ny}px;width:{nw}px;text-align:center">{T.SPEC_NOTE}</p></div>'''

    # The gold shrimp goes with the outlier. Wave draws it above the section 07 box; the others have no box there.
    behind = []
    if name == 'wave':
        shrimp = '<circle cx="772" cy="1884" r="165" fill="url(#lure)"/>' + img('krillion-gold', 762, 1900, 390)
        b7 = (f'<section class="box " style="left:40px;top:1604px;width:1932px;height:576px">'
              f'<b class="num pink">07</b><h2>{T.H7}</h2></section>'
              f'<svg width="{W}" height="{H}" style="pointer-events:none">{shrimp}</svg>\n' + story)
    else:
        behind.append('<circle cx="770" cy="1850" r="150" fill="url(#lure)"/>' + img('krillion-gold', 760, 1870, 340))
        top7 = L['boxes'][8][1]
        b7 = (f'<div class="s7">\n<b class="num {"pink" if 7 in L["pink"] else "gold"}" style="left:80px;top:{top7+8}px">07</b>'
              f'<h2 class="h7" style="left:180px;top:{top7+3}px">{T.H7}</h2>\n' + story)
    if t['sky'] == 'day':  # second shrimp jumping out of the splash drawn by sky.py
        behind.insert(0, f'<g transform="rotate(-24 2050 255)">{img("krillion-gold", 2050, 255, 340)}</g>')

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

    # every string in the theme is also a CSS variable
    variables = ';'.join(f'--{k}:{v}' for k, v in t.items() if isinstance(v, str) and k != 'css')
    sheets = ['base', 'wave', 'wave_dive'] if name == 'wave_dive' else ['base', name]
    css = ''.join((ROOT / f'layouts/{s}.css').read_text() for s in sheets) + t.get('css', '')
    stops = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip(('0', '.4' if wave else '.35', '1'), t['sea']))

    return f'''<!doctype html><meta charset="utf-8"><title>{T.TITLE}</title>
<style>
:root{{{variables}}}
{css}</style>
<svg width="{W}" height="{H}"><defs>
<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>
<radialGradient id="lure"><stop offset="0" stop-color="#ffd966" stop-opacity="{t.get('lure', .65)}"/><stop offset="1" stop-color="#ffd966" stop-opacity="0"/></radialGradient>
</defs><rect y="{L['sea_top']}" width="{W}" height="{H-L['sea_top']}" fill="url(#sea)"/>{''.join(behind)}</svg>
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
    sky.draw(theme['sky'], out / 'sky.png')
    html = page(theme)
    assert '—' not in html and '&mdash;' not in html
    (out / 'poster.html').write_text(html)
