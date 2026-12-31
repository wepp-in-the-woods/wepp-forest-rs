"""Reduce the four WBT experiments and the archived TOPAZ run into standalone evidence."""
import json
from pathlib import Path
from statistics import median
import numpy as np
import pandas as pd
from analysis import (x,here,history,events,fit,daily_scores,flood_scores,days,reference,
                      focus,cases,ids,profiles,arms,selections,save,sha)
from acceptance import pilots,metrics

work=x/'analysis'
results=here/'results'
variants=cases+['prior']
annual_fields='P liquid ET surface lateral recharge seep base spill bed gauge routing hills_t outlet_t'.split()
stores='store capacity groundwater remaining depth swe'.split()
weekly='liquid surface lateral recharge base spill gauge hills_t outlet_t soil_return rock_return active remaining'.split()
keys='liquid surface lateral recharge base spill gauge hills_t outlet_t soil_return rock_return active remaining q'.split()


def compact(value):
    if isinstance(value,dict):
        return {str(k):compact(v) for k,v in value.items()}
    if isinstance(value,(list,np.ndarray,tuple)):
        return [compact(v) for v in value]
    if isinstance(value,(pd.Timestamp,np.datetime64)):
        return str(value)[:10]
    if isinstance(value,np.generic):
        return compact(value.item())
    if isinstance(value,float):
        return None if not np.isfinite(value) else float(f'{value:.9g}')
    return value


def data(case):
    source=reference/'T-daily.csv.gz' if case=='prior' else work/f'{case}-daily.csv.gz'
    d=pd.read_csv(source,parse_dates=['date'],index_col='date')
    assert d.index.equals(days)
    if case=='prior':
        np.testing.assert_allclose(history.obs,d.obs,equal_nan=True)
        for col in ['soil_return','rock_return','active']:
            d[col]=np.nan
    assert d.q.ge(0).all() and d.gauge.ge(0).all()
    assert (d.outlet_t>=0).all()
    assert d[annual_fields+stores].notna().all().all()
    return d


def evaluate(ds):
    flow,low,flood,annual,events_out,months=[],[],[],[],[],[]
    for tag,d in ds.items():
        scores,weeks=daily_scores(tag,d.q,history)
        for row in scores:
            if row['sample']=='all':
                row.update(low_week_mae=abs(weeks.sim-weeks.obs).mean(),summer_week=weeks.sim.mean(),
                           obs_week=weeks.obs.mean())
        flow.extend(scores)
        low.extend(weeks.to_dict('records'))
        f=fit(history,events,tag,d.q)
        for r in flood_scores(tag,f):
            # The R4 helper expresses observed and delivered depths on the TOPAZ area.
            # Here the gauge scores are always evaluated in observed/simulated volume.
            r.pop('observed_mm')
            r.pop('delivery_mm')
            flood.append(r)
        for date,e in f.iterrows():
            wk=d.loc[e['first']:e['last']]
            row=dict(model=tag,date=date,**{k:v for k,v in e.items() if k!='model'})
            row.update({k:wk[k].mean() if k in ['active','remaining'] else wk[k].sum(min_count=7) for k in weekly})
            row['opening']=d.at[e['first']-pd.Timedelta(days=1),'remaining']
            row['first_half']=wk.iloc[:3].surface.sum()
            row['post_surface']=wk.iloc[-3:].surface.sum()
            row['post_lateral']=wk.iloc[-3:].lateral.sum()
            row['post_soil_return']=wk.iloc[-3:].soil_return.sum(min_count=3)
            events_out.append(row)
        for year,g in d.loc['1982':].groupby(lambda t:t.year):
            annual.append(dict(model=tag,year=year,**g[annual_fields].sum().to_dict(),
                               **g[stores].mean().to_dict(),max_t=g.outlet_t.max(),
                               change_soil=g.store.iloc[-1]-d.at[g.index[0]-pd.Timedelta(days=1),'store']))
        sample=d[history.use]
        for m,g in sample.groupby(sample.index.month):
            months.append(dict(model=tag,month=m,n=len(g),obs=history.obs.loc[g.index].mean(),
                               **g[['q','surface','lateral','recharge','base','spill','remaining','store','swe']].mean().to_dict()))
    tables={k:pd.DataFrame(rows) for k,rows in [('scores',flow),('low_weeks',low),('floods',flood),('annual',annual),
                                               ('events',events_out),('monthly',months)]}
    for key,frame in tables.items():
        save(frame,results/f'{key}.csv')
    rain=tables['events']
    contrasts=[]
    for date,part in rain[rain.autumn].groupby('date'):
        a=part.set_index('model')
        for k in 'surface lateral recharge soil_return rock_return active opening post_surface post_lateral post_soil_return sim7 same sim3 mae sim_days'.split():
            lo=a.at['g210',k]-a.at['rect10',k]
            hi=a.at['g225',k]-a.at['rect25',k]
            contrasts.append(dict(date=date,metric=k,g2_minus_rect10=lo,g2_minus_rect25=hi,interaction=hi-lo))
    save(pd.DataFrame(contrasts),results/'interactions.csv')
    return {k:f.to_dict('records') for k,f in tables.items()}


