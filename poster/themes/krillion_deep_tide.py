"""Krillion Deep Tide: Deep Wave with the dive's fade into deep water, and section 07 open on it."""
from themes.krillion_wave_dark import theme as deep

theme = {**deep,
    # first stop matches the front wave drawn by sky.py, so there is no seam
    'page': '#040b1b', 'sea': ('#11678f', '#0e3a5f', '#040b1b'),
    # the 1932px wide box is section 07
    'css': '.box[style*="width:1932px"]{background:none;border:0;box-shadow:none}',
}
