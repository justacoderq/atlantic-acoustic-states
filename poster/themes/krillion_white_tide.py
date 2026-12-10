"""Krillion White Tide: Deep Tide's water with white boxes and colored headers. Section 07 stays light on dark."""
from themes.krillion_deep_tide import theme as deep

# section 07 sits on the dark water, so it keeps Deep Tide's text colors
s07 = '.box[style*="width:1932px"],.story,.sub,.sub~div,.sub~.cap'
colors = ';'.join(f'--{k}:{deep[k]}' for k in ('ink', 'muted', 'strong', 'strong_p', 'strong_v', 'tone_drop'))

theme = {**deep,
    'paper': '#fff', 'box_edge': '#0d2c4c', 'tag': '#fff', 'map_edge': '#0f1d34', 'rule': '#d3dee8',
    'ink': '#0f1d34', 'muted': '#3d5068', 'label': '#2b6a94', 'hot': '#e8346f', 'tone_drop': '#0f1d34',
    'strong': '#0a6f99', 'strong_p': '#c81e5a', 'strong_v': '#6c3fc0',
    'flow_fill': ('#e8f3fa', '#c4eefa', '#ffd3e1', '#e5d8fa'),
    'flow_line': ('#2b6a94', '#0b93c4', '#e8346f', '#7b4fc9'),
    'bars': ('#e8346f', '#19aeda', '#8a5fd6'),
    'sb01': '#0b93c4', 'sb02': '#e8346f', 'gold': '#a86c00', 'axis': '#5d7288', 'marker': '#0f1d34',
    's7': deep,
    # section titles match their number circle, a shade darker for print
    'css': 'h2{--h:#0980ab} .num.pink+h2{--h:#d42863} .num+h2{color:var(--h);-webkit-text-stroke-color:var(--h)}'
           + deep['css'] + f'{s07},.tone{{{colors}}}{s07}{{color:var(--ink)}}'
           # light blue band behind each section title; the box's rounded corners clip it
           '.box{background:linear-gradient(#def1fa 96px,#fff 0)}.box.two{background:linear-gradient(#def1fa 109px,#fff 0)}.two h2,.two .num{translate:0 -4px}'
           # gold marks the outlier: bright yellow on the dark water
           '.box[style*="width:1932px"] .num{background:#ffd23f;color:#0f1d34}'
           '.box[style*="width:1932px"] .num+h2{--h:#ffd23f}'
           '.story strong.lead{color:#ffd23f}.tone{text-shadow:10px 10px 0 var(--tone_drop)}',
}
