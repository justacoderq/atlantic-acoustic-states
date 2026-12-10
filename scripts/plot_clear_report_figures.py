"""Create clearly labeled report figures from checked-in and reviewed PR data."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports'/'final_figures'
plt.rcParams.update({'font.size':11,'axes.titlesize':13,'figure.dpi':120})

def agreement():
    d=pd.read_csv(ROOT/'results'/'extended_study'/'neighbor_agreement.csv',index_col=0)
    labels=['Level + Euclidean','Shape + Euclidean','Shape + cosine','Shape + PCA + Euclidean']
    fig,ax=plt.subplots(figsize=(8.5,6)); image=ax.imshow(d.to_numpy()*100,cmap='YlGnBu',vmin=0,vmax=100)
    ax.set_xticks(range(4),labels,rotation=25,ha='right'); ax.set_yticks(range(4),labels)
    for i in range(4):
        for j in range(4): ax.text(j,i,f'{d.iloc[i,j]*100:.0f}%',ha='center',va='center',color='white' if d.iloc[i,j]>.5 else 'black')
    ax.set_title('How often do two methods choose the same nearest day?'); fig.colorbar(image,ax=ax,label='Days with the same nearest neighbor (%)'); fig.tight_layout(); fig.savefig(OUT/'clear_figure_1_neighbor_agreement.png',dpi=200); plt.close(fig)

def motif():
    data=load_acoustic_spectrum(ROOT/'Data Mining Project'/'all.csv'); w=build_complete_daily_windows(data.observations,data.spectrum)
    dates=pd.to_datetime(w.metadata.date,utc=True); freq=np.asarray(data.frequencies)
    fig,axes=plt.subplots(1,2,figsize=(11,4.8),sharey=True,constrained_layout=True)
    for ax,date,deploy in zip(axes,['2021-11-27','2019-11-29'],['SB01_18','SB01_06']):
        idx=np.flatnonzero(dates.eq(pd.Timestamp(date,tz='UTC')))[0]; values=w.shape_vectors[idx].reshape(24,len(freq))
        image=ax.imshow(values.T,origin='lower',aspect='auto',cmap='RdBu_r',vmin=-3,vmax=3,extent=(-.5,23.5,-.5,len(freq)-.5))
        ids=np.array([0,6,12,18,24,30,32]); ax.set_yticks(ids,[f'{freq[i]:g}' for i in ids]); ax.set_xticks([0,6,12,18,23]); ax.set_xlabel('Hour of day (UTC)'); ax.set_title(f'{date}  |  {deploy}')
    axes[0].set_ylabel('Frequency band center (Hz)')
    fig.colorbar(image,ax=axes,label='Standardized shape value (standard deviations)',extend='both',shrink=.9)
    fig.suptitle('Closest match using the shape-only distance',fontsize=14)
    fig.savefig(OUT/'clear_figure_2_motif.png',dpi=200); plt.close(fig)

def context():
    d=pd.read_csv(ROOT/'results'/'extended_study'/'adjusted_context.csv'); d=d[d.coverage_hours.eq(20)].copy()
    names={'WSPD':'Wind speed','WVHT_44098':'Wave height','ship_minutes_mean':'Vessel-detection minutes'}
    fig,ax=plt.subplots(figsize=(8,4.4)); y=np.arange(len(d)); coeff=d.standardized_coefficient.to_numpy()
    ax.errorbar(coeff,y,xerr=[coeff-d.deployment_bootstrap_low.to_numpy(),d.deployment_bootstrap_high.to_numpy()-coeff],fmt='o',capsize=5,color='#216a83',markersize=7)
    ax.axvline(0,color='black',lw=1); ax.set_yticks(y,[names[x] for x in d.variable]); ax.invert_yaxis()
    ax.set(xlabel='Standardized association with daily isolation',title='Wind, waves and vessels: joint deployment-month model')
    ax.text(.02,-.23,'Points: coefficients  |  bars: 95% deployment-bootstrap intervals  |  949 days',transform=ax.transAxes,fontsize=9)
    fig.tight_layout(); fig.savefig(OUT/'clear_figure_3_context.png',dpi=200); plt.close(fig)

def audio():
    data=pd.read_csv(OUT/'results'/'audio_samples'/'minute_band_levels.csv',parse_dates=['minute_start']); data.minute_start=pd.to_datetime(data.minute_start,utc=True)
    cols=[c for c in data.columns if c not in ('minute_start','example')]; freq=np.asarray([float(c) for c in cols]); ids=np.array([0,6,12,18,24,32])
    titles={'P1-a':'Motif day: 2019-11-29 (SB01_06)','P1-b':'Motif day: 2021-11-27 (SB01_18)','U1-early':'Unusual day: 2020-10-02, early (SB01_12; unverified)','U1-late':'Unusual day: 2020-10-02, later (SB01_12; unverified)'}
    values=data[cols].to_numpy(); low,high=np.nanpercentile(values,[1,99])
    fig,axes=plt.subplots(4,1,figsize=(10,9.5),sharey=True,constrained_layout=True)
    for ax,(key,title) in zip(axes,titles.items()):
        sub=data[data.example.eq(key)]; t=mdates.date2num(sub.minute_start.dt.to_pydatetime())
        image=ax.pcolormesh(t,np.arange(len(freq)),sub[cols].to_numpy().T,cmap='viridis',vmin=low,vmax=high,shading='auto')
        ax.xaxis.set_major_locator(mdates.MinuteLocator(byminute=[0,30],tz=mdates.UTC)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M',tz=mdates.UTC)); ax.set_yticks(ids,[f'{freq[i]:g}' for i in ids]); ax.set_title(title,loc='left',fontsize=10); ax.set_ylabel('Band center\n(Hz)'); ax.set_xlabel('Time of day (UTC)')
    fig.colorbar(image,ax=axes,label='Approximate sound level (dB re 1 µPa)',shrink=.85); fig.suptitle('Selected audio: approximate one-minute band levels',fontsize=14)
    fig.savefig(OUT/'clear_figure_5_audio.png',dpi=180); plt.close(fig)

if __name__=='__main__':
    agreement(); motif(); context(); audio()
