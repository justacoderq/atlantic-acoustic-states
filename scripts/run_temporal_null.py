"""Circular-shift null within contiguous deployment-month segments.

This tests a temporal-alignment null; it is not a causal identification test.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.run_confounder_checks import COLS, fit

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results'/'extended_study'
def main():
    d=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date']); d['date']=pd.to_datetime(d.date,utc=True)
    w=pd.read_csv(ROOT/'Data Mining Project'/'weather_hourly.csv'); s=pd.read_csv(ROOT/'Data Mining Project'/'ships_hourly.csv')
    for x in (w,s): x['date']=pd.to_datetime(x.hour_utc,utc=True).dt.floor('D')
    for col,src,key in [('WSPD',w,'WSPD'),('WVHT_44098',w,'WVHT_44098'),('ship_minutes',s,'ship_minutes_mean')]: d[key+'_n']=d.date.map(src.groupby('date')[col].count())
    mask=np.logical_and.reduce([d[c+'_n']>=20 for c in COLS]); d=d.loc[mask].dropna(subset=COLS+['shape_isolation']).sort_values('date').copy()
    d['month']=d.date.dt.strftime('%Y-%m'); d['block']=d.deployment+'_'+d.month
    d['segment']=(d.date.diff().ne(pd.Timedelta(days=1))|d.block.ne(d.block.shift())).cumsum()
    d=d.groupby('segment').filter(lambda x:len(x)>=8).reset_index(drop=True); d['block']=d.segment.astype(str)
    observed=fit(d,COLS); groups=[g.index.to_numpy() for _,g in d.groupby('segment')]; rng=np.random.default_rng(20261201); null=[]
    for _ in range(999):
        q=d.copy(); y=q.shape_isolation.to_numpy(copy=True)
        for idx in groups: y[idx]=np.roll(y[idx],int(rng.integers(3,len(idx)-2)))
        q['shape_isolation']=y; null.append(fit(q,COLS))
    null=np.asarray(null); p=(1+(np.abs(null)>=np.abs(observed)).sum(axis=0))/(len(null)+1)
    result=pd.DataFrame({'variable':COLS,'n_days':len(d),'segments':len(groups),'observed_coefficient':observed,'shift_null_p_unadjusted':p,'null_2_5':np.percentile(null,2.5,axis=0),'null_97_5':np.percentile(null,97.5,axis=0)})
    result.to_csv(OUT/'temporal_shift_null.csv',index=False); print(result.to_string(index=False))
if __name__=='__main__': main()
