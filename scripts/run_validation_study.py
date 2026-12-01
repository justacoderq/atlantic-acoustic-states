"""Temporal sensitivity, weekly objects, and context checks for daily similarity."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import pairwise_distances
from src.data_loading import load_acoustic_spectrum
from src.daily_similarity import build_complete_daily_windows, daily_distance_matrix, nonoverlap_neighbors

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'extended_study'

def main():
    data = load_acoustic_spectrum(ROOT / 'Data Mining Project' / 'all.csv')
    w = build_complete_daily_windows(data.observations, data.spectrum)
    meta = w.metadata.copy(); dates = pd.to_datetime(meta.date, utc=True)
    level = daily_distance_matrix(w.level_vectors); shape = daily_distance_matrix(w.shape_vectors)
    records = []
    day_numbers = dates.astype('int64').to_numpy() // (86400 * 10**9)
    for sep in (7, 14, 30, 60):
        eligible = np.abs(day_numbers[:, None] - day_numbers[None, :]) >= sep
        ordered = {name: np.argsort(np.where(eligible, dist, np.inf), axis=1, kind='stable')[:, :20] for name, dist in [('level', level), ('shape', shape)]}
        for k in (5, 10, 20):
            ai=ordered['level'][:, :k]; bi=ordered['shape'][:, :k]
            sa=np.take_along_axis(level,ai,axis=1).mean(axis=1); sb=np.take_along_axis(shape,bi,axis=1).mean(axis=1)
            records.append({'separation_days':sep,'k':k,'top_neighbor_agreement':(ai[:,0] == bi[:,0]).mean(),'isolation_rank_spearman':spearmanr(sa,sb).statistic})
    pd.DataFrame(records).to_csv(OUT/'sensitivity.csv',index=False)
    # A random eligible neighbor is a temporal availability baseline, not a causal null.
    rng=np.random.default_rng(2026); base=[]
    for i, date in enumerate(dates):
        eligible=np.flatnonzero(np.abs((dates-date).dt.days.to_numpy())>=14)
        j=rng.choice(eligible, size=100, replace=True)
        delta=np.minimum((date.month-dates.iloc[j].dt.month.to_numpy())%12,(dates.iloc[j].dt.month.to_numpy()-date.month)%12)
        base.extend(delta<=1)
    pd.DataFrame([{'baseline':'random eligible neighbor','within_one_month_fraction':np.mean(base),'draws':len(base)}]).to_csv(OUT/'seasonal_baseline.csv',index=False)
    # Non-overlapping seven-day blocks, all days complete, same deployment.
    weekly=[]; weekly_meta=[]
    for dep, group in meta.groupby('deployment',sort=False):
        indices=group.index.to_numpy()
        for start in range(0,len(indices)-6,7):
            ids=indices[start:start+7]; dt=dates.iloc[ids]
            if not dt.diff().dropna().eq(pd.Timedelta(days=1)).all(): continue
            weekly.append(w.shape_vectors[ids].ravel()); weekly_meta.append({'date':dt.iloc[0], 'deployment':dep})
    weekly_meta=pd.DataFrame(weekly_meta); weekly_meta['window_id']=np.arange(len(weekly_meta))
    weekly_distance=daily_distance_matrix(np.array(weekly)); wn=nonoverlap_neighbors(weekly_distance,weekly_meta,k=10,separation_days=14)
    wn.to_csv(OUT/'weekly_neighbors.csv',index=False); weekly_meta.to_csv(OUT/'weekly_windows.csv',index=False)
    # Same-year-month adjustment reduces shared season and temporal confounding.
    context=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date']); context['month_block']=context.date.dt.strftime('%Y-%m')
    weather=pd.read_csv(ROOT/'Data Mining Project'/'weather_hourly.csv'); weather['date']=pd.to_datetime(weather.hour_utc,utc=True).dt.floor('D')
    ships=pd.read_csv(ROOT/'Data Mining Project'/'ships_hourly.csv'); ships['date']=pd.to_datetime(ships.hour_utc,utc=True).dt.floor('D')
    for name, source in [('WSPD',weather),('WVHT_44098',weather),('ship_minutes',ships)]:
        counts=source.groupby('date')[name].count(); key='ship_minutes_mean' if name=='ship_minutes' else name
        context[key+'_hours']=context.date.map(counts)
    rows=[]
    for col in ('WSPD','WVHT_44098','ship_minutes_mean'):
        d=context.loc[context[col+'_hours']>=20,['shape_isolation',col,'month_block']].dropna().copy()
        d=d.groupby('month_block').filter(lambda x:len(x)>=5)
        for v in ('shape_isolation',col): d[v+'_centered']=d[v]-d.groupby('month_block')[v].transform('mean')
        rho=spearmanr(d.shape_isolation_centered,d[col+'_centered']).statistic
        blocks=d.month_block.unique(); boots=[]
        for _ in range(500):
            selected=rng.choice(blocks,len(blocks),replace=True)
            sample=pd.concat([d[d.month_block==b] for b in selected],ignore_index=True)
            boots.append(spearmanr(sample.shape_isolation_centered,sample[col+'_centered']).statistic)
        rows.append({'variable':col,'n_days':len(d),'n_month_blocks':len(blocks),'within_month_spearman':rho,'block_bootstrap_2_5':np.percentile(boots,2.5),'block_bootstrap_97_5':np.percentile(boots,97.5)})
    pd.DataFrame(rows).to_csv(OUT/'context_within_month.csv',index=False)
    animals=pd.read_csv(ROOT/'data'/'processed'/'animals_daily.csv',parse_dates=['date'])
    animals['date']=pd.to_datetime(animals.date,utc=True)
    animals=animals[animals.keep_day.astype(str).str.lower().eq('true')]
    animal_rows=[]
    for species, group in animals.groupby('animal'):
        d=context[['date','shape_isolation','month_block']].merge(group[['date','presence']],on='date').dropna()
        d=d.groupby('month_block').filter(lambda x:len(x)>=5 and x.presence.nunique()==2).copy()
        if len(d)<10: continue
        d['isolation_centered']=d.shape_isolation-d.groupby('month_block').shape_isolation.transform('mean')
        d['presence_centered']=d.presence-d.groupby('month_block').presence.transform('mean')
        rho=spearmanr(d.isolation_centered,d.presence_centered).statistic
        animal_rows.append({'species':species,'n_days':len(d),'present_days':int(d.presence.sum()),'month_blocks':d.month_block.nunique(),'within_month_spearman':rho})
    pd.DataFrame(animal_rows).to_csv(OUT/'animal_within_month.csv',index=False)
    print('weekly windows',len(weekly_meta)); print('random within month',np.mean(base)); print(pd.DataFrame(rows).to_string(index=False))

if __name__=='__main__': main()
