"""Check daily animal associations excluding documented product quality gaps."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from scripts.audit_animals import parse_gaps

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'extended_study'

def main():
    audit=pd.read_csv(ROOT/'results'/'tables'/'animal_audit_files.csv').fillna({'quality_comment':''})
    context=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date'])
    context['date']=pd.to_datetime(context.date,utc=True)
    animals=pd.read_csv(ROOT/'data'/'processed'/'animals_daily.csv',parse_dates=['date'])
    animals['date']=pd.to_datetime(animals.date,utc=True)
    animals=animals[animals.keep_day.astype(str).str.lower().eq('true')]
    merged=animals.merge(context[['date','deployment','shape_isolation']],on='date')
    rows=[]; rng=np.random.default_rng(20261201)
    for species, data in merged.groupby('animal'):
        d=data.copy(); d['quality_gap']=False
        for row in audit[audit.species==species].itertuples():
            for start,end in parse_gaps(row.quality_comment):
                d.loc[(d.deployment==row.deployment)&(d.date<end)&(d.date+pd.Timedelta(days=1)>start),'quality_gap']=True
        for exclusion in (False,True):
            q=d[~d.quality_gap].copy() if exclusion else d.copy()
            q['block']=q.deployment+'_'+q.date.dt.strftime('%Y-%m')
            q=q.groupby('block').filter(lambda g:len(g)>=5 and g.presence.nunique()==2).copy()
            for c in ('shape_isolation','presence'): q[c+'_centered']=q[c]-q.groupby('block')[c].transform('mean')
            rho=spearmanr(q.shape_isolation_centered,q.presence_centered).statistic
            deps=q.deployment.unique(); boot=[]
            if len(deps)>1:
                for _ in range(300):
                    sample=pd.concat([q[q.deployment==dep] for dep in rng.choice(deps,len(deps),replace=True)])
                    boot.append(spearmanr(sample.shape_isolation_centered,sample.presence_centered).statistic)
            rows.append({'species':species,'exclude_documented_gap_days':exclusion,'n_days':len(q),'deployments':len(deps),'gap_days_in_sample':int(q.quality_gap.sum()),'rho':rho,'bootstrap_low':np.nanpercentile(boot,2.5) if boot else np.nan,'bootstrap_high':np.nanpercentile(boot,97.5) if boot else np.nan})
    result=pd.DataFrame(rows); result.to_csv(OUT/'animal_quality_sensitivity.csv',index=False); print(result.to_string(index=False))
if __name__=='__main__': main()
