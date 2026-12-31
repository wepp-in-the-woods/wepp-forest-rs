"""Stage new hills. Never modify the DEM, old MAP controls or the archived runs."""
import collections
import copy
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil

import numpy as np
import pyarrow.parquet as pq
import rasterio

x,m,c = [Path(os.environ[k]) for k in ('X','M','C')]
survey=Path('/workdir/scratch/r12.c8efe272/units.json')
lookup=Path('/workdir/scratch/r11.a33d709e/candidate/wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv')
units=json.loads(survey.read_bytes())['records']
table={(v['luse'],v['stext']):v for v in csv.DictReader(lookup.open())}
old=m/'C'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    with rasterio.open(p) as f:
        assert f.shape==(1987,2043)
        r=f.read(1)
        return np.where(np.isfinite(r),r,0).clip(-2147483648,2147483647).astype('int64')

def management(code,n):
    # Management is hill-wide in both treatments. Reproduce the rotation for this count.
    i={1:1,2:4,3:2,4:8,5:7}[n]
    if code==90:
        i={1:257,2:296}[n]
    text=(old/str(i)/f'p{i}.man').read_text()
    if code==43:
        mixed=(old/'246/p246.man').read_text().splitlines(True)
        lines=text.splitlines(True)
        for tag,width in [('# ncrop',12),('# nini',13)]:
            start=next(j for j,t in enumerate(lines) if tag in t)+1
            idx=next(j for j,t in enumerate(mixed) if tag in t)+1
            for j in range(n):
                a=start+j*width
                lines[a:a+width]=mixed[idx:idx+width]
                if j:
                    lines[a]=f'OFE{j+1}_'+lines[a]
        text=''.join(lines).replace('   0 \t# Harvesting','   286 \t# Harvesting')
        if n==1:
            assert text==''.join(mixed)
    return text

def modal(seq):
    freq=collections.Counter(seq)
    return int(min(freq,key=lambda k:(-freq[k],k)))

def planes(codes,use):
    hist={str(k):int(v)*100 for k,v in collections.Counter(codes).items()}
    key=min(hist,key=lambda k:(-hist[k]*(100-units[k]['rock_pct']),int(k)))
    mineral=copy.deepcopy(units[key]['mineral'])
    mineral['bottom_boundary']['conductivity_mm_h']=0.059167984260658064
    mineral['initial_saturation_fraction']=0.75
    texture=textures[key]
    entry=table[use,texture]
    spec=dict(land_use=use,lookup=use,texture=texture)
    for src,dst in zip(('ki','kr','shcrit','avke'),('interrill_erodibility_kg_s_m4','rill_erodibility_s_m','critical_shear_pa','surface_ksat_mm_h')):
        spec[dst]=float(entry[src])
    rock=sum(v*units[k]['rock_pct']/100 for k,v in hist.items())/sum(hist.values())
    return dict(source_key=key,mineral=mineral,specialization=spec,rock_area_fraction=rock)

textures={}
for f in sorted(old.glob('*/*.soil.yaml')):
    for o in json.loads(f.read_bytes())['ofes']:
        k=o['source_key']
        textures[k]=o['specialization']['texture']
        trial=planes([int(k)],o['specialization']['land_use'])
        assert trial['mineral']==o['mineral'] and (f.parent.name=='24' or trial['specialization']==o['specialization']),(f,k)
