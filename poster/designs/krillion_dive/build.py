"""Writes poster.html. Canvas is 3456 x 2304 CSS px (36in x 24in)."""
from pathlib import Path

C = {'k': '#0b1626'}
A = '../../assets/krillion/'

def sprite(rows, x, y, s, flip=False, op=1):
    W = max(map(len, rows))
    out = []
    for j, r in enumerate(rows):
        i = 0
        while i < len(r):
            n = 1
            while i + n < len(r) and r[i + n] == r[i]:
                n += 1
            if r[i] in C:
                out.append(f'<rect x="{i*s}" y="{j*s}" width="{n*s+.5}" height="{s+.5}" fill="{C[r[i]]}"/>')
            i += n
    t = f'translate({x+W*s},{y}) scale(-1,1)' if flip else f'translate({x},{y})'
    return f'<g transform="{t}" opacity="{op}">{"".join(out)}</g>'

SPEAKER = ['.....kk......', '....kkk...k..', '...kkkk....k.', 'kkkkkkk.k..k.', 'kkkkkkk..k..k',
           'kkkkkkk..k..k', 'kkkkkkk.k..k.', '...kkkk....k.', '....kkk...k..', '.....kk......']


def img(name, cx, cy, size, flip=False, op=1):
    """Square game sprite centred on (cx, cy); the PNGs have ~20% transparent padding."""
    t = f'translate({2*cx},0) scale(-1,1)' if flip else ''
    return (f'<image href="{A}{name}.png" x="{cx-size/2}" y="{cy-size/2}" width="{size}" height="{size}" '
            f'transform="{t}" opacity="{op}" style="image-rendering:pixelated"/>')

W, H = 3456, 2304
SEA = 432
# calm water: one gradient, a faint trench floor
bg = [f'<rect y="{SEA}" width="{W}" height="{H-SEA}" fill="url(#sea)"/>']

# THE DIVE LINE: boat -> 01..09, only ever visible in the gutters. Rows read left to right.
path = ('M262 428V476 M960 740H1024 M1984 740H2048 '
        'M2712 1000V1028H520V1056 M960 1305H1024 M1984 1305H2048 '
        'M2712 1554V1582H520V1610 M1984 1900H2048 M2680 1900H2744')
# no connector lines: bg.append(f'<path d="{path}" fill="none" stroke="#bfefff" stroke-width="7" stroke-dasharray="1 18" stroke-linecap="round" stroke-linejoin="round"/>')
def arrow(x, y, ang):
    return f'<path transform="translate({x},{y}) rotate({ang})" d="M-10 -18L12 0L-10 18" fill="none" stroke="#bfefff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
fg = []

# 07 creature: the gold shrimp lights the tone
fg.append('<circle cx="770" cy="1850" r="150" fill="url(#lure)"/>')
fg.append(img('krillion-gold', 760, 1870, 340, flip=True))  # one in a krillion: the outlier

def box(n, title, x, y, w, h, inner, cls=''):
    return (f'<section class="box {cls}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<b class="num">{n}</b><h2>{title}</h2>{inner}</section>')

b1 = box('01', 'PROBLEM &amp; RESEARCH QUESTIONS', 80, 476, 880, 524, '''
<p>Ocean sound is a mixture of wind, vessels, animals and other sources. We ask:</p>
<ol class="q">
<li><i>1.</i><span>Which days sound alike?</span></li>
<li><i>2.</i><span>Does the definition of similarity change the answer?</span></li>
<li><i>3.</i><span>Can we investigate an unusual day in the original audio?</span></li>
</ol>''')

rows = [('Place', 'Stellwagen Bank'), ('Source', 'NOAA SanctSound'), ('Years', '2018&ndash;2021'),
        ('Hourly records', '26,873'), ('Bands/hour', '33'), ('Complete days', '1,101')]
