"""Identify failed original hills, check matched changes and bind each accepted run."""
import json
import os
from pathlib import Path
import re

import pandas as pd
import pyarrow.parquet as pq
from paired import affected,group,lookup,cases,selected
from locations import location
from run import x,digest
import numpy as np
import sys
import runpy
def read_wire():
    # GW5 reads the fixture root as its first CLI argument on import.
    old=sys.argv
    try:
        sys.argv=['verify.py',str(x)]
        return runpy.run_path(str(Path(__file__).resolve().parents[2]/'20261228_groundwater/gw5/verify.py'))['records']
    finally:
        sys.argv=old

def compare_pass(a,b,i):
    records=read_wire()
    def water(folder):
        data=(folder/'output'/f'H{i}.hbp').read_bytes()
        for day,event,gw,_ in records(data,i,False):
            metadata=None
            if day[2]==2:
                # Duration, water scalars through the peak, 24 hourly
                # volumes and the water column in 144 six-field rows.
                assert len(event)==580+144*48
                hourly=event[184:380]
                intervals=np.frombuffer(event,dtype='<f8',offset=580).reshape(144,6)
                metadata=event[8:24]
                event=event[:8]+event[24:80]+hourly+intervals[:,0].tobytes()
            yield day,event,gw,metadata
    count=diagnostics=0
    for left,right in zip(water(a),water(b),strict=True):
        assert left[:3]==right[:3],(a,b,left[0])
        diagnostics+=left[3]!=right[3]
        count+=1
    assert count==24*366
    return diagnostics


def metrics(folder):
    return list(map(float,(folder/'time').read_text().splitlines()[-1].split(',')))


def evidence():
    failures=sorted(affected())
    byhill={i for c,i in failures}
    rows=[]
    pairs=[]
    for i in range(1,841):
        for case in group(i):
            d=location(case,i)
            ref=x/case/str(i)
            p=lookup[('g2' if case.startswith('equal') else case[:-2],i)]
            name=f'p{i}.soil.yaml'
            assert digest(ref/name)==p['soil_sha_'+case[-2:]]
            assert digest(d/f'p{i}.man')==p['man_sha']
            if not case.startswith('equal'):
                assert digest(d/f'p{i}.slp')==p['slp_sha']
            assert digest(d/f'output/H{i}.hbp')==(d/'ok').read_text().strip()
            assert (ref/'ok').exists() or (case,i) in failures
            assert (d!=ref)==(i in byhill)
            if i in byhill:
                flag=(case,i) in failures
                v=x/'shear'/case/str(i) if flag else ref
                assert (v/'ok').exists()
                for alt in (d,v):
                    doc=json.loads((ref/name).read_bytes())
                    if alt!=ref:
                        for o in doc['ofes']:
                            o['specialization']['critical_shear_pa']=3.5
                            if alt==d:
                                o['specialization']['rill_erodibility_s_m']=2e-5
                    assert json.loads((alt/name).read_bytes())==doc
                    assert all(digest(ref/k)==digest(alt/k) for k in ['run.toml','pmetpara.txt','frost.txt',f'p{i}.man',f'p{i}.cli',f'p{i}.slp'])
                a,b=[q/'output/interchange' for q in (d,v)]
                assert digest(a/'H.wat.parquet')==digest(b/'H.wat.parquet')
                soil1,soil2=[pq.read_table(t/'H.soil.parquet') for t in (a,b)]
                changed=[key for key in soil1.column_names if not soil1[key].equals(soil2[key])]
                assert changed==([] if flag else ['Tauc']),changed
                peaks=[pq.read_table(t/'H.peak.parquet').to_pandas() for t in (a,b)]
                delta=(peaks[0].peak_5min_m3_s-peaks[1].peak_5min_m3_s).abs().fillna(0)
                assert peaks[0].peak_5min_m3_s.isna().equals(peaks[1].peak_5min_m3_s.isna())
                if flag:
                    assert digest(a/'H.peak.parquet')==digest(b/'H.peak.parquet')
                metadata_days=compare_pass(d,v,i)
                first,second=[pq.read_table(t/f'H{i}.recharge.parquet') for t in (a,b)]
                assert len(first)==len(second)==8766
                for key in first.column_names:
                    if key not in ('sediment_kg','class_kg'):
                        assert first[key].equals(second[key])
                info=''
                if flag:
                    msg=(ref/'log').read_text().splitlines()
                    info=next(line for line in msg if '[simulation]' in line)
                    assert 'Wave-1' in info
                    lines=lambda home:[s for s in (home/'log').read_text().splitlines() if s.startswith('G ')]
                    earlier=lines(ref)
                    assert earlier==lines(d)[:len(earlier)]
                pairs.append(dict(metadata_days=metadata_days,hill=i,model=case,check='shear' if flag else 'original',error=info,
                                  water=digest(a/'H.wat.parquet'),reporting_peak_days=int((delta>0).sum()),
                                  reporting_peak_max_m3_s=delta.max(),sed_t=sum(first['sediment_kg'].to_numpy())/1000,
                                  alternative_t=sum(second['sediment_kg'].to_numpy())/1000))
            rows.append(dict(case=case,hill=i,wbt=p['t'],changed=i in byhill,soil=digest(d/name),slope=digest(d/f'p{i}.slp'),
                             pass_sha=(d/'ok').read_text().strip(),recharge=digest(d/f'output/interchange/H{i}.recharge.parquet')))
    assert len(rows)==3372
    return rows,pairs

def pilots():
    timings={}
    for a in ('g210','rect10'):
        base=x/'verify'/a
        mirror=x/f'probe-{a}'
        def outputs(d):
            return {str(p.relative_to(d)):digest(p) for p in (d/'output').rglob('*') if p.is_file()}
        original=outputs(base)
        assert original and original==outputs(mirror)
        timings[a]=metrics(base)
    return timings

if __name__=='__main__':
    print('baseline',pilots())
    rows,pairs=evidence()
    print('accepted',len(rows),'matched sediment contrasts',len(pairs))
    dest=x/'analysis'
    dest.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(dest/'manifest.csv',index=False)
    pd.DataFrame(pairs).to_csv(dest/'retries.csv',index=False)
