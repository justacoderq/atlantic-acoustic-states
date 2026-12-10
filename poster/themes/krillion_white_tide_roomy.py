"""Krillion White Tide Roomy: Clear's look in three columns with a one-line title, so every figure is large.

Columns: 01 02 03 | 04 05 06 | 07 (open) 08 09. Also has the team's new words for 06 and 08.
"""
from themes.krillion_white_tide_clear import theme as clear

CSS = '''
/* one-line title, short header */
.head{left:380px;top:8px}
.eye{font-size:56px}
h1{font-size:170px;margin:8px 0 28px}
.listen{left:2682px;top:12px;width:730px;height:252px;padding:10px 24px}
.lt{font-size:54px}
.listen p{font-size:44px;line-height:1.12;margin-top:4px}
.spk{top:24px;right:20px;width:104px;height:80px}
h2{margin-bottom:6px}
/* slimmer footer, same type size */
footer{top:2222px;height:82px}
/* charts use almost the full box width */
#b3>img,#b6>img,#b8>img{margin-left:-8px!important}
#b3>img{margin:10px 0 0 -16px!important}
/* 01 */
.q{margin-top:0} .q li{margin-top:28px}
#b1>p{margin-top:6px}
/* 02: 5.5in map, note beside it */
.map{width:430px;height:530px} .map figcaption{display:none}  /* the note beside it already credits NOAA */
#b2 table{align-self:flex-start;height:354px;margin-top:2px}
th,td{height:58px}
#b2>p.cap{position:absolute;left:482px;right:26px;top:474px;margin:0!important}
/* 04 */
#b4>div svg{margin:2px auto!important}
/* 05: full-width bars, big number underneath */
#b5>div{display:block!important;height:auto!important;margin:4px 0 0!important}
#b5>div>div:first-child{width:100%!important}
#b5 .bar{height:98px} #b5 .bar s{height:74px}
#b5 .bar label{width:358px;font-size:34px}
#b5 .bar em{font-size:36px}
#b5 .axis{font-size:32px;margin-top:8px;padding-left:200px}
#b5 .stat{display:flex;align-items:center;gap:34px;margin:0 10px}
#b5>p:last-child{margin-top:4px}
#b5 .stat div{margin:0;font-size:124px}
#b5 .stat p{font-size:34px;text-align:left}
/* 08 */
#b8.two{background:linear-gradient(#def1fa 96px,#fff 0)}
#b8 h2{height:76px;margin-bottom:6px;translate:none} #b8 h2 br{display:none}
#b8 .num{top:16px;translate:none}
#b8>p+p{margin-top:8px}
#b8>p.cap{margin-top:4px}
/* 09: first point across, the other two side by side */
#b9 h2{margin-bottom:0}
.eth{display:grid;grid-template-columns:1fr 1fr;gap:6px 56px;margin-top:0}
.eth li{margin:0} .eth li:first-child{grid-column:1/-1}
/* 07 */
.story p{font-size:34px;line-height:1.16}
.story p+p{margin-top:10px!important}
.tone{font-size:200px}
'''

# three columns; the right one is wider so 07, 08 and 09 all fit in it
A, B, C, COL, RIGHT = 40, 1103, 2166, 1045, 1250

theme = dict(
    clear,
    sea=('#11678f', '#0a2b4a', '#040b1b'),
    text=dict(
        clear['text'],
        HEADLINE='The Secret Rhythm of the Ocean',
        H6='DAILY RHYTHM',
        VESSEL_NOTE='Detected vessel activity peaks at <strong>13:00 UTC on weekdays</strong> and '
                    '<strong>18:00 UTC on weekends</strong>.',
        H8='HOW RARE WAS OCTOBER 2?',
        RARE_TEXT='Its strongest hourly 400 Hz-band contrast ranked <strong class="rare">6th among 1,101 days</strong>.'
                  '</p>\n<p>The sustained tone may be associated with vessel machinery. '
                  'Two monitoring sites recorded similar tones during the same hour.',
        RARE_NOTE='Contrast compares the 400 Hz band with the neighboring 315 and 500 Hz bands.',
    ),
    sizes=dict(heat=(1013, 500), heat_aspect=1.6,  # panel shape of the team's first draft
               vessel=(1009, 492), rare=(1202, 298)),
    layout=dict(
        sky_h=296,
        sea_stops=('0', '.16', '1'),  # darkens sooner, because 07 starts near the top
        jump=(2560, 120, 230),
        bar_px=500,
        boxes={1: (A, 296, COL, 470), 2: (A, 784, COL, 654), 3: (A, 1456, COL, 750),
               4: (B, 296, COL, 485), 5: (B, 798, COL, 712), 6: (B, 1528, COL, 678),
               7: (C, 296, RIGHT, 970), 8: (C, 1272, RIGHT, 588), 9: (C, 1876, RIGHT, 330)},
        s7=dict(story=(C + 30, 390, 1215), tone=(C + 28, 606), sub=(C + 660, 624), shrimp=(C + 575, 692, 215),
                spec=(C + 70, 780), plot_h=330, note=(C + 2, 1198, 1248)),
        css=CSS,
    ),
)
