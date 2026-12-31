"""Project one fixed channel deck on WBT. Bind the actual hill passes and run Forest."""
from locations import location
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tomllib

import pyarrow.parquet as pq
import numpy as np
from wepp_runner.forest_recharge import HillInputs
from wepp_runner.forest_release import digest

root,ref,router = [Path(os.environ[k]).resolve() for k in ('X','H','R')]
hills=json.loads((root/'profiles.json').read_text())
inputs=ref/'network/C/runs'
terrain=root/'network_profile/watershed'
probe=root/'src/target/release/wepp-forest-rs'


def generation(case,wd,solo):
    output=wd/'output'
    output.mkdir(parents=True,exist_ok=True)
    n=1 if solo else 840
    paths={}
    passes=[]
    projections=[]
    areas={}
    for i in range(1,n+1):
        d=location(case,i) if not solo else root/case/str(i)
        folder=root/('probe-'+case) if solo else d
        control=d/'run.toml'
        data=tomllib.loads(control.read_text())
        assert data['years']==24 and data['hillslope_id']==i
        paths[i]=dict(run=control.resolve(strict=True),**{k:(d/v).resolve(strict=True) for k,v in data['inputs'].items() if isinstance(v,str)})
        hp=folder/f'output/H{i}.hbp'
        key=digest(hp)
        if not solo:
            assert key==(d/'ok').read_text().strip()
        dest=output/hp.name
        if not dest.exists():
            dest.hardlink_to(hp)
        assert dest.samefile(hp)
        passes.append([i,key])
        proj=folder/f'output/interchange/H{i}.recharge.parquet'
        assert pq.ParquetFile(proj).metadata.num_rows==8766
        target=output/'interchange'/proj.name
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            target.hardlink_to(proj)
        assert target.samefile(proj)
        projections.append([i,digest(proj)])
        # Same HBP 3.0 area as the groundwater qualification (gw8/check_passes.py).
        with hp.open('rb') as stream:
            buf=stream.read(8192)
        cursor=struct.unpack_from('<I',buf,13)[0]+18
        for extra in (3,0):
            cursor+=4+struct.unpack_from('<I',buf,cursor)[0]+extra
        areas[i]=struct.unpack_from('<q',buf,cursor)[0]*1e-9
    launch=HillInputs.resolve(1980,24,probe,paths)
    (output/'H.recharge.json').write_text(json.dumps(launch.receipt(passes,projections),separators=(',',':')))
    return areas


def deck(case,wd,areas,solo=False):
    runs=wd/'runs'
    runs.mkdir(exist_ok=True,parents=True)
    selected=[r for r in hills if case.startswith(r['profile'])]
    mapping={r['t']:r['hill'] for r in selected}
    chan=pq.read_table(terrain/'channels.parquet').to_pylist()[::-1]
    net={int(t):[int(i) for i in upstream.split(',')] for t,upstream in
         (line.split('|') for line in (terrain/'network.txt').read_text().splitlines())}
    n=len(areas)
    if solo:
        chan=chan[-1:]
        net={}
        mapping={22:1}
    m=len(chan)
    reach={v['topaz_id']:i+n for i,v in enumerate(chan,1)}
    assert m==(1 if solo else 364) and set(areas)==set(mapping.values())
    structure=['99.1']
    seen=[]
    links=[]
    direct=[]
    for t,r in reach.items():
        ids=[mapping.get(t-offset,0) for offset in (2,1,3)]
        children=[reach[k] for k in net.get(t,[])]
        assert len(children)<=3 and all(k<r for k in children)
        links.extend(children)
        seen.extend(k for k in ids if k)
        direct.append(sum(areas.get(k,0) for k in ids))
        structure.append('2    '+' '.join(map(str,ids+children+[0]*(6-len(children)))))
    assert sorted(seen)==list(range(1,n+1)) and sorted(links)==list(range(n+1,n+m))
    (runs/'pw0.str').write_text('\n'.join(structure)+'\n')
    # Preserve Peridot channel lengths, normalized profiles, aspect and Bieger width.
    source=(terrain/'slope_files/channels.slp').read_text().splitlines()[-3*m:]
    slopes=['99.1',str(m)]
    foot=[]
    for i,rec in enumerate(chan):
        hdr,dimensions,profile=source[3*i:3*i+3]
        az,w,_,_=hdr.split()
        length=float(dimensions.split()[1])
        assert abs(float(w)-rec['width'])<=.051 and abs(length-rec['length'])<=.051
        foot.append(length*float(w))
        slopes.extend([f'{az} {w}',dimensions,profile])
    (runs/'pw0.slp').write_text('\n'.join(slopes)+'\n')
    for name in ['pw0.cli','frost.txt','pmetpara.txt']:
        shutil.copyfile(inputs/name,runs/name)
    for name,start,size,line in [('pw0.chn',4,10,1),('pw0.sol',3,3,2)]:
        rows=(inputs/name).read_text().splitlines()
        assert len(rows)==start+371*size
        assert all(rows[j:j+size]==rows[start:start+size] for j in range(start,len(rows),size))
        rows[line]=rows[line].replace('371',str(m))
        (runs/name).write_text('\n'.join(rows[:start+m*size])+'\n')
    man=(inputs/'pw0.man').read_text().splitlines()
    result=[v.replace('371 #',str(m)+' #') for v in man[:87]]+man[87:87+m]+man[458:460]
    for j in range(24):
        begin=460+j*742
        result.extend(man[begin:begin+2*m])
    (runs/'pw0.man').write_text('\n'.join(result)+'\n')
    (runs/'chan.inp').write_text('1 600\n0\n1\n'+str(n+m)+'\n')
    control=(inputs/'pw0.run.toml').read_text()
    prefix=control.split('[[inputs.hillslopes_block]]')[0]
    blocks=''.join(f'[[inputs.hillslopes_block]]\nhillslope_id = {i}\npass_file = "../output/H{i}.hbp"\n\n' for i in range(1,n+1))
    (runs/'pw0.run.toml').write_text(prefix+blocks+'[outputs]'+control.split('[outputs]')[1])
    basin=sum(direct)
    extra=.1*basin-.6*sum(foot)
    assert extra>0
    entries=['schema = "wepp-forest-channel-groundwater-v2"','hydraulics = "pw0.chn"']
    for i,(f,local) in enumerate(zip(foot,direct),1):
        depth=.6+extra*(local/basin)/f
        entries.append(f'''
[[reaches]]
reach_id = {i}
drainable_depth_m = {depth}
shallow_turnover_days = 30.0
local_return_fraction = 0.8
initial_shallow_fraction = 0.0''')
    (runs/'pw0.channel.toml').write_text('\n'.join(entries)+'\n')
    print(case,n,m,basin,flush=True)


def route(case,solo):
    wd=root/('pilot' if solo else 'network')/case
    areas=generation(case,wd,solo)
    deck(case,wd,areas,solo)
    with (wd/'stderr').open('w') as stream:
        subprocess.run(['/usr/bin/time','-o','time','-f','%e,%U,%S,%M',router,'watershed','runs/pw0.run.toml',
                        'routed','--threads','10','--pass-memory-mib','4096','--pass-read-ahead'],
                       check=True,cwd=wd,stderr=stream,stdout=stream)
    (wd/'done').write_text((wd/'time').read_text())


if __name__=='__main__':
    for case in sys.argv[2:]:
        if sys.argv[1]=='stage':
            deck(case,root/'preview'/case,{r['hill']:100*r['pixels'] for r in hills if case.startswith(r['profile'])})
        else:
            route(case,sys.argv[1]=='pilot')
