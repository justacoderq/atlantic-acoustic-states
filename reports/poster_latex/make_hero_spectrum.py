"""Make a visual comparison from Jacob's simultaneous original audio clips."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import welch
import soundfile as sf

root=Path(__file__).resolve().parent
fig,ax=plt.subplots(figsize=(11,4.4),constrained_layout=True,facecolor='#f3f9f7')
ax.set_facecolor('#f3f9f7')
for site,color in [('SB01','#0b415a'),('SB02','#e36c4c')]:
    path=root/'audio'/f'E2_2021-03-10_{site}_20210310T091942Z_60s.flac'
    x,sr=sf.read(path)
    f,p=welch(x-x.mean(),sr,nperseg=sr)
    m=(f>=350)&(f<=450)
    y=10*np.log10(np.maximum(p[m],1e-30)); y-=y.max()
    ax.plot(f[m],y,lw=3.1,color=color,label=site,alpha=.92)
ax.axvline(402,ls='--',lw=1.6,color='#087f82')
ax.scatter([402],[0],s=140,color='#087f82',edgecolor='white',linewidth=2,zorder=5)
ax.annotate('402 Hz',xy=(402,0),xytext=(406,-5),fontsize=23,fontweight='bold',color='#087f82')
ax.set(xlim=(350,450),ylim=(-55,5),xlabel='Frequency (Hz)',ylabel='Level relative to each clip’s peak (dB)')
ax.tick_params(labelsize=14);ax.xaxis.label.set_size(16);ax.yaxis.label.set_size(14)
ax.legend(frameon=False,fontsize=16,loc='lower left',ncol=2);ax.grid(alpha=.16)
ax.spines[['top','right']].set_visible(False)
fig.savefig(root/'hero_spectrum.png',dpi=220,facecolor='#f3f9f7')
