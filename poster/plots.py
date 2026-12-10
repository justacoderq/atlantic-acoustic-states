"""Chart images, colored by the theme and cached in charts/<key>/ (committed).

ensure(theme) returns the folder, drawing it only if these colors, sizes or labels are new.
Drawing needs matplotlib only; the plotted numbers are in assets/chart_data.npz.
To re-extract those numbers from the analysis repo (needs pandas):  REPO=path/to/repo python3 plots.py data
"""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import content

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'assets/chart_data.npz'
SIZES = dict(heat=(1356, 262), vessel=(1356, 392), rare=(638, 196))  # poster CSS px
# colors of the curves in assets/spectrum_curves.png: SB01, SB02, tone marker
CURVES = ('#4fe3ff', '#ff5c8a', '#ffd966')


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def ensure(t, sizes=SIZES):
    c = {k: t[k] for k in ('ink', 'axis', 'gold', 'marker', 'sb01', 'sb02')}
    c['spectrum'] = tuple(t['s7'][k] for k in ('sb01', 'sb02', 'gold'))  # section 07 is on a dark background
    key = hashlib.sha1(repr((sorted(c.items()), sorted(sizes.items()), sorted(content.CHART.items()))).encode()).hexdigest()[:8]
    out = ROOT / 'charts' / key
    if not all((out / f'{n}.png').exists() for n in ('heatmaps', 'vessel', 'rarity', 'spectrum')):
        draw(c, sizes, out)
    return out


def draw(c, sizes, out):
    try:
        import matplotlib
    except ImportError:
        sys.exit('These chart colors or labels are new, so the charts must be drawn: pip install matplotlib\n'
                 '(or undo the color or label change).')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm

    L = content.CHART
    d = np.load(DATA)
    out.mkdir(parents=True, exist_ok=True)
    ink, gold, rare = c['ink'], c['gold'], c['sb01']
    font = str(ROOT / 'fonts/atk.ttf')
    fm.fontManager.addfont(font)
    plt.rcParams.update({'font.family': fm.FontProperties(fname=font).get_name(), 'text.color': ink, 'axes.labelcolor': ink,
        'xtick.color': ink, 'ytick.color': ink, 'axes.edgecolor': c['axis'], 'axes.linewidth': 2,
        'font.size': 18, 'axes.facecolor': 'none', 'figure.facecolor': 'none', 'xtick.major.width': 2, 'ytick.major.width': 2})

    def fig(size):  # size in poster CSS px, so font pt = printed pt
        return plt.figure(figsize=(size[0] / 96, size[1] / 96), dpi=192, layout='constrained')

    def save(f, name):
        f.savefig(out / name, transparent=True)
        plt.close(f)

    # 03 heatmaps
    f = fig(sizes['heat'])
    axes = f.subplots(1, 2, sharey=True)
    for ax, m, title, mean in zip(axes, d['matrices'], L['heat_titles'], L['heat_means']):
        assert f'{m.mean():.1f}' == mean, (title, m.mean())
        im = ax.imshow(m.T, origin='lower', aspect='auto', cmap='magma', vmin=65, vmax=105, interpolation='nearest')
        ax.set_title(f'{title}\n{L["heat_mean_label"].format(mean)}', color=ink, linespacing=1)
        ax.set_xticks([0, 6, 12, 18, 23]); ax.set_xlabel(L['heat_x'], labelpad=0)
    freqs = list(d['freqs'])
    axes[0].set_yticks([freqs.index(v) for v in (13, 80, 500, 3150, 20000)], ['13', '80', '500', '3150', '20000'])
    axes[0].set_ylabel(L['heat_y'])
    if 'heat_aspect' in sizes:  # fixed panel shape (width / height)
        f.set_layout_engine('compressed')
        for ax in axes:
            ax.set_box_aspect(1 / sizes['heat_aspect'])
    if 'heat_aspect' in sizes:  # color bar underneath, so the two panels get the full width
        cb = f.colorbar(im, ax=axes, location='bottom', shrink=.65, aspect=28, pad=.04)
        cb.set_label(L['heat_bar'].replace(chr(10), ' '), labelpad=2)
    else:
        cb = f.colorbar(im, ax=axes, pad=.015, aspect=14); cb.set_label(L['heat_bar'])
    if sizes['heat'][1] > SIZES['heat'][1]:  # a taller chart has room for more ticks
        cb.set_ticks(range(65, 106, 10))
    save(f, 'heatmaps.png')

    # 06 vessel clock
    wd, we = d['weekday'], d['weekend']
    assert wd.argmax() == 13 and we.argmax() == 18
    hours = np.arange(24)
    f = fig(sizes['vessel']); ax = f.subplots()
    ax.plot(hours, wd, color=c['sb02'], lw=4, marker='s', ms=7, label=L['weekdays'])
    ax.plot(hours, we, color=c['sb01'], lw=4, ls='--', marker='o', ms=8, label=L['weekends'])
    for x, series, col, text, xy in [(13, wd, c['sb02'], L['weekday_peak'], (15.2, 24.1)),
                                     (18, we, c['sb01'], L['weekend_peak'], (18, 37.2))]:
        ax.annotate(text, (x, series[x]), xytext=xy, ha='center', va='center', color=col,
                    arrowprops=dict(arrowstyle='-', color=col, lw=2.5, shrinkB=7))
    ax.set_ylim(22.5, 39); ax.set_xlim(-.4, 23.4); ax.set_xticks([0, 4, 8, 12, 16, 20, 23])
    if sizes['vessel'][1] > SIZES['vessel'][1]:  # keep whole-number ticks when taller
        ax.set_yticks([25, 30, 35])
    ax.set_xlabel(L['vessel_x'], labelpad=2); ax.set_ylabel(L['vessel_y'], linespacing=.9)
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.15)
    ax.legend(loc='upper left', frameon=False, borderaxespad=0, handlelength=3)
    save(f, 'vessel.png')

    # 08 rarity
    daily = d['daily_ranked']
    f = fig(sizes['rare']); ax = f.subplots()
    x = np.arange(1, len(daily) + 1)
    ax.fill_between(x, 0, daily, color=rare, alpha=.18); ax.plot(x, daily, color=rare, lw=4)
    ax.set_xscale('log'); ax.set_xticks([1, 10, 100, 1000], ['1', '10', '100', '1,000']); ax.minorticks_off()
    ax.plot(6, daily[5], 's', color=gold, ms=15, mec=c['marker'], mew=2)
    ax.annotate(L['rare_mark'], (6, daily[5]), xytext=(11, 14.5), color=gold,
                arrowprops=dict(arrowstyle='-', color=gold, lw=2.5, shrinkB=10))
    ax.set_yticks([0, 5, 10, 15]); ax.set_xlabel(L['rare_x'], labelpad=0); ax.set_ylabel(L['rare_y'], fontsize=15, linespacing=.9)
    ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', alpha=.15)
    save(f, 'rarity.png')

    # 07 spectrum: the raw audio is not in the repo, so recolor the curves of an existing image
    a = np.array(Image.open(ROOT / 'assets/spectrum_curves.png').convert('RGBA'))
    new = a.copy()
    for old, col in zip(CURVES, c['spectrum']):
        new[..., :3][(a[..., :3] == rgb(old)).all(-1)] = rgb(col)
    Image.fromarray(new, 'RGBA').save(out / 'spectrum.png')
    print('drew', out.relative_to(ROOT))