b2 = box('02', 'DATA &amp; STUDY LOCATION', 1024, 476, 960, 524, f'''
<div style="display:flex;gap:26px">
<figure class="map"><img src="../../assets/map_stellwagen.png" alt="Stellwagen Bank map"><figcaption>Map: NOAA</figcaption></figure>
<table>{''.join(f'<tr class="{"key" if a in ("Hourly records", "Complete days") else ""}"><th>{a}</th><td>{b}</td></tr>' for a, b in rows)}</table></div>
<p class="cap" style="margin-top:20px">NOAA map. Main analysis: site SB01; selected follow-up: SB02. Weather, vessel and animal detections provide context.</p>''')

b3 = box('03', 'TWO DAYS, DIFFERENT SOUNDS', 2048, 476, 1328, 524, '''
<p>Each day is a <strong>24 &times; 33 matrix</strong>. These days have similar mean band levels but different frequency patterns.</p>
<img src="heatmaps.png" style="width:1264px;height:250px;display:block;margin:2px 0" alt="Two daily heatmaps">
<p class="cap">Each column is an hour, each row a frequency band. Both days share the same color scale; warm colors show higher measured levels.</p>''')

arrows = ''.join(f'<path d="M222 90 L300 {y}" /><path d="M590 {y} L668 90" />' for y in (32, 90, 148))
def node(x, y, w, h, lines, col):
    t = ''.join(f'<text x="{x+w/2}" y="{y+h/2+13+(i-(len(lines)-1)/2)*44}">{s}</text>' for i, s in enumerate(lines))
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="{col}" stroke-width="4"/>{t}'
flow = f'''<svg width="940" height="180" viewBox="0 0 940 180" style="display:block;margin:8px auto">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L10 5L0 10z" fill="#4fe3ff"/></marker></defs>
<g stroke="#4fe3ff" stroke-width="4" fill="none" marker-end="url(#a)">{arrows}</g>
<g font-family="Atk" font-size="36" fill="#eaf6ff" text-anchor="middle">
{node(6,36,212,110,['daily','matrix'],'#4fe3ff')}{node(304,6,282,52,['level'],'#4fe3ff')}{node(304,64,282,52,['shape'],'#4fe3ff')}{node(304,122,282,52,['daily timing'],'#4fe3ff')}{node(674,36,260,110,['distance','+ neighbors'],'#4fe3ff')}</g></svg>'''
b4 = box('04', 'METHODS: DISTANCE &amp; k-NN', 80, 1056, 880, 498, f'''
<p>Transform each day in three ways, then compare the resulting 792 values.</p>
<div>{flow.replace('width="940" height="180"', 'width="816" height="156"')}</div>
<p><strong>Level</strong> keeps sound-level differences. <strong>Shape</strong> removes an hourly offset to compare relative bands. <strong>Daily timing</strong> compares changes within each day.</p>''')

bars = ''.join(f'<div class="bar"><label>{n}</label><div><s style="width:{v/23*110:.0f}px;background:{c}"></s><em>{v}%</em></div></div>'
               for n, v, c in [('Level vs. shape', 21.3, '#ff5c8a'), ('Level vs. daily timing', 23.0, '#4fe3ff'), ('Shape vs. daily timing', 10.6, '#4fe3ff')])
b5 = box('05', 'RESULTS: WHICH DAYS MATCH?', 1024, 1056, 960, 498, f'''
<p>We find each day&rsquo;s nearest neighbor using RMS Euclidean distance. Neighbors are at least 14 days apart.</p>
<div style="display:flex;gap:16px;margin:8px 0 16px;height:186px">
<div style="width:512px"><div class="bars">{bars}</div><div class="axis">Days with the same nearest neighbor (%)</div></div>
<div class="stat"><div>21.3%</div><p>of days share the same nearest neighbor under level and shape distances.</p></div></div>
<p><strong>Motifs:</strong> closest pairs. <strong>Outliers:</strong> days far from their ten nearest neighbors.</p>''')

b6 = box('06', 'DAILY RHYTHM: 13:00 VS 18:00 UTC', 2048, 1056, 1328, 498,
         '<img src="vessel.png" style="width:1264px;height:360px;display:block" alt="Vessel minutes by hour, weekdays and weekends">')

