"""Exploratory acoustic investigation of 2 Oct 2020; no source identification."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import butter, sosfiltfilt, spectrogram, find_peaks, welch
import soundfile as sf
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'october_investigation'
SOURCE=OUT/'source'/'data'/'audio_samples'/'clips'
MINUTES=ROOT/'reports'/'final_figures'/'results'/'audio_samples'/'minute_band_levels.csv'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ds=load_acoustic_spectrum(ROOT/'Data Mining Project'/'all.csv')
    hour=ds.observations.copy(); hour['time']=pd.to_datetime(hour.time,utc=True)
    hour=pd.concat([hour,ds.spectrum],axis=1)
    hour['400_contrast_db']=hour.sound_400Hz-(hour.sound_315Hz+hour.sound_500Hz)/2
    hour['low_20_40_mean_db']=hour[['sound_20Hz','sound_25Hz','sound_31.5Hz','sound_40Hz']].mean(axis=1)
    hour['date']=hour.time.dt.floor('D')
    w=build_complete_daily_windows(ds.observations,ds.spectrum)
    meta=w.metadata.copy(); meta['date']=pd.to_datetime(meta.date,utc=True)
    daily=hour.groupby('date').agg(hours=('time','size'),contrast_max=('400_contrast_db','max'),contrast_median=('400_contrast_db','median'),low_mean=('low_20_40_mean_db','mean')).reset_index()
    daily=meta.merge(daily,on='date',how='left')
    for col in ['contrast_max','contrast_median','low_mean']:
        daily[col+'_percentile']=daily[col].rank(pct=True)*100
    daily.to_csv(OUT/'all_complete_day_contrasts.csv',index=False)
    target=daily[daily.date.eq(pd.Timestamp('2020-10-02',tz='UTC'))]
    target.to_csv(OUT/'october2_archive_ranks.csv',index=False)
    daily.nlargest(30,'contrast_max').to_csv(OUT/'highest_400_band_contrasts.csv',index=False)
    sub=hour[hour.date.eq(pd.Timestamp('2020-10-02',tz='UTC'))].copy()
    ships=pd.read_csv(ROOT/'Data Mining Project'/'ships_hourly.csv'); ships['time']=pd.to_datetime(ships.hour_utc,utc=True)
    weather=pd.read_csv(ROOT/'Data Mining Project'/'weather_hourly.csv'); weather['time']=pd.to_datetime(weather.hour_utc,utc=True)
    sub=sub.merge(ships[['time','ship_minutes']],on='time',how='left').merge(weather[['time','WSPD','WVHT_44098']],on='time',how='left')
    sub[['time','400_contrast_db','low_20_40_mean_db','ship_minutes','WSPD','WVHT_44098']].to_csv(OUT/'october2_hourly_context.csv',index=False)
    # Minute-level band summaries supplied by the teammate: 400 Hz denotes a band, not a measured tone.
    minute=pd.read_csv(MINUTES,parse_dates=['minute_start']); late=minute[minute.example.eq('U1-late')].copy()
    late['400_local_contrast_db']=late['400']-(late['315']+late['500'])/2
    late['400_over_window_median_db']=late['400']-late['400'].median()
    late[['minute_start','400','315','500','400_local_contrast_db','400_over_window_median_db']].to_csv(OUT/'october2_minute_400_band.csv',index=False)
    # Three committed 60-second clips: do not claim conclusions about the full four-hour files.
    clips=sorted(SOURCE.glob('*.flac')); summaries=[]
    fig,axes=plt.subplots(len(clips),2,figsize=(12,3.2*len(clips)),constrained_layout=True)
    for row,path in enumerate(clips):
        x,fs=sf.read(path); x=np.asarray(x,dtype=float)
        freq,t,p=spectrogram(x,fs,nperseg=4800,noverlap=3600,mode='psd')
        band=(freq>=200)&(freq<=700); power=10*np.log10(np.maximum(p[band],1e-20))
        im=axes[row,0].pcolormesh(t,freq[band],power,shading='auto',cmap='magma',vmin=-100,vmax=-45)
        axes[row,0].set(title=path.stem.replace('_60s',''),xlabel='Seconds within clip',ylabel='Frequency (Hz)')
        filtered=sosfiltfilt(butter(4,[350,450],btype='bandpass',fs=fs,output='sos'),x)
        n=int(fs*.1); env=np.sqrt(np.mean(filtered[:len(filtered)//n*n].reshape(-1,n)**2,axis=1)); t_env=np.arange(len(env))*.1
        axes[row,1].plot(t_env,env,lw=.9); axes[row,1].set(title='350–450 Hz filtered amplitude',xlabel='Seconds within clip',ylabel='RMS amplitude (digital units)')
        ff,px=welch(x,fs,nperseg=fs*2); valid=(ff>=350)&(ff<=450); peak=ff[valid][np.argmax(px[valid])]
        peaks,_=find_peaks(env,prominence=max(float(np.quantile(env,.75)-np.quantile(env,.25)),1e-10),distance=3)
        summaries.append({'clip':path.name,'sample_rate_hz':fs,'duration_seconds':len(x)/fs,'strongest_350_450_hz_frequency_hz':float(peak),'envelope_peaks_exploratory':len(peaks),'median_envelope_peak_spacing_seconds':float(np.median(np.diff(t_env[peaks]))) if len(peaks)>1 else np.nan})
    fig.colorbar(im,ax=axes[:,0],label='Power spectral density (dB, digital units)'); fig.savefig(OUT/'three_clips_spectrogram.png',dpi=180); plt.close(fig)
    pd.DataFrame(summaries).to_csv(OUT/'clip_signal_summary.csv',index=False)
    fig,ax=plt.subplots(2,1,figsize=(11,6.5),constrained_layout=True)
    ax[0].plot(pd.to_datetime(late.minute_start,utc=True),late['400_over_window_median_db']); ax[0].axhline(10,color='crimson',ls='--',label='10 dB above window median'); ax[0].set(title='October 2: one-minute 400 Hz band levels',ylabel='dB above this window median'); ax[0].legend()
    ax[1].plot(sub.time,sub['400_contrast_db'],marker='o'); ax[1].axhline(daily.contrast_max.quantile(.95),color='grey',ls='--',label='95th percentile of daily maxima'); ax[1].set(title='Same day: 400 Hz-band contrast in hourly data',ylabel='400 Hz minus adjacent bands (dB)',xlabel='Time (UTC)'); ax[1].legend()
    fig.savefig(OUT/'october2_minute_hourly.png',dpi=180); plt.close(fig)
    print('OCTOBER DAY',target[['date','deployment','contrast_max','contrast_max_percentile','contrast_median','contrast_median_percentile','low_mean','low_mean_percentile']].to_string(index=False))
    print('MINUTES',len(late),'above 10dB median',int((late['400_over_window_median_db']>=10).sum()))
    print(pd.DataFrame(summaries).to_string(index=False))
if __name__=='__main__': main()
