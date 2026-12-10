"""Poster-size evidence figures from the saved project observations."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows
out=Path(__file__).parent

ds=load_acoustic_spectrum(root/'Data Mining Project/all.csv')
windows=build_complete_daily_windows(ds.observations,ds.spectrum)
dates=pd.to_datetime(windows.metadata.date,utc=True)
fig,axes=plt.subplots(1,2,figsize=(10.6,3.7),sharey=True,constrained_layout=True)
for ax,date,title in zip(axes,['2019-05-11','2021-10-30'],['May 11, 2019','October 30, 2021']):
 i=np.flatnonzero(dates.eq(pd.Timestamp(date,tz='UTC')))[0]
 matrix=windows.raw_matrices[i]
 im=ax.imshow(matrix.T,origin='lower',aspect='auto',cmap='magma',vmin=65,vmax=105)
 ax.set_title(f'{title}\nmean band level: {matrix.mean():.1f} dB',fontsize=13,fontweight='bold',color='#103c50')
 ax.set_xlabel('Hour (UTC)',fontsize=12);ax.set_xticks([0,6,12,18,23]);ax.tick_params(labelsize=10)
 ax.set_yticks([0,8,16,24,32],[f'{ds.frequencies[k]:g}' for k in [0,8,16,24,32]])
axes[0].set_ylabel('Frequency band (Hz)',fontsize=12)
fig.colorbar(im,ax=axes,label='Band level (dB re 1 µPa)',pad=.02)
fig.savefig(out/'two_days_heatmaps.png',dpi=220,facecolor='white')

df=pd.read_csv(root/'results/wow_discoveries/tables/diurnal_weekday_weekend.csv')
fig,ax=plt.subplots(figsize=(10,2.1),constrained_layout=True)
for weekend,color,label in [(False,'#0d526f','Weekdays'),(True,'#e66e4e','Weekends')]:
 d=df[df.is_weekend.eq(weekend)].sort_values('hour')
 ax.plot(d.hour,d.ship_mean,color=color,lw=3,marker='o',markersize=3,label=label)
 peak=d.loc[d.ship_mean.idxmax()];ax.annotate(f"peak {int(peak.hour):02d}:00",(peak.hour,peak.ship_mean),xytext=(0,12),textcoords='offset points',ha='center',fontsize=11,fontweight='bold',color=color)
ax.set(xlim=(0,23),xlabel='Hour of day (UTC)',ylabel='Mean detected\nvessel min / hour')
ax.set_xticks([0,4,8,12,16,20,23]);ax.tick_params(labelsize=11);ax.legend(loc='lower right',frameon=False,fontsize=11)
ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False)
fig.savefig(out/'vessel_daily_clock.png',dpi=220,facecolor='white')

df=pd.read_csv(root/'results/october_investigation/all_complete_day_contrasts.csv')
df=df.sort_values('contrast_max',ascending=False).reset_index(drop=True)
df['rank']=np.arange(1,len(df)+1)
row=df[df.date.str.startswith('2020-10-02')].iloc[0]
assert int(row['rank'])==6 and len(df)==1101
fig,ax=plt.subplots(figsize=(10,3.0),constrained_layout=True)
ax.fill_between(df['rank'].to_numpy(),0,df['contrast_max'].to_numpy(),color='#dcefeb',alpha=.9)
ax.plot(df['rank'],df['contrast_max'],color='#087f82',lw=2.5)
ax.scatter([row['rank']],[row['contrast_max']],s=95,color='#e66e4e',edgecolor='white',linewidth=1.5,zorder=3)
ax.annotate('OCT 2  ·  #6 of 1,101',(row['rank'],row['contrast_max']),xytext=(24,15),textcoords='offset points',fontsize=12,fontweight='bold',color='#b34831',arrowprops=dict(arrowstyle='-',color='#e66e4e'))
ax.set_xscale('log');ax.set_xticks([1,10,100,1000],['1','10','100','1,000'])
ax.set_xlabel('Daily rank (1 = strongest)',fontsize=12);ax.set_ylabel('400 Hz contrast (dB)',fontsize=12)
ax.tick_params(labelsize=10);ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.15)
fig.savefig(out/'event_rarity.png',dpi=220,facecolor='white')
