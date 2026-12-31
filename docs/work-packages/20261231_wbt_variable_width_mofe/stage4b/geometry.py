"""Audit actual D8 distances and save compact plan views for the six controls."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import rasterio
from run import x, profiles, digest

c=Path(os.environ['C'])
folder=x/'base/dem/wbt'
with rasterio.open(folder/'dem.tif') as ds:
    geo=(ds.crs,ds.transform,ds.shape)
    assert ds.res==(10,10)

def read(p):
    with rasterio.open(p) as ds:
        assert ds.shape==geo[-1]
        if p.suffix=='.ARC':
            assert max(abs(ds.transform.c-geo[1].c),abs(ds.transform.f-geo[1].f))<.5 and ds.res==(10,10)
        else:
            assert (ds.crs,ds.transform)==geo[:2],p
        return ds.read(1)

def audit():
    sub,d8,dist,net=[read(folder/(v+'.tif')) for v in ('subwta','flovec','discha','netw0')]
    for p in (c/'landuse/nlcd.tif',c/'soils/ssurgo.tif',c/'dem/topaz/SUBWTA.ARC'):
        read(p)
    mask=(sub>0)&np.isin(np.where(sub>0,sub,0)%10,[1,2,3])
    assert mask.sum()==sum(r['pixels'] for r in profiles if r['profile']=='g2')
    r,s=np.where(mask)
    steps=np.array([(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0)])
    k=np.log2(d8[r,s]).astype(int)
    assert np.all(2**k==d8[r,s])
    a,b=steps[k].T
    down=dist[r+a,s+b]
    assert np.all((net[r+a,s+b]>0)|mask[r+a,s+b])
    assert np.all(down<dist[r,s]) and np.isfinite(dist[r,s]).all()
    delta=dist[r,s]-down-10*np.hypot(a,b)
    err=float(abs(delta).max())
    assert err<1e-8,err
    maps={}
    rasters={a:read(x/a/'watershed/mofe.tif') for a in ['g2','rect']}
    for item in json.loads((x/'controls.json').read_bytes()):
        row,col=np.where(sub==item['t'])
        maps[item['hill']]=np.column_stack([col-col.min(),row-row.min(),*[m[row,col] for m in rasters.values()]]).astype(int).tolist()
    for item in profiles:
        if item['profile']=='g2':
            name='watershed/slope_files/hillslopes/hill_'+str(item['t'])+'.mofe.slp'
            assert digest(x/'network_profile'/name)==item['slp_sha']
            np.testing.assert_allclose(np.multiply(item['length'],item['width']),np.multiply(item['counts'],100),atol=1e-8)
    result=dict(pixels=int(mask.sum()),max_step_error=err,maximum=float(dist[mask].max()),maps=maps,
             binaries={k:digest(Path(os.environ[k])) for k in ('BOX','BIN','R')},
             hashes={k:digest(folder/(k+'.tif')) for k in ['dem','discha','netw0','subwta','fvslop','flovec','relief']})
    (x/'geometry.json').write_text(json.dumps(result,sort_keys=True))
    print(result['pixels'],err,result['maximum'])

if __name__=='__main__':
    audit()
