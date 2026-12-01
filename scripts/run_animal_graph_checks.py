"""Describe native-hour animal context and the existing mutual-neighbor graph."""
from pathlib import Path
import pandas as pd
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'extended_study'
def main():
    context=pd.read_csv(OUT/'daily_context.csv',parse_dates=['date'])
    context['date']=pd.to_datetime(context.date,utc=True)
    context['month_block']=context.date.dt.strftime('%Y-%m')
    animal=pd.read_csv(ROOT/'data'/'processed'/'animals_hourly.csv',parse_dates=['time'])
    animal['date']=pd.to_datetime(animal.time,utc=True).dt.floor('D')
    daily=animal.groupby(['animal','date']).agg(covered_hours=('presence','count'),presence_fraction=('presence','mean')).reset_index()
    daily=daily[daily.covered_hours>=20]
    rows=[]
    for species, group in daily.groupby('animal'):
        d=context[['date','shape_isolation','month_block']].merge(group,on='date').dropna()
        d=d.groupby('month_block').filter(lambda x:len(x)>=5 and x.presence_fraction.nunique()>1).copy()
        for v in ('shape_isolation','presence_fraction'): d[v+'_centered']=d[v]-d.groupby('month_block')[v].transform('mean')
        if len(d): rows.append({'species':species,'n_days':len(d),'month_blocks':d.month_block.nunique(),'within_month_spearman':spearmanr(d.shape_isolation_centered,d.presence_fraction_centered).statistic})
    pd.DataFrame(rows).to_csv(OUT/'hourly_animal_context.csv',index=False)
    components=pd.read_csv(ROOT/'results'/'distance_first'/'tables'/'mutual_knn_components.csv')
    sizes=components.groupby('mutual_knn_component').size().sort_values(ascending=False)
    pd.DataFrame([{'days':len(components),'components':len(sizes),'largest_component':sizes.iloc[0],'isolated_nodes':int((sizes==1).sum())}]).to_csv(OUT/'graph_summary.csv',index=False)
    print(pd.DataFrame(rows).to_string(index=False)); print('graph components',len(sizes),'largest',sizes.iloc[0],'singletons',(sizes==1).sum())
if __name__=='__main__': main()