def geometries():
    g=json.loads((x/'geometry.json').read_bytes())
    intro=[]
    for name in ('rect','g2'):
        p=[r for r in profiles if r['profile']==name]
        area=[sum(np.multiply(r['width'],r['length'])) for r in p]
        intro.append(dict(profile=name,hills=len(p),ofes=sum(r['ofes'] for r in p),area=sum(area),
                    heterogeneous=sum(len(set(r['soil']))>1 for r in p),
                    length=median(sum(r['length']) for r in p),min_length=min(sum(r['length']) for r in p),
                    max_length=max(sum(r['length']) for r in p),
                    rock_pct=100*sum(np.dot(r['rock'],np.multiply(r['width'],r['length'])) for r in p)/sum(area),
                    max_pct=100*max(abs(a/(100*r['pixels'])-1) for r,a in zip(p,area))))
    g.update(profiles=intro)
    return g


def local():
    tab=[]
    detail={}
    for case in cases+['equal10','equal25']:
        inv=pd.read_csv(work/f'{case}-inventory.csv')
        for i in ids:
            a=json.loads((work/f'{case}-{i}.json').read_bytes())
            n=inv.loc[inv.hill==i,'n'].item()
            assert len(a)==n*44 and n>0
            v=[{k:w[k] for k in ['ofe','area','length','width','soil','rock']} for w in a[:n]]
            fields='lin lat net runon entry out soil_return rock_return opening'.split()
            detail[f'{case}-{i}']=dict(planes=v,columns=fields,
                values=[[r[k] for k in fields] for r in a],cells=[r['cells'] for r in a])
        tab.append(inv)
    complete=pd.concat(tab,ignore_index=True)
    assert len(complete)==3372
    rows=[]
    for i in range(1,841):
        p=arms['g2',i]
        r=arms['rect',i]
        assert all(p[k]==r[k] for k in ['hill','t','land','pixels','source','overlap'])
        ratio=p['width'][-1]*sum(p['length'])/(p['pixels']*100)
        info=dict(hill=i,head=p['t']%10==1,lat=p['lat'],lon=p['lon'],pixels=p['pixels'],
                  receiver_ratio=ratio,climate=p['source'],overlap=p['overlap'],land=p['land'],
                  g2_length=sum(p['length']),rect_length=sum(r['length']),slope=p['slope'])
        rows.append(info)
    geo=pd.DataFrame(rows)
    complete=complete.merge(geo,on='hill',validate='many_to_one')
    save(complete,results/'hills.csv')
    # Preserve continuous geometry in the data. Classes below are descriptive.
    groups=[]
    for name in cases:
        trial=complete[complete.case==name].set_index('hill')
        for role,unit in [('head',trial[trial['head']]),('side',trial[~trial['head']])]:
            for title,mask in [('lower',unit.receiver_ratio<1-1e-10),('upper',unit.receiver_ratio>1+1e-10),
                               ('same',abs(unit.receiver_ratio-1)<=1e-10)]:
                u=unit[mask]
                if u.empty: continue
                row=dict(model=name,role=role,toe=title,n=len(u),area=u.area.sum(),toe_area=u.toe.sum(),
                         loading=1000*u.volume.sum()/u.toe.sum(),open_space=np.average(u.open_space,weights=u.toe),
                         ret=np.average(u.ret,weights=u.toe),toe_days=np.average(u.toe_days,weights=u.toe),
                         surface=np.average(u.surface,weights=u.area),lateral=np.average(u.lateral,weights=u.area),
                         hill_return=np.average(u.hill_return,weights=u.area))
                groups.append(row)
    save(pd.DataFrame(groups),results/'groups.csv')
    records=complete[complete.hill.isin(ids)].to_dict('records')
    return dict(details=detail,selections=selections,hills=records,groups=groups),complete


