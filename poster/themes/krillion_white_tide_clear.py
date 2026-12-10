"""Krillion White Tide Clear: Blue with a plainer section 03 and taller heatmaps."""
from themes.krillion_white_tide_blue import theme as blue

theme = dict(
    blue,
    text=dict(  # replaces strings in content.py
        H3='SAME LOUDNESS, DIFFERENT SOUND',
        HEAT_TEXT='These two days were about equally loud on average, but they sounded different. '
                  'Each day is a <strong>24 &times; 33 grid</strong> of hours and pitch ranges. Brighter means louder.',
        HEAT_NOTE='',
    ),
    sizes=dict(heat=(1356, 336)),
)
