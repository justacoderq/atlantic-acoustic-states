"""Reproducible exploratory comparisons for the final project."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, DBSCAN
from sklearn.metrics import pairwise_distances, silhouette_score, adjusted_rand_score
from sklearn.neighbors import NearestNeighbors
from scipy.stats import spearmanr
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows, daily_distance_matrix, nonoverlap_neighbors
from src.features import build_interpretable_acoustic_features
from src.rhythm import contiguous_segments, daily_acoustic_frame, join_external_context

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'extended_study'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ds = load_acoustic_spectrum(ROOT / 'Data Mining Project' / 'all.csv')
    w = build_complete_daily_windows(ds.observations, ds.spectrum)
    dates = pd.to_datetime(w.metadata.date, utc=True)
    distances = {'level': daily_distance_matrix(w.level_vectors), 'shape': daily_distance_matrix(w.shape_vectors)}
    distances['shape_cosine'] = pairwise_distances(w.shape_vectors, metric='cosine')
    pca = PCA(n_components=0.9, svd_solver='full')
    scores = pca.fit_transform(w.shape_vectors)
    distances['shape_pca90'] = daily_distance_matrix(scores)
    neighbors = {name: nonoverlap_neighbors(d, w.metadata, k=10, separation_days=14) for name, d in distances.items()}
    first = pd.DataFrame({name: frame.query('neighbor_rank == 1').set_index('source_window_id').neighbor_window_id for name, frame in neighbors.items()})
    agreement = pd.DataFrame({a: {b: (first[a] == first[b]).mean() for b in first} for a in first})
    agreement.to_csv(OUT / 'neighbor_agreement.csv')
    rows = []
    for name, frame in neighbors.items():
        top = frame.query('neighbor_rank == 1').copy()
        a = pd.to_datetime(top.source_date, utc=True); b = pd.to_datetime(top.neighbor_date, utc=True)
        month_gap = np.minimum((a.dt.month.to_numpy()-b.dt.month.to_numpy()) % 12, (b.dt.month.to_numpy()-a.dt.month.to_numpy()) % 12)
        rows.append({'representation': name, 'median_nearest_distance': top.distance.median(), 'same_month_fraction': np.mean(month_gap == 0), 'within_one_month_fraction': np.mean(month_gap <= 1)})
        frame.to_csv(OUT / f'{name}_neighbors.csv', index=False)
    pd.DataFrame(rows).to_csv(OUT / 'nearest_neighbor_summary.csv', index=False)
    models = []
    for k in (2, 3, 4, 5, 6, 8):
        labels = [KMeans(n_clusters=k, random_state=seed, n_init=10).fit_predict(scores) for seed in (42, 123, 2026)]
        models.append({'method':'kmeans', 'parameter':k, 'clusters':k, 'noise_fraction':0, 'silhouette':silhouette_score(scores, labels[0], sample_size=1000, random_state=42), 'seed_ari':np.mean([adjusted_rand_score(labels[0], labels[i]) for i in (1,2)])})
    knn = NearestNeighbors(n_neighbors=11).fit(scores).kneighbors(scores)[0][:, -1]
    for quantile in (0.25, 0.5, 0.75):
        eps = np.quantile(knn, quantile)
        labels = DBSCAN(eps=eps, min_samples=10).fit_predict(scores)
        mask = labels != -1; count = len(set(labels[mask]))
        sil = silhouette_score(scores[mask], labels[mask], sample_size=min(1000, mask.sum()), random_state=42) if count > 1 and mask.sum() > count else np.nan
        models.append({'method':'dbscan', 'parameter':eps, 'clusters':count, 'noise_fraction':1-mask.mean(), 'silhouette':sil, 'seed_ari':np.nan})
    pd.DataFrame(models).to_csv(OUT / 'clustering_comparison.csv', index=False)
    hourly = pd.concat([ds.observations, build_interpretable_acoustic_features(ds.spectrum)], axis=1)
    hourly['segment_id'] = contiguous_segments(hourly)
    context, _, _ = join_external_context(daily_acoustic_frame(hourly), ROOT, None)
    daily = w.metadata.merge(context, on='date', how='left')
    daily['shape_isolation'] = neighbors['shape'].groupby('source_window_id').distance.mean().reindex(daily.window_id).to_numpy()
    candidates = ['ship_minutes_mean','WSPD','WVHT_44098','PRES','animal_humpback_whale','animal_fin_whale','animal_minke_whale']
    correlations=[]
    for col in candidates:
        if col not in daily: continue
        x = daily[['shape_isolation',col]].dropna()
        if len(x) > 3 and x[col].nunique()>1:
            rho, p = spearmanr(x.shape_isolation, x[col]); correlations.append({'variable':col,'n':len(x),'spearman_rho':rho,'unadjusted_p':p})
    pd.DataFrame(correlations).to_csv(OUT / 'isolation_context_correlations.csv',index=False)
    daily.to_csv(OUT / 'daily_context.csv',index=False)
    fig,ax=plt.subplots(figsize=(7,5)); im=ax.imshow(agreement,vmin=0,vmax=1,cmap='viridis'); ax.set_xticks(range(len(agreement)),agreement.columns,rotation=35,ha='right'); ax.set_yticks(range(len(agreement)),agreement.index)
    for i in range(len(agreement)):
        for j in range(len(agreement)): ax.text(j,i,f'{agreement.iloc[i,j]:.2f}',ha='center',va='center',color='white' if agreement.iloc[i,j]<.5 else 'black')
    fig.colorbar(im,ax=ax,label='Same nearest neighbor fraction'); fig.tight_layout(); fig.savefig(OUT/'neighbor_agreement.png',dpi=180); plt.close(fig)
    print('days',len(w.metadata),'PCA components',scores.shape[1]); print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(models).to_string(index=False)); print(pd.DataFrame(correlations).to_string(index=False))

if __name__ == '__main__': main()
