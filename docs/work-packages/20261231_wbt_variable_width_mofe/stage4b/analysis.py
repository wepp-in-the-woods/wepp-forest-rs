"""Aggregate accepted transfers once per hill and pair gauge-centered weeks by calendar date."""
from locations import location
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

here=Path(__file__).resolve().parent
work=here.parents[1]
rock=work/'20261229_rock_outcrop'
sys.path.insert(0,str(work/'20261228_groundwater/gw8'))
from evaluate import stores,source_budget,audit,sha
sys.path.insert(0,str(rock/'r4'))
from observations import observations,fit,daily_scores,flood_scores

x=Path(os.environ['X'])
reference=Path(os.environ['H'])
history,events=observations()
days=history.index
cases=['rect10','g210','rect25','g225']
selections=json.loads((x/'controls.json').read_text())
profiles=json.loads((x/'profiles.json').read_text())
arms={(r['profile'],r['hill']):r for r in profiles}
ids=[r['hill'] for r in selections]
focus=['1994-10-27','1999-11-25']
autumn=events[events.autumn]
centers=days.get_indexer(autumn.index)
windex=centers[:,None]+np.arange(-3,4)
fall=(days.dayofyear>=240)&(days.dayofyear<=350)
autumn_days=days[fall]
weeks=autumn_days.get_indexer(days[windex.ravel()]).reshape(-1,7)
assert weeks.min()>=7
fields={'P':'P','RM':'liquid','Ep':'plant','Es':'soil_evap','Er':'interception_evap',
        'SoilWaterTotal':'store','Snow-Water':'swe','frozwt':'ice','ProfileDepth':'depth',
        'ProfilePorosityCap':'capacity','ProfileFCStore':'fc','ProfileWPStore':'wp',
        'InterceptionStorage':'interception'}
trace_cols='G year j ofe area ret first runon lin lat net entry out opening layers'.split()


def save(frame,path):
    frame.to_csv(path,index=False,float_format='%.12g',
                 compression={'method':'gzip','mtime':0} if str(path).endswith('.gz') else None)


def ledger(wd,n,outlet):
    with TemporaryDirectory() as t:
        root=Path(t)
        (root/'runs').symlink_to((wd/'runs').resolve())
        (root/'out').symlink_to((wd/'routed').resolve())
        sed,stats=audit(root,wd.name,n,outlet,'2003-12-31',sha(wd/'routed/interchange/chanwb.parquet'))
    gw,_,totals=stores(wd/'routed',n,.8)
    assert sed.index.equals(days) and (gw.index==days).all()
    gw.index=days
    np.testing.assert_allclose(gw.sediment_kg,sed.outlet_kg,rtol=1e-12,atol=1e-10)
    stats.update(totals)
    stats.update(source_budget(wd/'stderr',sed))
    assert not gw.mass_without_water.any()
    return gw,sed,stats


def trace(folder,n,area):
    logs=(folder/'log').read_text()
    bounds=re.findall(r'balance=(\w+) days=8766 .*?max_signed_m3=(\S+) bound_m3=(\S+)',logs)
    assert len(bounds)==5 and all(abs(float(v))<=float(b) for _,v,b in bounds)
    from io import StringIO
    frame=pd.read_csv(StringIO('\n'.join(l for l in logs.splitlines() if l.startswith('G '))),
                      sep=' ',names=trace_cols,header=None,float_precision='round_trip')
    assert len(frame)==len(autumn_days)*n
    a={k:frame[k].to_numpy().reshape(-1,n) for k in trace_cols[1:]}
    assert (a['year']==autumn_days.year.to_numpy()[:,None]).all()
    assert (a['j']==autumn_days.dayofyear.to_numpy()[:,None]).all()
    assert (a['ofe']==np.arange(1,n+1)).all()
    np.testing.assert_allclose(a['area'],np.broadcast_to(area,a['area'].shape),rtol=3e-7)
    assert (a['ret']>=0).all()
    return a,dict((k,abs(float(v))) for k,v,_ in bounds)


