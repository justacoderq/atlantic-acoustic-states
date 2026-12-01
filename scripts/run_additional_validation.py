"""Season-matched neighbor sensitivity and chronological prediction check."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results'/'extended_study'
def main():
    m=pd.read_csv(ROOT/'results'/'distance_first'/'tables'/'daily_windows.csv',parse_dates=['date']); dates=pd.to_datetime(m.date,utc=True)
    day=dates.astype('int64').to_numpy()//(86400*10**9); doy=dates.dt.dayofyear.to_numpy(); dep=m.deployment.to_numpy()
    dist=np.load(ROOT/'results'/'distance_first'/'daily_distance_matrices.npz')['shape_only']; rng=np.random.default_rng(20261201); rows=[]
    for i in range(len(m)):
        seasonal=np.minimum(np.abs(doy-doy[i]),366-np.abs(doy-doy[i]))<=30
        eligible=(np.abs(day-day[i])>=14)&seasonal
        same=np.flatnonzero(eligible&(dep==dep[i])); other=np.flatnonzero(eligible&(dep!=dep[i])); n=min(len(same),len(other))
        if n<5: continue
        same_nearest=np.min(dist[i,same]); cross=np.mean([np.min(dist[i,rng.choice(other,n,replace=False)]) for _ in range(100)])
        rows.append({'window_id':i,'deployment':dep[i],'candidate_count':n,'same_nearest':same_nearest,'matched_cross_nearest':cross,'difference_same_minus_cross':same_nearest-cross})
    matched=pd.DataFrame(rows); matched.to_csv(OUT/'season_matched_deployment.csv',index=False)
    deps=matched.deployment.unique(); boot=[]
    for _ in range(1000):
        sample=pd.concat([matched[matched.deployment==dep] for dep in rng.choice(deps,len(deps),replace=True)])
        boot.append(sample.difference_same_minus_cross.mean())
    summary=pd.DataFrame([{'n_days':len(matched),'n_deployments':len(deps),'mean_same_minus_cross':matched.difference_same_minus_cross.mean(),'bootstrap_low':np.percentile(boot,2.5),'bootstrap_high':np.percentile(boot,97.5),'season_window_days':30,'minimum_per_pool':5}]); summary.to_csv(OUT/'season_matched_summary.csv',index=False)
    ctx=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date']); ctx['date']=pd.to_datetime(ctx.date,utc=True)
    weather=pd.read_csv(ROOT/'Data Mining Project'/'weather_hourly.csv'); ships=pd.read_csv(ROOT/'Data Mining Project'/'ships_hourly.csv')
    for src in (weather,ships): src['date']=pd.to_datetime(src.hour_utc,utc=True).dt.floor('D')
    cols=['WSPD','WVHT_44098','ship_minutes_mean']
    for name,src,key in [('WSPD',weather,'WSPD'),('WVHT_44098',weather,'WVHT_44098'),('ship_minutes',ships,'ship_minutes_mean')]: ctx[key+'_n']=ctx.date.map(src.groupby('date')[name].count())
    d=ctx.loc[np.logical_and.reduce([ctx[c+'_n']>=20 for c in cols])].dropna(subset=cols+['shape_isolation']).copy()
    train=d.date<pd.Timestamp('2021-01-01',tz='UTC'); test=~train
    models={'training_mean':DummyRegressor(strategy='mean'),'linear_ridge':make_pipeline(StandardScaler(),Ridge(alpha=1.0)),'nonlinear_hist_gradient_boosting':HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=7,l2_regularization=10,min_samples_leaf=30,random_state=2026)}
    predictions=d.loc[test,['date','deployment','shape_isolation']].copy(); output=[]
    for name,model in models.items():
        model.fit(d.loc[train,cols],d.loc[train,'shape_isolation']); pred=model.predict(d.loc[test,cols]); predictions[name]=pred
        output.append({'model':name,'n_train':int(train.sum()),'n_test':int(test.sum()),'train_end':'2020-12-31','test_start':'2021-01-01','mae':mean_absolute_error(d.loc[test,'shape_isolation'],pred),'r2':r2_score(d.loc[test,'shape_isolation'],pred)})
    predictions.to_csv(OUT/'heldout_predictions.csv',index=False); pd.DataFrame(output).to_csv(OUT/'heldout_model_comparison.csv',index=False)
    print(summary.to_string(index=False)); print(pd.DataFrame(output).to_string(index=False))
if __name__=='__main__': main()
