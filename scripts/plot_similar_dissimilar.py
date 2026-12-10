"""Plot one source day beside a similar and a dissimilar same-season day."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows, daily_distance_matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports'/'final_figures'/'similar_and_dissimilar_days.png'
ds=load_acoustic_spectrum(ROOT/'Data Mining Project'/'all.csv')
w=build_complete_daily_windows(ds.observations,ds.spectrum)
dates=pd.to_datetime(w.metadata.date,utc=True)
source=np.flatnonzero(dates.eq(pd.Timestamp('2021-11-27',tz='UTC')))[0]
days=dates.dt.dayofyear.to_numpy(); dif=np.abs(days-days[source])
eligible=((dates-dates.iloc[source]).abs().dt.days>=14).to_numpy() & (np.minimum(dif,366-dif)<=30)
dist=daily_distance_matrix(w.shape_vectors); near=np.flatnonzero(eligible)[np.argmin(dist[source,eligible])]
# Remove deployments marked unverified and a documented recording-gap date.
eligible &= ~w.metadata.deployment.isin(['SB01_11','SB01_12','SB01_13']).to_numpy()
eligible &= dates.ne(pd.Timestamp('2019-10-30',tz='UTC')).to_numpy()
far=np.flatnonzero(eligible)[np.argmax(dist[source,eligible])]
freq=np.asarray(ds.frequencies); ticks=np.array([0,6,12,18,24,32])
fig,axes=plt.subplots(1,3,figsize=(13,4.6),sharey=True,constrained_layout=True)
for ax,idx,label in zip(axes,[source,near,far],['Reference day','Closest match','Dissimilar comparison']):
    mat=w.shape_vectors[idx].reshape(24,len(freq))
    im=ax.imshow(mat.T,origin='lower',aspect='auto',cmap='RdBu_r',vmin=-3,vmax=3,extent=(-.5,23.5,-.5,len(freq)-.5))
    meta=w.metadata.iloc[idx]; subtitle='' if idx==source else f' | distance {dist[source,idx]:.3f}'
    ax.set_title(f'{label}\n{dates.iloc[idx].date()} ({meta.deployment}){subtitle}',fontsize=10)
    ax.set_xticks([0,6,12,18,23]); ax.set_xlabel('Hour of day (UTC)'); ax.set_yticks(ticks,[f'{freq[j]:g}' for j in ticks])
axes[0].set_ylabel('Frequency band center (Hz)')
fig.colorbar(im,ax=axes,label='Standardized shape value (standard deviations)',extend='both',shrink=.9)
fig.suptitle('Similar and dissimilar daily sound patterns',fontsize=14)
fig.savefig(OUT,dpi=200); plt.close(fig)
print(f'closest {dates.iloc[near].date()} {dist[source,near]:.6f}; dissimilar {dates.iloc[far].date()} {dist[source,far]:.6f}; candidates {eligible.sum()}')
