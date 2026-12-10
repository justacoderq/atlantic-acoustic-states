"""Create a compact poster graphic from the saved nearest-neighbor results."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[2]
df = pd.read_csv(root/'results/wow_discoveries/tables/five_way_neighbor_agreement.csv', index_col=0)
pairs = [('Level vs. shape', 'Level + Euclidean', 'Shape + Euclidean'),
         ('Level vs. daily timing', 'Level + Euclidean', 'Diurnal-Evolution'),
         ('Shape vs. daily timing', 'Shape + Euclidean', 'Diurnal-Evolution')]
fig, ax = plt.subplots(figsize=(10, 3.1), constrained_layout=True)
labels = [a for a, _, _ in pairs]
values = [float(df.loc[b,c])*100 for _, b, c in pairs]
bars = ax.barh(labels[::-1], values[::-1], color=['#46a9a3','#1b7d87','#143e57'])
ax.set_xlim(0, 33); ax.set_xlabel('Days with the same nearest neighbor (%)', fontsize=15)
ax.tick_params(labelsize=15); ax.spines[['top','right','left']].set_visible(False)
ax.grid(axis='x', alpha=.18); ax.set_axisbelow(True)
for b,v in zip(bars,values[::-1]): ax.text(v+.5,b.get_y()+b.get_height()/2,f'{v:.1f}%',va='center',fontsize=17,fontweight='bold',color='#143e57')
fig.savefig(Path(__file__).parent/'neighbor_agreement.png',dpi=200,facecolor='white')

import sys
sys.path.insert(0,str(root))
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows
data=load_acoustic_spectrum(root/'Data Mining Project/all.csv')
windows=build_complete_daily_windows(data.observations,data.spectrum)
dates=pd.to_datetime(windows.metadata.date,utc=True)
idx=dates.eq(pd.Timestamp('2020-10-02',tz='UTC')).to_numpy().nonzero()[0][0]
matrix=windows.raw_matrices[idx]
fig,ax=plt.subplots(figsize=(9,3.3),constrained_layout=True)
im=ax.imshow(matrix.T,origin='lower',aspect='auto',cmap='magma',vmin=65,vmax=108)
ax.set_xlabel('Hour of day (UTC)',fontsize=14); ax.set_ylabel('Frequency band (Hz)',fontsize=14)
ticks=[0,6,12,18,24,32]
ax.set_yticks(ticks,[f'{data.frequencies[t]:g}' for t in ticks]); ax.tick_params(labelsize=12)
bar=fig.colorbar(im,ax=ax,pad=.02); bar.set_label('dB re 1 µPa',fontsize=12); bar.ax.tick_params(labelsize=11)
fig.savefig(Path(__file__).parent/'example_daily_matrix.png',dpi=200,facecolor='white')
