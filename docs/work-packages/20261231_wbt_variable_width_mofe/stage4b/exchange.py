"""Separate net liquid, gross intake, mineral return and the surface storage term."""
from analysis import (np,pd,cases,x,arms,fall,days,trace,location,save,autumn,autumn_days)
import sys

def exchange(tag):
    folder=x/'analysis'
    stock=pd.read_csv(folder/f'{tag}-inventory.csv',index_col='hill')
    d=pd.read_csv(folder/f'{tag}-hills.csv.gz',index_col='date',parse_dates=['date']).loc[autumn_days]
    basin=stock.area.sum()
    totals={f:np.zeros(len(d)) for f in ('net','entry','out','rock','open')}
    for i in range(1,841):
        p=arms[tag[:-2],i]
        area=np.multiply(p['length'],p['width'])
        a,_=trace(location(tag,i),len(area),area)
        totals['net']+=a['net'].sum(axis=1)
        totals['entry']+=a['entry'].sum(axis=1)
        totals['out']+=a['out'][:,-1]
        totals['rock']+=a['net']@np.asarray(p['rock'])
        totals['open']+=a['opening'].sum(axis=1)
    v=pd.DataFrame(totals,index=autumn_days)*1000/basin
    np.testing.assert_allclose(v.rock,d.rock_return,atol=1e-8)
    np.testing.assert_allclose(v.out,d.surface,atol=1e-6,rtol=1e-6)
    v['soil_in']=v.entry-v.rock
    v['soil_back']=d.soil_return
    v['surface_change']=v.net-v.entry+d.return_mm-v.out
    v['pore_at_open']=d.capacity-v.open
    assert v.soil_in.min()>-1e-7
    rows=[]
    for date,e in autumn.iterrows():
        for part,offsets in [('before',(-14,-4)),('week',(-3,3)),('after',(4,7))]:
            ix=pd.date_range(date+pd.Timedelta(days=offsets[0]),date+pd.Timedelta(days=offsets[1]))
            sample=v.loc[ix]
            group=d.loc[ix]
            rec=dict(model=tag,date=date,window=part,opening_free=sample.pore_at_open.iloc[0],
                     closing_free=group.remaining.iloc[-1],active=group.active.mean(),
                     lateral=group.lateral.sum(),ET=group.ET.sum(),recharge=group.recharge.sum(),
                     **sample[['net','rock','soil_in','soil_back','surface_change','out']].sum().to_dict())
            rows.append(rec)
    save(pd.DataFrame(rows),folder/f'{tag}-exchange.csv')

if __name__=='__main__':
    for tag in sys.argv[1:]:
        exchange(tag)
