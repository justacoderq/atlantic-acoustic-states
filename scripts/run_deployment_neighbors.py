"""Compare nearest shape matches within and across deployments."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results'/'extended_study'
def main():
    m=pd.read_csv(ROOT/'results'/'distance_first'/'tables'/'daily_windows.csv',parse_dates=['date'])
    dates=pd.to_datetime(m.date,utc=True).astype('int64').to_numpy()//(86400*10**9)
    dep=m.deployment.to_numpy(); distance=np.load(ROOT/'results'/'distance_first'/'daily_distance_matrices.npz')['shape_only']
    eligible=np.abs(dates[:,None]-dates[None,:])>=14; rows=[]
    for scope in ('same','different'):
        match=dep[:,None]==dep[None,:]; valid=eligible & (match if scope=='same' else ~match)
        masked=np.where(valid,distance,np.inf); target=np.argmin(masked,axis=1); finite=np.isfinite(masked[np.arange(len(m)),target])
        for i in np.flatnonzero(finite): rows.append({'scope':scope,'source_window_id':i,'neighbor_window_id':int(target[i]),'distance':masked[i,target[i]],'source_deployment':dep[i],'neighbor_deployment':dep[target[i]]})
    out=pd.DataFrame(rows); out.to_csv(OUT/'deployment_neighbor_sensitivity.csv',index=False)
    # Match candidate counts to avoid favoring the much larger cross-deployment pool.
    rng=np.random.default_rng(20261201); matched=[]
    for i in range(len(m)):
        same=np.flatnonzero(eligible[i] & (dep==dep[i])); other=np.flatnonzero(eligible[i] & (dep!=dep[i])); n=min(len(same),len(other))
        if n<1: continue
        draws=[distance[i,rng.choice(other,n,replace=False)].min() for _ in range(100)]
        matched.append({'window_id':i,'same_candidates':n,'same_nearest':distance[i,same].min(),'matched_cross_nearest_mean':np.mean(draws)})
    pd.DataFrame(matched).to_csv(OUT/'deployment_matched_candidates.csv',index=False)
    print('matched mean nearest distances',pd.DataFrame(matched)[['same_nearest','matched_cross_nearest_mean']].mean().to_dict())
    print(out.groupby('scope').distance.agg(['size','median','mean']).to_string())
if __name__=='__main__': main()