def individual(case,i,folder,save_detail=False):
    p=arms['rect' if case.startswith('rect') else 'g2',i]
    n=p['ofes']
    out=folder/'output/interchange'
    wt=pq.read_table(out/'H.wat.parquet',columns=['year','julian','Area','ofe_id',*fields],use_threads=False)
    w={k:wt[k].to_numpy().reshape(-1,n) for k in wt.column_names}
    assert (w['year']==days.year.to_numpy()[:,None]).all()
    assert (w['julian']==days.dayofyear.to_numpy()[:,None]).all()
    assert (w['ofe_id']==np.arange(1,n+1)).all()
    area=w['Area'][0]
    assert (area>0).all() and (w['Area']==area).all()
    if not case.startswith('equal'):
        np.testing.assert_allclose(area,np.multiply(p['length'],p['width']),rtol=3e-7)
    a,balance=trace(folder,n,area)
    tab=pq.read_table(out/f'H{i}.recharge.parquet',columns=['date','surface_m3','lateral_m3','bottom_drainage_m3','sediment_kg'],use_threads=False)
    assert (tab['date'].to_numpy()==days.to_numpy(dtype='datetime64[D]')).all()
    row={v:(w[k]*area).sum(axis=1) for k,v in fields.items()}
    for label,k in zip(['surface','lateral','recharge','hills_t'],tab.column_names[1:]):
        row[label]=tab[k].to_numpy()*(.001 if label=='hills_t' else 1000)
    for k,d in [('out','surface'),('lat','lateral')]:
        np.testing.assert_allclose(a[k][:,-1]*1000,row[d][fall],atol=.001,rtol=2e-6)
    np.testing.assert_allclose(a['lat'][:,:-1],a['lin'][:,1:],atol=1e-8,rtol=1e-7)
    # The solver posts rock liquid and mineral soil excess together.
    # Each hourly posting is rounded once to f32 depth. The weighted sum
    # incurs at most one relative f32 rounding plus f64 arithmetic.
    frac=1.-np.asarray(p['rock'])
    rock=a['net'].clip(min=0)*(1-frac)
    raw=a['ret']-rock
    tol=np.finfo(np.float32).eps*(a['ret']+a['net'].clip(min=0))
    minimum=a['area']*frac*1e-6  # soil.rs surface_return threshold in metres
    assert np.all(2*tol<minimum)
    assert np.all((abs(raw)<=tol)|(raw>=minimum-tol)), (case,i,raw.min())
    a['soil_return']=np.where(raw>tol,raw,0.)
    a['rock_return']=rock
    if save_detail:
        frames=[]
        for date in focus:
            day=pd.Timestamp(date)
            for offset in range(-14,8):
                when=day+pd.Timedelta(days=offset)
                j=autumn_days.get_loc(when)
                for k in range(n):
                    cells=[[float(s) for s in pair.split('/')] for pair in a['layers'][j,k].split(',')]
                    frames.append(dict(event=date,delta=offset,ofe=k+1,area=area[k],
                        width=area[k]/p['length'][k],length=p['length'][k],rock=p['rock'][k],soil=p['soil'][k],
                        cells=cells,**{field:float(a[field][j,k]) for field in trace_cols[5:-1]+['rock_return','soil_return']}))
        (x/'analysis'/f'{case}-{i}.json').write_text(json.dumps(frames,default=float))
    for key,val in [('return_mm',a['ret'].sum(axis=1)*1000),
                    ('active',(a['soil_return']>0)@area*100),
                    ('rock_return',rock.sum(axis=1)*1000),
                    ('soil_return',a['soil_return'].sum(axis=1)*1000),('toe_return',a['soil_return'][:,-1]*1000),
                    ('toe_in',a['lin'][:,-1]*1000),('toe_active',(a['soil_return'][:,-1]>0)*area[-1]*100)]:
        row[key]=np.zeros(len(days))
        row[key][fall]=val
    tail=np.sum(a['lin'][weeks,-1],axis=1)
    toe=np.sum(a['soil_return'][weeks,-1],axis=1)
    start=w['ProfilePorosityCap'][centers-4]-w['SoilWaterTotal'][centers-4]
    wm=lambda key:row[key][windex].sum(axis=1)/area.sum()
    record=dict(case=case,hill=i,wbt=p['t'],area=area.sum(),toe=area[-1],n=n,
                volume=tail.mean(),loading=1000*tail.mean()/area[-1],ret=1000*toe.mean()/area[-1],
                toe_days=(a['soil_return'][weeks,-1]>0).sum(axis=1).mean(),surface=wm('surface').mean(),
                lateral=wm('lateral').mean(),hill_return=wm('soil_return').mean(),rock=wm('rock_return').mean(),
                capacity=w['ProfilePorosityCap'][0,-1],mean_depth=np.average(w['ProfileDepth'][0],weights=area),
                antecedent=wm('liquid').mean(),net_in=a['net'][weeks,-1].sum(axis=1).mean()*1000/area[-1],
                soil_export=wm('hills_t').mean()*area.sum(),
                runon=a['runon'][weeks,-1].sum(axis=1).mean()*1000/area[-1],
                prior_toe_days=(a['soil_return'][weeks-7,-1]>0).sum(axis=1).mean(),open_space=start[:,-1].mean(),
                upper_space=np.mean(start[:,0]),release_weeks=int(sum(toe>0)),
                **{k+'_resid':v for k,v in balance.items()})
    if (folder/'time').exists():
        wall,user,kern,rss=map(float,(folder/'time').read_text().strip().split(','))
        record.update(wall=wall,cpu=user+kern,peak=rss/1024)
    return pd.DataFrame(row,index=days),record


