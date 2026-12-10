"""Krillion Deep Tide: day sky, navy boxes, a fade into deep water, and section 07 open on it."""
theme = dict(
    layout='wave',  # box arrangement: 'wave', 'wave_dive' or 'dive' (see LAYOUTS in build.py)
    sky='day',      # header art: 'day' or 'harbor' (see sky.py)

    # first sea stop matches the front wave drawn by sky.py, so there is no seam
    page='#040b1b', sea=('#11678f', '#0e3a5f', '#040b1b'),
    paper='#0a1830', box_edge='#2a7fa6', tag='#07101f', map_edge='#a9d4ee', rule='#1d3d5c',
    # text
    ink='#eaf6ff', muted='#c5dded', label='#7debff', hot='#ff5c8a', tone_drop='#000814',
    strong='#7debff', strong_p='#ff7ba1', strong_v='#c3a8ff',
    # method diagram (input/output, level, shape, daily timing) and the three result bars
    flow_fill=('#142c4c', '#0d4560', '#581c3a', '#36275e'),
    flow_line=('#8fd8ee', '#4fe3ff', '#ff5c8a', '#b796ff'),
    bars=('#ff5c8a', '#4fe3ff', '#b796ff'),
    # charts (changing these, or ink, redraws them: needs matplotlib)
    sb01='#4fe3ff', sb02='#ff5c8a', gold='#ffd966', axis='#7fa8c4', marker='#ffffff',

    # the 1932px wide box is section 07
    css='.box[style*="width:1932px"]{background:none;border:0;box-shadow:none}',
)
