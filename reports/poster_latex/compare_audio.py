"""Plot matched raw-audio spectra; normalized only to show frequency alignment."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import welch
import soundfile as sf

here=Path(__file__).resolve().parent
fig, axes=plt.subplots(2,1,figsize=(10,5),sharex=True,constrained_layout=True)
for ax,site,color in zip(axes,['SB01','SB02'],['#0d526f','#e57851']):
    p=here/'audio'/f'E2_2021-03-10_{site}_20210310T091942Z_60s.flac'
    x,sr=sf.read(p); f,P=welch(x-np.mean(x),sr,nperseg=sr)
    use=(f>=350)&(f<=450); y=10*np.log10(np.maximum(P[use],1e-30)); y-=y.max()
    ax.plot(f[use],y,color=color,lw=1.8)
    ax.axvline(402,color='#435967',ls='--',lw=1)
    ax.set_ylim(-55,4); ax.set_ylabel(site+'\nrelative dB',fontsize=14,fontweight='bold')
    ax.tick_params(labelsize=12); ax.grid(alpha=.13); ax.spines[['top','right']].set_visible(False)
    ax.text(402,1,'402 Hz',ha='left',va='bottom',fontsize=11,color='#435967')
axes[-1].set_xlabel('Frequency (Hz)',fontsize=15)
fig.savefig(here/'matched_spectra.png',dpi=200,facecolor='white')
