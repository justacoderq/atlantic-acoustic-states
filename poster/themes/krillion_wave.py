"""Krillion Wave: day sky, white boxes."""
theme = dict(
    layout='wave',  # box arrangement: 'wave' or 'dive' (see layouts/)
    sky='day',      # header art: 'day', 'night' or 'harbor' (see sky.py)

    # page
    page='#040b1b', sea=('#11678f', '#0e3a5f', '#040b1b'),
    paper='#fff', box_edge='#0d2c4c', tag='#fff', map_edge='#0f1d34', rule='#d3dee8',
    # text
    ink='#0f1d34', muted='#3d5068', label='#2b6a94', hot='#e8346f', tone_drop='#0f1d34',
    strong='#0a6f99', strong_p='#c81e5a', strong_v='#6c3fc0',
    # method diagram (input/output, level, shape, daily timing) and the three result bars
    flow_fill=('#e8f3fa', '#c4eefa', '#ffd3e1', '#e5d8fa'),
    flow_line=('#2b6a94', '#0b93c4', '#e8346f', '#7b4fc9'),
    bars=('#e8346f', '#19aeda', '#8a5fd6'),
    # charts (changing these, or ink, redraws them: needs matplotlib)
    sb01='#0b93c4', sb02='#e8346f', gold='#a86c00', axis='#5d7288', marker='#0f1d34',
    # section titles match their number circle, a shade darker for print
    css='h2{--h:#0980ab} .num.pink+h2{--h:#d42863} .num+h2{color:var(--h);-webkit-text-stroke-color:var(--h)}',
)