def verify(inventory):
    stats=[]
    records=[]
    for tag in cases:
        book=pd.read_csv(work/f'{tag}-audit.csv').iloc[0].to_dict()
        probe=inventory[inventory.case==tag]
        stats.append(dict(model=tag,**book,**probe.filter(regex='_resid$').max().to_dict()))
        wall,usr,sys,rss=metrics(x/'network'/tag)
        records.append(dict(model=tag,wall=probe.wall.sum(),cpu=probe.cpu.sum(),peak=probe.peak.max(),
                            median=probe.cpu.median(),p95=probe.cpu.quantile(.95),max_s=probe.cpu.max(),
                            wet=int(probe.loc[probe.cpu.idxmax(),'hill']),routing_s=wall,routing_cpu=usr+sys,routing_mib=rss/1024))
    save(pd.DataFrame(stats),results/'audits.csv')
    save(pd.DataFrame(records),results/'performance.csv')
    retries=pd.read_csv(work/'retries.csv')
    save(retries,results/'retries.csv')
    ledger=pd.read_csv(work/'manifest.csv')
    save(ledger,results/'manifest.csv')
    return dict(audits=stats,performance=records,pilot=pilots(),retries=retries.to_dict('records'))


def run():
    results.mkdir(exist_ok=True)
    ds={a:data(a) for a in variants}
    tables=evaluate(ds)
    changes=pd.concat([pd.read_csv(work/f'{m}-exchange.csv') for m in cases],ignore_index=True)
    assert len(changes)==23*4*3
    save(changes,results/'exchange.csv')
    tables['exchanges']=changes.to_dict('records')
    here_local,inventory=local()
    proofs=verify(inventory)
    panels={}
    for stamp in events.index:
        dates=pd.date_range(stamp-pd.Timedelta(days=14),periods=22)
        panel=dict(date=[str(t)[:10] for t in dates],obs=history.obs.loc[dates].tolist(),
                   estimated=history.estimated.loc[dates].tolist())
        for model,d in ds.items():
            panel[model]=d.loc[dates,keys if stamp in events[events.autumn].index else ['q']].to_dict('list')
        panels[str(stamp)[:10]]=panel
    full=pd.DataFrame(dict(obs=history.obs,estimated=history.estimated,use=history.use,**{k:v.q for k,v in ds.items()}))
    save(full.rename_axis('date').reset_index(),results/'gauge.csv')
    provenance=dict(benchmark=sha(reference/'T-daily.csv.gz'),observer=sha(x/'src/target/release/wepp-forest-rs'),
                    inputs=sha(x/'inputs.json'),profiles=sha(x/'profiles.json'))
    report=compact(dict(notes=json.loads((here/'findings.json').read_bytes()),focus=focus,panels=panels,geo=geometries(),provenance=provenance,
                   **tables,**here_local,**proofs))
    (here/'data.json').write_text(json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False))
    print(pd.DataFrame(tables['floods']).query("group=='autumn'").to_string(index=False))

if __name__=='__main__':
    run()
