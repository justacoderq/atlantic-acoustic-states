"""Exploratory Chronos-Bolt embedding of the daily broadband mean only.

This is a univariate comparison, not a full 33-band embedding. Requires the
chronos-forecasting package, torch, transformers and the pretrained weights.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from chronos import ChronosBoltPipeline
from sklearn.metrics import pairwise_distances
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows, nonoverlap_neighbors

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'extended_study'
def main():
    ds=load_acoustic_spectrum(ROOT/'Data Mining Project'/'all.csv')
    w=build_complete_daily_windows(ds.observations,ds.spectrum)
    series=w.raw_matrices.mean(axis=2).astype('float32')
    model=ChronosBoltPipeline.from_pretrained('amazon/chronos-bolt-tiny',device_map='cpu',torch_dtype=torch.float32)
    embeddings=[]
    with torch.no_grad():
        for start in range(0,len(series),64):
            encoded,_=model.embed(torch.tensor(series[start:start+64]))
            embeddings.append(encoded.mean(dim=1).cpu().numpy())
    vec=np.concatenate(embeddings); dist=pairwise_distances(vec)
    np.save(OUT/'chronos_broadband_embeddings.npy',vec)
    nearest=nonoverlap_neighbors(dist,w.metadata,k=10,separation_days=14)
    nearest.to_csv(OUT/'chronos_broadband_neighbors.csv',index=False)
    baseline=pd.read_csv(OUT/'level_neighbors.csv').query('neighbor_rank==1').set_index('source_window_id').neighbor_window_id
    first=nearest.query('neighbor_rank==1').set_index('source_window_id').neighbor_window_id
    broadband=nonoverlap_neighbors(pairwise_distances(series),w.metadata,k=10,separation_days=14)
    broadband.to_csv(OUT/'broadband_euclidean_neighbors.csv',index=False)
    broadband_first=broadband.query('neighbor_rank==1').set_index('source_window_id').neighbor_window_id
    pd.DataFrame([{'model':'amazon/chronos-bolt-tiny','input':'24 hourly arithmetic mean band levels','n_days':len(vec),'dimensions':vec.shape[1],'level_nearest_agreement':(first==baseline).mean(),'broadband_euclidean_nearest_agreement':(first==broadband_first).mean()}]).to_csv(OUT/'chronos_summary.csv',index=False)
    print('embedding shape',vec.shape,'nearest agreement with level',(first==baseline).mean())
if __name__=='__main__': main()
