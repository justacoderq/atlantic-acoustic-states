"""Regenerate selected report figures with descriptive, noncausal labels."""
from pathlib import Path
import pandas as pd

src = Path('scripts/run_wow_discoveries.py').read_text(encoding='utf-8')
changes = {
    'A. Wind has no 24h clock;\\nsummer 200 Hz swings {swing:.1f} dB!': 'A. Summer hourly averages:\\n200 Hz varies {swing:.1f} dB',
    'B. Weekend shipping shifts 5h later;\\ndolphins take the night shift (04 UTC)': 'B. Vessel and dolphin detections\\nvary by time of day',
    'C. True nocturnal biology + masking:\\nholding noise fixed, night beats day': 'C. Dolphin detection rates by time\\nand 4 kHz sound level',
    "The Ocean's Shift Change: Human Day Traffic vs. Nocturnal Marine Life": 'Daily patterns in sound, wind, and detections',
    'A. Weekend vessel activity plunged\\n-27% vs. 2019 (-40% vs. 2021)': 'A. Vessel detection duration\\nby year and day type',
    'B. Windier Spring 2020 masked total dB,\\nwhile 63 Hz dropped -1.9 dB': 'B. Sound levels and wind speed\\nby year',
    'The Pandemic Quiet-Ocean Paradox (Stellwagen Bank, March–May)': 'Spring sound and vessel detections at Stellwagen Bank',
    'Spring 2019\\n(Pre-COVID)': 'Spring 2019',
    'Spring 2020\\n(Lockdown)': 'Spring 2020',
    'Spring 2021\\n(Rebound)': 'Spring 2021',
    '63 Hz shipping band (dB)': '63 Hz band (dB)',
    '4,000 Hz wind-sensitive band (dB)': '4,000 Hz band (dB)',
    'Weekday ships (pk 13 UTC)': 'Weekday vessel detections',
    'Weekend ships (pk 18 UTC)': 'Weekend vessel detections',
    'Dolphins (pk 04 UTC)': 'Dolphin detections',
}
for old, new in changes.items():
    if old not in src:
        raise ValueError(f'Could not find figure label: {old}')
    src = src.replace(old, new)
namespace = {'__name__': 'clear_report_plots', '__file__': str(Path('scripts/run_wow_discoveries.py').resolve())}
exec(compile(src, namespace['__file__'], 'exec'), namespace)
out = Path('reports/final_figures')
tables = Path('results/wow_discoveries/tables')
dataset = namespace['load_acoustic_spectrum'](Path('Data Mining Project/all.csv'))
hdf = namespace['build_hourly_merged_frame'](dataset)
ns = namespace
ns['plot_ocean_shift_change'](hdf, pd.read_csv(tables/'diurnal_weekday_weekend.csv'), pd.read_csv(tables/'diurnal_clock_hourly.csv'), pd.read_csv(tables/'dolphin_cod_masking.csv'), out/'clear_daily_patterns.png')
ns['plot_covid_paradox'](pd.read_csv(tables/'covid_spring_paradox.csv'), out/'clear_spring_comparison.png')
print('Created revised daily and spring figures')
