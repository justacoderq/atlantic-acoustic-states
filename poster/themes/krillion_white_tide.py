"""Krillion White Tide: Deep Tide's water, with Krillion Wave's white boxes. Section 07 stays light on dark."""
from themes.krillion_deep_tide import theme as tide
from themes.krillion_wave import theme as white
from themes.krillion_wave_dark import theme as deep

s07 = '.box[style*="width:1932px"],.story,.sub,.sub~div,.sub~.cap'
colors = ';'.join(f'--{k}:{deep[k]}' for k in ('ink', 'muted', 'strong', 'strong_p', 'strong_v', 'tone_drop'))

theme = {**white,
    'page': tide['page'], 'sea': tide['sea'],
    's7': deep,
    'css': white['css'] + tide['css'] + f'{s07},.tone{{{colors}}}{s07}{{color:var(--ink)}}'
           '.box[style*="width:1932px"] .num+h2{--h:var(--strong_p)}',
}
