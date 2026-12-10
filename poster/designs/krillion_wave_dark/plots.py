"""Re-plot the poster figures in the dark wave pixel theme. Run with the repo's .venv python (repo is read only)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image

HERE = Path(__file__).resolve().parent
import os
REPO = Path(os.environ.get('REPO', '../../../atlantic-acoustic-states'))  # clone of the team repo
ASSETS = HERE.parent.parent / 'assets'
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows

PINK, CYAN, GOLD, INK, NAVY = '#ff5c8a', '#4fe3ff', '#ffd966', '#eaf6ff', '#ffffff'
fm.fontManager.addfont(str(HERE / 'atk.ttf'))
SANS = fm.FontProperties(fname=str(HERE / 'atk.ttf')).get_name()
plt.rcParams.update({'font.family': SANS, 'text.color': INK, 'axes.labelcolor': INK,
    'xtick.color': INK, 'ytick.color': INK, 'axes.edgecolor': '#7fa8c4', 'axes.linewidth': 2,
    'font.size': 18, 'axes.facecolor': 'none', 'figure.facecolor': 'none', 'xtick.major.width': 2, 'ytick.major.width': 2})

def fig(w, h):  # size in poster CSS px, so font pt = printed pt
    return plt.figure(figsize=(w / 96, h / 96), dpi=192, layout='constrained')

def save(f, name):
    f.savefig(HERE / name, transparent=True); plt.close(f)

data = load_acoustic_spectrum(REPO / 'Data Mining Project' / 'all.csv')
w = build_complete_daily_windows(data.observations, data.spectrum)
dates = w.metadata.date.dt.strftime('%Y-%m-%d').to_numpy()
freqs = list(data.frequencies)
assert len(dates) == 1101

# 03 heatmaps
f = fig(1356, 262)
axes = f.subplots(1, 2, sharey=True)
for ax, day, title, mean in zip(axes, ['2019-05-11', '2021-10-30'], ['May 11, 2019', 'October 30, 2021'], ['83.2', '83.4']):
    m = w.raw_matrices[np.where(dates == day)[0][0]]
    assert f'{m.mean():.1f}' == mean, (day, m.mean())
    im = ax.imshow(m.T, origin='lower', aspect='auto', cmap='magma', vmin=65, vmax=105, interpolation='nearest')
    ax.set_title(f'{title}\nmean band level: {mean} dB', color=INK, linespacing=1)
    ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xlabel('Hour (UTC)', labelpad=0)
ticks = [freqs.index(v) for v in (13, 80, 500, 3150, 20000)]
axes[0].set_yticks(ticks, ['13', '80', '500', '3150', '20000'])
axes[0].set_ylabel('Frequency (Hz)')
cb = f.colorbar(im, ax=axes, pad=.015, aspect=14); cb.set_label('Band level\n(dB re 1 µPa)')
save(f, 'heatmaps.png')

# 06 vessel clock
s = pd.read_csv(REPO / 'Data Mining Project' / 'ships_hourly.csv', parse_dates=['hour_utc'])
g = s.groupby([s.hour_utc.dt.day_of_week >= 5, s.hour_utc.dt.hour]).ship_minutes.mean()
wd, we = g[False], g[True]
assert wd.idxmax() == 13 and we.idxmax() == 18
f = fig(1356, 392); ax = f.subplots()
ax.plot(wd.index, wd.values, color=PINK, lw=4, marker='s', ms=7, label='Weekdays')
ax.plot(we.index, we.values, color=CYAN, lw=4, ls='--', marker='o', ms=8, label='Weekends')
for x, series, c, text, xy in [(13, wd, PINK, 'weekday peak 13:00', (15.2, 24.1)), (18, we, CYAN, 'weekend peak 18:00', (18, 37.2))]:
    ax.annotate(text, (x, series[x]), xytext=xy, ha='center', va='center', color=c,
                arrowprops=dict(arrowstyle='-', color=c, lw=2.5, shrinkB=7))
ax.set_ylim(22.5, 39); ax.set_xlim(-.4, 23.4); ax.set_xticks([0, 4, 8, 12, 16, 20, 23])
ax.set_xlabel('Hour of day (UTC)', labelpad=2); ax.set_ylabel('Mean detected\nvessel min / hour', linespacing=.9)
ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.15)
ax.legend(loc='upper left', frameon=False, borderaxespad=0, handlelength=3)
save(f, 'vessel.png')

# 08 rarity
c400 = data.spectrum['sound_400Hz'] - (data.spectrum['sound_315Hz'] + data.spectrum['sound_500Hz']) / 2
idx = pd.DatetimeIndex(data.observations.time)
daily = c400.groupby(idx.floor('D')).max()
daily.index = daily.index.strftime('%Y-%m-%d')
daily = daily.loc[dates].sort_values(ascending=False)
rank = list(daily.index).index('2020-10-02') + 1
assert rank == 6, rank
f = fig(638, 196); ax = f.subplots()
x = np.arange(1, len(daily) + 1)
ax.fill_between(x, 0, daily.values, color=CYAN, alpha=.18); ax.plot(x, daily.values, color=CYAN, lw=4)
ax.set_xscale('log'); ax.set_xticks([1, 10, 100, 1000], ['1', '10', '100', '1,000']); ax.minorticks_off()
ax.plot(6, daily.iloc[5], 's', color=GOLD, ms=15, mec=NAVY, mew=2)
ax.annotate('OCT 2 · #6 of 1,101', (6, daily.iloc[5]), xytext=(11, 14.5), color=GOLD,
            arrowprops=dict(arrowstyle='-', color=GOLD, lw=2.5, shrinkB=10))
ax.set_yticks([0, 5, 10, 15]); ax.set_xlabel('Daily rank (1 = strongest)', labelpad=0); ax.set_ylabel('400 Hz\ncontrast (dB)', fontsize=15, linespacing=.9)
ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.15)
save(f, 'rarity.png')

# 07 spectrum: raw audio is not in the repo, so recolor the curves of the original figure
# (pixel-exact data) and draw larger axis labels in the HTML.
a = np.array(Image.open(ASSETS / 'spectrum_402hz_two_sites.png').convert('RGB'), float)[10:834, 178:2412]
bg = np.array([243, 249, 247.])
src = np.array([[29, 79, 102], [230, 118, 88], [8, 127, 130]], float)
dst = np.array([[79, 227, 255], [255, 92, 138], [255, 217, 102]], float)
d = a - bg
alpha = np.stack([np.clip((d @ (t - bg)) / ((t - bg) @ (t - bg)), 0, 1) for t in src])
resid = np.stack([np.linalg.norm(d - al[..., None] * (t - bg), axis=-1) for al, t in zip(alpha, src)])
k = resid.argmin(0)
al = np.take_along_axis(alpha, k[None], 0)[0]
al = np.where((al < .12) | (resid.min(0) > 45), 0, np.clip(al * 1.15, 0, 1))
out = np.dstack([dst[k], al * 255]).astype(np.uint8)
out[715:800, 15:700] = 0  # old legend (redrawn larger)
# old small '402 Hz' label (redrawn larger in the HTML)

out[70:155, 1240:1530] = 0  # label box in source px, clear of both curves
Image.fromarray(out, 'RGBA').save(HERE / 'spectrum.png')

print('ok')