def extract():
    """Pull the plotted numbers out of the analysis repo (read only)."""
    import pandas as pd
    repo = Path(os.environ.get('REPO', ROOT.parent.parent / 'atlantic-acoustic-states'))
    sys.path.insert(0, str(repo))
    sys.dont_write_bytecode = True
    from src.data_loading import load_acoustic_spectrum
    from src.daily_similarity import build_complete_daily_windows

    data = load_acoustic_spectrum(repo / 'Data Mining Project' / 'all.csv')
    w = build_complete_daily_windows(data.observations, data.spectrum)
    dates = w.metadata.date.dt.strftime('%Y-%m-%d').to_numpy()
    assert len(dates) == 1101
    matrices = np.stack([w.raw_matrices[np.where(dates == day)[0][0]] for day in ('2019-05-11', '2021-10-30')])

    s = pd.read_csv(repo / 'Data Mining Project' / 'ships_hourly.csv', parse_dates=['hour_utc'])
    g = s.groupby([s.hour_utc.dt.day_of_week >= 5, s.hour_utc.dt.hour]).ship_minutes.mean()

    c400 = data.spectrum['sound_400Hz'] - (data.spectrum['sound_315Hz'] + data.spectrum['sound_500Hz']) / 2
    daily = c400.groupby(pd.DatetimeIndex(data.observations.time).floor('D')).max()
    daily.index = daily.index.strftime('%Y-%m-%d')
    daily = daily.loc[dates].sort_values(ascending=False)
    rank = list(daily.index).index('2020-10-02') + 1
    assert rank == 6, rank

    np.savez_compressed(DATA, matrices=matrices, freqs=np.array(data.frequencies),
                        weekday=g[False].to_numpy(), weekend=g[True].to_numpy(), daily_ranked=daily.to_numpy())
    print('wrote', DATA.relative_to(ROOT), '(delete charts/ to redraw from it)')


if __name__ == '__main__':
    assert sys.argv[1:] == ['data'], __doc__
    extract()