source=x/'base/dem/wbt/subwta.tif'
orig=c/'dem/topaz/SUBWTA.ARC'
ss=c/'soils/ssurgo.tif'
lc=c/'landuse/nlcd.tif'
ids=read(source)
labels={a:read(x/a/'watershed/mofe.tif') for a in ['rect','g2']}
prev=read(orig)
land=read(lc)
soil=read(ss)
translator={int(v['topaz_id']):int(v['wepp_id']) for v in pq.read_table(c/'watershed/hillslopes.parquet').to_pylist()}
centers={int(v['topaz_id']):(v['centroid_py'],v['centroid_px']) for v in pq.read_table(c/'watershed/hillslopes.parquet').to_pylist()}
meta={a:{r['topaz_id']:r for r in pq.read_table(x/a/'watershed/hillslopes.parquet').to_pylist()} for a in labels}
assert meta['g2'].keys()==meta['rect'].keys()
ys,xs=np.nonzero((ids>0)&(ids%10!=4))
index=np.argsort(ids[ys,xs],kind='stable')
groups=np.split(index,np.flatnonzero(np.diff(ids[ys[index],xs[index]]))+1)
assert len(groups)==840
records=[]
template=(old/'1/run.toml').read_text()
inputs={p.name:sha(p) for p in [source,orig,ss,lc,survey,lookup]}
for i,idx in enumerate(groups,1):
    y,xp=ys[idx],xs[idx]
    t=int(ids[y[0],xp[0]])
    cover=modal(land[y,xp])
    use={42:'forest',43:'mixed forest',90:'short grass'}[cover]
    overlap=collections.Counter(int(k) for k in prev[y,xp] if k in translator)
    ref=min(overlap,key=lambda k:(-overlap[k],k)) if overlap else min(centers,key=lambda k:((centers[k][0]-y.mean())**2+(centers[k][1]-xp.mean())**2,k))
    climate=translator[ref]
    cli=old/str(climate)/f'p{climate}.cli'
    if cli.name not in inputs:
        inputs[cli.name]=sha(cli)
    for a in labels:
        n=meta[a][t]['ofe_count']
        lab=labels[a][y,xp]
        assert set(lab)==set(range(1,n+1))
        slp=x/a/f'watershed/slope_files/hillslopes/hill_{t}.mofe.slp'
        lines=slp.read_text().splitlines()
        assert int(lines[1])==n
        w=[float(s.split()[1]) for s in lines[2::3]]
        lengths=[float(s.split()[1]) for s in lines[3::3]]
        elements=[planes(soil[y[lab==j],xp[lab==j]],use) for j in range(1,n+1)]
        man=management(cover,n)
        rec=dict(hill=i,t=t,profile=a,ofes=n,land=cover,pixels=len(idx),source=climate,overlap=overlap[ref],
                 width=w,length=lengths,soil=[o['source_key'] for o in elements],rock=[o['rock_area_fraction'] for o in elements],
                 slope=meta[a][t]['slope_scalar'],counts=[int(sum(lab==j)) for j in range(1,n+1)],
                 lat=meta[a][t]['centroid_lat'],lon=meta[a][t]['centroid_lon'],slp_sha=sha(slp),man_sha=hashlib.sha256(man.encode()).hexdigest())
        records.append(rec)
        for ratio in (10,25):
            dest=x/(a+str(ratio))/str(i)
            dest.mkdir(exist_ok=True,parents=True)
            name=f'p{i}'
            for filename,src in [(name+'.cli',cli),('pmetpara.txt',old/'1/pmetpara.txt'),('frost.txt',old/'1/frost.txt')]:
                if not (dest/filename).exists():
                    (dest/filename).symlink_to(src)
            (dest/(name+'.man')).write_text(man)
            shutil.copyfile(slp,dest/(name+'.slp'))
            for el in elements:
                for layer in el['mineral']['layers']:
                    tag='lateral_to_vertical_ratio'
                    layer[tag]={10:float(ratio),1:1.0}[layer[tag]]
            doc=dict(schema='wepp-forest-soil-v2',frost_and_conductivity_adjustment=True,ofes=elements)
            soilfile=dest/(name+'.soil.yaml')
            soilfile.write_text(json.dumps(doc,sort_keys=True))
            rec['soil_sha_'+str(ratio)]=sha(soilfile)
            (dest/'run.toml').write_text(template.replace('p1',name).replace('hillslope_id = 1',f'hillslope_id = {i}').replace('H1.hbp',f'H{i}.hbp'))
(x/'inputs.json').write_text(json.dumps(inputs,sort_keys=True))
(x/'profiles.json').write_text(json.dumps(records,sort_keys=True))
print(len(records),collections.Counter((r['land'],r['profile']) for r in records))
