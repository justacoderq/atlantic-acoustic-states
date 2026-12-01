"""Sensitivity checks for observational daily context associations.

Coefficients are standardized associations, not causal estimates. Month by
deployment fixed effects absorb group means; bootstrap clusters deployments.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'extended_study'
COLS=['WSPD','WVHT_44098','ship_minutes_mean']

def fit(frame, predictors, group='block'):
    """Within-block OLS with globally standardized x and y."""
    d=frame.copy()
    variables=['shape_isolation']+predictors
    for v in variables:
        scale=d[v].std(ddof=0)
        if not scale: return np.full(len(predictors),np.nan)
        d[v]=(d[v]-d[v].mean())/scale
        d[v]=d[v]-d.groupby(group)[v].transform('mean')
    return np.linalg.lstsq(d[predictors].to_numpy(),d.shape_isolation.to_numpy(),rcond=None)[0]

def main():
    rng=np.random.default_rng(20261201)
    d=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date'])
    d['date']=pd.to_datetime(d.date,utc=True)
    d['month']=d.date.dt.strftime('%Y-%m')
    d['block']=d.deployment.astype(str)+'_'+d.month
    weather=pd.read_csv(ROOT/'Data Mining Project'/'weather_hourly.csv')
    ships=pd.read_csv(ROOT/'Data Mining Project'/'ships_hourly.csv')
    for source in (weather,ships): source['date']=pd.to_datetime(source.hour_utc,utc=True).dt.floor('D')
    for column,source,key in [('WSPD',weather,'WSPD'),('WVHT_44098',weather,'WVHT_44098'),('ship_minutes',ships,'ship_minutes_mean')]:
        d[key+'_n']=d.date.map(source.groupby('date')[column].count())
    results=[]; loo=[]
    for threshold in (20,24):
        mask=np.logical_and.reduce([d[c+'_n']>=threshold for c in COLS])
        x=d.loc[mask,['date','deployment','block','shape_isolation']+COLS].dropna().copy()
        x=x.groupby('block').filter(lambda g:len(g)>=5).reset_index(drop=True)
        coefs=fit(x,COLS); deps=x.deployment.unique(); boot=[]
        for _ in range(500):
            samples=[]
            for i,dep in enumerate(rng.choice(deps,len(deps),replace=True)):
                z=x[x.deployment==dep].copy(); z['block']=str(i)+'_'+z.block; samples.append(z)
            boot.append(fit(pd.concat(samples,ignore_index=True),COLS))
        ci=np.nanpercentile(np.array(boot),[2.5,97.5],axis=0)
        for j,c in enumerate(COLS):
            results.append({'coverage_hours':threshold,'variable':c,'n_days':len(x),'n_deployments':len(deps),'n_blocks':x.block.nunique(),'standardized_coefficient':coefs[j],'deployment_bootstrap_low':ci[0,j],'deployment_bootstrap_high':ci[1,j]})
            for dep in deps:
                loo.append({'coverage_hours':threshold,'variable':c,'excluded_deployment':dep,'coefficient':fit(x[x.deployment!=dep],COLS)[j]})
    pd.DataFrame(results).to_csv(OUT/'adjusted_context.csv',index=False)
    pd.DataFrame(loo).to_csv(OUT/'leave_one_deployment_out.csv',index=False)
    # Compare day-to-day changes only on actual adjacent days in a deployment.
    x=d.sort_values(['deployment','date']).copy(); previous=x.groupby('deployment').date.shift()
    adjacent=x.date.sub(previous).eq(pd.Timedelta(days=1))
    for c in ['shape_isolation']+COLS: x['delta_'+c]=x[c]-x.groupby('deployment')[c].shift()
    for c in COLS: adjacent &= (x[c+'_n']>=20)&(x.groupby('deployment')[c+'_n'].shift()>=20)
    x=x.loc[adjacent].dropna(subset=['delta_shape_isolation']+['delta_'+c for c in COLS]); diff=[]
    for c in COLS: diff.append({'variable':c,'n_pairs':len(x),'spearman_daily_changes':spearmanr(x.delta_shape_isolation,x['delta_'+c]).statistic})
    pd.DataFrame(diff).to_csv(OUT/'adjacent_day_changes.csv',index=False)
    # Report valid sampling coverage and missingness separately.
    pd.DataFrame([{'variable':c,'days_ge_20_hours':int((d[c+'_n']>=20).sum()),'days_24_hours':int((d[c+'_n']>=24).sum()),'total_complete_acoustic_days':len(d)} for c in COLS]).to_csv(OUT/'external_coverage.csv',index=False)
    r=pd.DataFrame(results); plot=r[r.coverage_hours==20]; fig,ax=plt.subplots(figsize=(7,4))
    y=np.arange(len(plot)); ax.errorbar(plot.standardized_coefficient,y,xerr=[plot.standardized_coefficient-plot.deployment_bootstrap_low,plot.deployment_bootstrap_high-plot.standardized_coefficient],fmt='o',capsize=4); ax.axvline(0,color='black'); ax.set_yticks(y,plot.variable); ax.set(xlabel='Joint standardized coefficient (deployment bootstrap 95% interval)',title='Within deployment-month associations'); fig.tight_layout(); fig.savefig(OUT/'adjusted_context.png',dpi=180); plt.close(fig)
    print(pd.DataFrame(results).to_string(index=False)); print(pd.DataFrame(diff).to_string(index=False))

if __name__=='__main__': main()
