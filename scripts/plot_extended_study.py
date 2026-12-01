"""Create compact figures for the exploratory study."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path(__file__).resolve().parents[1]/'results'/'extended_study'
def main():
    sensitivity=pd.read_csv(OUT/'sensitivity.csv')
    fig, ax=plt.subplots(1,2,figsize=(10,4))
    for k,g in sensitivity.groupby('k'):
        ax[0].plot(g.separation_days,g.top_neighbor_agreement,marker='o',label=f'k={k}')
        ax[1].plot(g.separation_days,g.isolation_rank_spearman,marker='o',label=f'k={k}')
    ax[0].set(ylabel='Fraction with same nearest neighbor',xlabel='Minimum separation (days)',ylim=(0,1),title='Nearest-neighbor agreement')
    ax[1].set(ylabel='Spearman correlation',xlabel='Minimum separation (days)',ylim=(0,1),title='Isolation ranking agreement'); ax[1].legend()
    fig.tight_layout(); fig.savefig(OUT/'sensitivity.png',dpi=180); plt.close(fig)
    d=pd.read_csv(OUT/'context_within_month.csv'); fig,ax=plt.subplots(figsize=(7,3.8)); y=range(len(d))
    ax.errorbar(d.within_month_spearman,y,xerr=[d.within_month_spearman-d.block_bootstrap_2_5,d.block_bootstrap_97_5-d.within_month_spearman],fmt='o',capsize=4)
    ax.axvline(0,color='black',linewidth=1); ax.set_yticks(list(y),d.variable); ax.set(xlabel='Within-month Spearman correlation (month-block bootstrap interval)',title='Shape isolation and external context'); fig.tight_layout(); fig.savefig(OUT/'context_within_month.png',dpi=180); plt.close(fig)
if __name__=='__main__': main()