# 07: open water, no box. spectrum crop is 2234 x 824 source px
PW, PH, L = 970, 212, 118
sx, sy = PW / 2234, PH / 824
X = lambda f: L + ((398 + (f - 360) * 22.35) - 178) * sx
Y = lambda d: 6 + ((78 - d * 13.76) - 10) * sy
spec = [f'<svg width="1100" height="300" viewBox="0 0 1100 300" font-family="Atk" fill="#eaf6ff" font-size="28" style="display:block">']
for d in (0, -20, -40):
    spec.append(f'<path d="M{L} {Y(d):.0f}H{L+PW}" stroke="#7fa8c4" opacity=".25" stroke-width="2"/><text x="{L-10}" y="{Y(d)+10:.0f}" text-anchor="end">{d}</text>')
for f in (360, 380, 400, 420, 440):
    spec.append(f'<text x="{X(f):.0f}" y="250" text-anchor="middle">{f}</text>')
spec.append(f'<image href="spectrum.png" x="{L}" y="6" width="{PW}" height="{PH}" preserveAspectRatio="none"/>')
spec.append(f'<path d="M{L} 6V{6+PH}H{L+PW}" fill="none" stroke="#7fa8c4" stroke-width="3"/>')
spec.append(f'<text x="{X(402)-22:.0f}" y="40" text-anchor="end" font-size="28" fill="#ffd966">402 Hz</text>')
spec.append('<g font-size="28"><rect x="140" y="38" width="50" height="10" fill="#4fe3ff"/><text x="202" y="56">SB01</text><rect x="330" y="38" width="50" height="10" fill="#ff5c8a"/><text x="392" y="56">SB02</text></g>')
spec.append(f'<text x="{L+PW/2}" y="286" text-anchor="middle">Frequency (Hz)</text><g text-anchor="middle" font-size="26"><text transform="translate(24,122) rotate(-90)">Level relative to</text><text transform="translate(52,122) rotate(-90)">each clip&#8217;s peak (dB)</text></g></svg>')

b7 = f'''<div class="s7">
<b class="num gold" style="left:80px;top:1618px">07</b><h2 class="h7" style="left:180px;top:1613px">OUTLIER INVESTIGATION</h2>
<div class="story" style="left:80px;top:1730px;width:520px">
<p><strong class="y">One mystery, two hydrophones.</strong><br>The most unusual shape-only day was October 2, 2020. A 400 Hz-band contrast raised a question: sound in the water or a recorder artifact?</p>
<p style="margin-top:20px">On October 2, both sites also recorded similar tones: about 432 Hz at SB01 and 431 Hz at SB02. This supports a shared sound in the water for those events.</p></div>
<div class="tone" style="left:930px;top:1630px">402 Hz</div>
<div class="sub" style="left:1570px;top:1645px">TWO SITES<br>ONE TONE<span>Separate event: March 10, 2021</span></div>
<div style="position:absolute;left:895px;top:1840px">{''.join(spec)}</div>
<p class="cap" style="position:absolute;left:600px;top:2136px;width:1384px;text-align:center">Two simultaneous 60-second recordings, March 10, 2021, 09:19:42 UTC. Both sites peak near 402 Hz.<br>Curves are normalized separately; heights do not compare absolute levels.</p></div>'''

b8 = box('08', 'HOW RARE WAS<br>OCTOBER 2?', 2048, 1610, 632, 588, '''
<p>Its strongest hourly 400 Hz-band contrast ranked <strong class="rare">6th of 1,101 days</strong>.</p>
<img src="rarity.png" style="width:568px;height:190px;display:block;margin:2px 0" alt="Daily rank of 400 Hz contrast">
<p class="cap">Contrast = 400 Hz band minus the mean of the neighboring 315 and 500 Hz bands. This is a post-hoc descriptive rank, not a source identification. October 2&rsquo;s deployment was unverified: quality review was incomplete.</p>''', 'two')

