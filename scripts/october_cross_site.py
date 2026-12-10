"""Exploratory 400-Hz band comparison at two independent locations."""
from pathlib import Path
import pandas as pd
import numpy as np
import xarray as xr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/october_investigation'
ds = xr.open_dataset(OUT / 'SB02_12_TOL_1h.nc')
arr = ds.sound_pressure_levels
other = pd.DataFrame({'time': pd.to_datetime(ds.time.values, utc=True)})
for f in (315, 400, 500):
    other[str(f)] = arr.sel(frequency=f).values
other['SB02_contrast'] = other['400'] - (other['315'] + other['500']) / 2
other['date'] = other.time.dt.floor('D')
other.to_csv(OUT / 'SB02_hourly_contrast.csv', index=False)
daily = pd.read_csv(OUT / 'all_complete_day_contrasts.csv', parse_dates=['date'])
quality = pd.read_csv(OUT / 'source/data/audio_samples/deployment_quality.csv')
daily = daily.merge(quality[['deployment', 'recorder_serial', 'quality_flag']], on='deployment', how='left')
context = pd.read_csv(ROOT / 'results/extended_study/daily_context.csv', parse_dates=['date'])
daily = daily.merge(context[['date', 'WSPD']], on='date', how='left')
target = daily[daily.date.eq(pd.Timestamp('2020-10-02', tz='UTC'))].iloc[0]
target_time = pd.read_csv(OUT / 'october2_hourly_context.csv', parse_dates=['time'])
joined = target_time.merge(other[['time', 'SB02_contrast']], on='time', how='left')
joined.to_csv(OUT / 'october2_cross_site_hourly.csv', index=False)
sb02days = other.groupby('date').agg(n=('SB02_contrast','count'), max=('SB02_contrast','max'))
sb02days = sb02days[sb02days.n.eq(24)]
print('SB02 quality comment:', ds.attrs.get('comment'))
print('target site SB01 maximum hour and SB02:', joined.loc[joined['400_contrast_db'].idxmax(), ['time','400_contrast_db','SB02_contrast']].to_dict())
print('SB02 target day max and percentile:', sb02days.loc[pd.Timestamp('2020-10-02', tz='UTC'), 'max'], sb02days['max'].rank(pct=True).loc[pd.Timestamp('2020-10-02', tz='UTC')]*100, 'of', len(sb02days), 'complete days')
print('SB02 Oct 2 peak hour:', other[other.date.eq(target.date)].loc[lambda x: x.SB02_contrast.idxmax(), ['time','SB02_contrast']].to_dict())
for name, group in [('good quality',daily[daily.quality_flag.eq('Good')]), ('same recorder',daily[daily.recorder_serial.astype(str).eq(str(target.recorder_serial))]), ('other recorder',daily[daily.recorder_serial.astype(str).ne(str(target.recorder_serial))]), ('wind within 1 m/s and season within 30 days',daily[(daily.WSPD-target.WSPD).abs().le(1)&(((daily.date.dt.dayofyear-target.date.dayofyear+183)%366)-183).abs().le(30)])]:
    print(name, 'n',len(group),'number exceeding target',int((group.contrast_max > target.contrast_max).sum()),'max',group.contrast_max.max())
print('Target WSPD',target.WSPD)
print('Top 10 metadata:'); print(daily.nlargest(10,'contrast_max')[['date','deployment','contrast_max','recorder_serial','quality_flag']].to_string(index=False))
fig, ax = plt.subplots(figsize=(10,4), constrained_layout=True)
ax.plot(joined.time,joined['400_contrast_db'],label='SB01: original site',marker='o')
ax.plot(joined.time,joined['SB02_contrast'],label='SB02: second site',marker='o')
ax.set(title='October 2, 2020: local 400 Hz-band contrast',xlabel='Time (UTC)',ylabel='400 Hz band minus adjacent bands (dB)')
ax.axhline(0,color='grey',lw=.7); ax.legend(); fig.savefig(OUT/'cross_site_october2.png',dpi=180)