def aggregate(case):
    result=None
    inventory=[]
    for i in range(1,841):
        folder=location(case,i)
        assert (folder/'ok').is_file()
        tab,metrics=individual(case,i,folder,i in ids)
        inventory.append(metrics)
        result=tab if result is None else result+tab
    denominator=sum(r['area'] for r in inventory)
    save(pd.DataFrame(inventory),x/'analysis'/f'{case}-inventory.csv')
    for k in result:
        if k!='hills_t':
            result[k]/=denominator
    result.loc[~fall,['return_mm','rock_return','soil_return','active','toe_return','toe_in','toe_active']]=np.nan
    result['ET']=result.plant+result.soil_evap+result.interception_evap
    result['remaining']=result.capacity-result.store
    save(result.rename_axis('date').reset_index(),x/'analysis'/f'{case}-hills.csv.gz')


def network(case):
    wd=x/'network'/case
    gw,sed,checks=ledger(wd,364,1204)
    h=pd.read_csv(x/'analysis'/f'{case}-hills.csv.gz',parse_dates=['date'],index_col='date')
    assert h.index.equals(days)
    area=gw.basin_area_m2.iloc[0]
    wat_area=pd.read_csv(x/'analysis'/f'{case}-inventory.csv').area.sum()
    np.testing.assert_allclose(area,wat_area,rtol=np.finfo(np.float32).eps)
    checks['wat_area_m2']=wat_area
    checks['pass_area_difference_m2']=area-wat_area
    # Compare in volume at the boundary. Report every basin depth on the same WAT area.
    mm=1000/wat_area
    np.testing.assert_allclose(h.recharge*wat_area/1000,gw.hill_recharge_m3,rtol=1e-11,atol=1e-9)
    np.testing.assert_allclose(h.hills_t,sed.hills_kg/1000,atol=1e-8)
    for k,j in dict(base='spring',spill='spill_admitted',seep='deep_seepage',bed='channel_recharge',gauge='gauge').items():
        h[k]=gw[j+'_m3']*mm
    h['groundwater']=(gw.closing_shallow_m3+gw.closing_spill_m3)*mm
    h['routing']=h.gauge-h.surface-h.lateral-h.base-h.spill
    h['outlet_t']=sed.outlet_kg/1000
    h['q']=gw.gauge_m3/86400
    h['peak']=gw.gauge_peak_m3_s
    np.testing.assert_allclose(h.groundwater.diff().fillna(h.groundwater),
                               h.recharge+h.bed-h.base-h.seep-h.spill,atol=1e-9)
    checks.update(area=area,max_water_m3=gw.basin_residual_m3.abs().max(),sum_water_m3=gw.basin_residual_m3.sum())
    save(pd.DataFrame([checks]),x/'analysis'/f'{case}-audit.csv')
    save(h.rename_axis('date').reset_index(),x/'analysis'/f'{case}-daily.csv.gz')


if __name__=='__main__':
    (x/'analysis').mkdir(exist_ok=True)
    if sys.argv[1]=='sample':
        for a in ['rect10','g210']:
            print(individual(a,1,x/('probe-'+a),True)[1])
        print(ledger(x/'pilot/g210',1,2)[2])
    if sys.argv[1]=='equal':
        for a in ['equal10','equal25']:
            records=[individual(a,i,location(a,i),True)[1] for i in ids]
            save(pd.DataFrame(records),x/'analysis'/f'{a}-inventory.csv')
    if sys.argv[1]=='hills':
        for a in sys.argv[2:]:
            aggregate(a)
    if sys.argv[1]=='route':
        for a in sys.argv[2:]:
            network(a)