b9 = box('09', 'ETHICS', 2744, 1610, 632, 588, '''
<ul class="eth">
<li><strong>A pattern is not a confirmed event.</strong> An unusual day does not tell us whether a whale, vessel, weather or equipment caused it.</li>
<li><strong>No detection is not no animal.</strong> Detection rates are not animal counts.</li>
<li><strong>No boats are identified.</strong> Vessel minutes should not be used to accuse anyone.</li>
</ul>''', 'two')

listen = f'''<div class="listen">
<div class="lt">LISTEN TO<br>THE RHYTHM</div>
<svg class="spk" width="156" height="120" viewBox="0 0 130 100">{sprite(SPEAKER, 0, 0, 10)}</svg>
<p>Can you identify the sound?<br>Hear both recordings with us.</p>
</div>'''

html = f'''<!doctype html><meta charset="utf-8"><title>The Secret Rhythm of the Ocean</title>
<style>
@font-face{{font-family:VT323;src:url(vt323.ttf)}}
@font-face{{font-family:Silk;src:url(silk.ttf)}}
@font-face{{font-family:Atk;src:url(atk.ttf)}}
@font-face{{font-family:Atk;src:url(atkb.ttf);font-weight:700}}
@font-face{{font-family:Atk;src:url(zero.ttf);unicode-range:U+30}}
@font-face{{font-family:Atk;src:url(zerob.ttf);font-weight:700;unicode-range:U+30}}
@page{{size:36in 24in;margin:0}}
*{{margin:0;padding:0;box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
html{{width:{W}px;height:{H}px;overflow:hidden}}
body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;font-family:Atk;color:#eaf6ff;background:#0a1a30 url(sky.png) no-repeat 0 0;image-rendering:pixelated}}
body>svg{{position:absolute;left:0;top:0}}
.box{{position:absolute;background:#0a1830;border:4px solid #4fe3ff;border-radius:28px;padding:16px 28px}}
.num{{position:absolute;left:24px;top:20px;width:76px;height:76px;border-radius:50%;background:#4fe3ff;color:#07101f;font:400 60px/72px VT323;text-align:center}}
.num.gold{{background:#ffd966}}
h2{{font:400 62px/.88 VT323;color:#7debff;height:76px;margin:0 0 12px 96px;display:flex;align-items:center;white-space:nowrap}}
.two h2{{height:100px;margin-bottom:8px}} .two .num{{top:28px}}
p{{font-size:34px;line-height:1.2}}
strong{{color:#7debff}} strong.y{{color:#ffd966}}
.cap{{font-size:28px;color:#c5dded;line-height:1.2}}
.q{{list-style:none;margin-top:6px}}
.q li{{display:flex;gap:20px;font-size:34px;line-height:1.2;font-weight:700;margin-top:22px}}
.q i{{font:400 62px/.7 VT323;color:#7debff}}
.map{{position:relative;width:250px;height:300px;flex:none}}
.map img{{width:100%;height:100%;object-fit:cover;border:4px solid #a9d4ee;display:block}}
.map figcaption{{position:absolute;left:4px;top:4px;background:#07101f;font:28px/1 Atk;padding:3px 8px}}
table{{flex:1;border-collapse:collapse;font-size:34px}}
th{{text-align:left;color:#7debff;white-space:nowrap}} td{{text-align:right;white-space:nowrap}}
th,td{{border-bottom:2px solid #1d3d5c;height:50px}}
tr.key td{{font:400 62px/.7 VT323;color:#7debff}}
.bar{{display:flex;align-items:center;height:48px}}
.bar label{{width:304px;flex:none;font:28px Atk;text-align:right;padding-right:14px;white-space:nowrap}}
.bar div{{display:flex;align-items:center;border-left:4px solid #7fa8c4;height:100%}}
.bar s{{display:block;height:34px}}
.bar em{{font:normal 28px Atk;margin-left:12px}}
.axis{{white-space:nowrap;font:28px Atk;color:#c5dded;text-align:center;margin-top:6px}}
.stat{{flex:1}}
.stat div{{font:400 104px/.78 VT323;text-align:center;color:#ff5c8a;margin:4px 0 8px}}
.stat p{{font-size:28px;text-align:center}}
.s7 .num{{z-index:2}}
.h7{{position:absolute;margin:0;height:90px;font-size:80px;color:#ffd966}}
.story{{position:absolute}}
.tone{{position:absolute;font:400 250px/.8 VT323;color:#ffd966;white-space:nowrap;text-shadow:12px 9px 0 #ff5c8a,-8px -6px 0 #2aa9c9,0 0 90px rgba(255,217,102,.85)}}
.sub{{position:absolute;font:400 62px/.9 VT323;white-space:nowrap}}
.sub span{{display:block;font:28px/1 Atk;color:#c5dded;margin-top:12px}}
.rare{{color:#ffd966;white-space:nowrap}}
.eth{{list-style:square;padding-left:28px}} .eth li{{font-size:28px;line-height:1.2;margin-bottom:14px}} .eth li::marker{{color:#7debff}}
.head{{position:absolute;left:520px;top:22px;white-space:nowrap}}
.eye{{font:400 62px/.88 VT323;color:#0f1d34}}
h1{{font:400 200px/.73 VT323;margin:16px 0 8px;color:#0f1d34;text-shadow:-7px -4px 0 #4fe3ff,9px 7px 0 #ff5c8a}}
.auth{{font:700 34px/1 Atk;color:#0b1626}}
.auth span{{margin:0 12px}} .auth i{{font-style:normal;margin-left:40px}}
.listen{{position:absolute;left:2486px;top:48px;width:890px;height:336px;background:#ff5c8a;color:#0b1626;border:4px solid #0b1626;border-radius:28px;padding:28px 36px}}
.lt{{font:82px/1.05 Silk;white-space:nowrap}}
.spk{{position:absolute;right:30px;top:188px}}
.listen p{{font-weight:700;font-size:44px;line-height:1.2;margin-top:14px}}
footer{{position:absolute;left:80px;top:2218px;width:3296px;height:70px;display:flex;align-items:center;gap:20px}}
footer img{{width:64px;height:64px}}
footer p{{font-size:26px;line-height:1.2;color:#d5e6f2}}
</style>
<svg width="{W}" height="{H}"><defs>
<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d5478"/><stop offset=".35" stop-color="#103253"/><stop offset="1" stop-color="#050d1e"/></linearGradient>
<radialGradient id="lure"><stop offset="0" stop-color="#ffd966" stop-opacity=".8"/><stop offset="1" stop-color="#ffd966" stop-opacity="0"/></radialGradient>
</defs>{''.join(bg)}{''.join(fg)}</svg>
<div class="head"><div class="eye">WHAT DOES A DAY IN THE ATLANTIC SOUND LIKE?</div>
<h1>The Secret Rhythm<br>of the Ocean</h1>
<div class="auth">Prachi Aswani<span>|</span>Jacob Erard<span>|</span>Parker Suzuki<i>University of Utah &bull; Data Mining</i></div></div>
{listen}{b1}{b2}{b3}{b4}{b5}{b6}{b7}{b8}{b9}
<footer><img src="../../assets/noaa_logo.png" alt="NOAA"><p><strong>ACKNOWLEDGMENTS &amp; SOURCES</strong> &nbsp; National Oceanic and Atmospheric Administration, U.S. Department of Commerce, and the U.S. Navy: SanctSound recordings and NOAA Stellwagen map. Raw audio: doi.org/10.25921/saca-sp25. Map: stellwagen.noaa.gov/pgallery/maps.html. NOAA data attribution does not imply endorsement. Pixel art from the game Krillion (krillion.io); it is illustrative, not an identification of the sound.</p></footer>
'''
assert '—' not in html and '&mdash;' not in html
Path(__file__).with_name('poster.html').write_text(html)
