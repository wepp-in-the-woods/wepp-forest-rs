"""Cedar R12a sediment-only contrast. Preserve original runs and all scientific checks."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import sys
from run import profiles, x, one, digest

cases=['rect10','rect25','g210','g225']
lookup={(p['profile'],p['hill']):p for p in profiles}
selected={p['hill'] for p in json.loads((x/'controls.json').read_text())}


def run(spec):
    variant,case,i=spec
    k=int(case[-2:])
    p=lookup[('g2' if case.startswith('equal') else case[:-2],i)]
    source=x/case/str(i)
    d=x/variant/case/str(i)
    d.mkdir(parents=True,exist_ok=True)
    if (d/'ok').exists():
        assert digest(d/'output'/f'H{i}.hbp')==(d/'ok').read_text().strip()
        return
    assert not (d/'output').exists()
    for f in ['run.toml','pmetpara.txt','frost.txt',f'p{i}.man',f'p{i}.slp',f'p{i}.cli']:
        (d/f).symlink_to(source/f)
    name=f'p{i}.soil.yaml'
    data=json.loads((source/name).read_bytes())
    for o in data['ofes']:
        tag=o['specialization']
        tag['critical_shear_pa']=3.5
        if variant=='paired':
            tag['rill_erodibility_s_m']=2e-5
    (d/name).write_text(json.dumps(data,sort_keys=True))
    one((dict(p,profile=variant+'/'+case[:-2],**{'soil_sha_'+str(k):digest(d/name)}),k))


def affected():
    return [(d.parent.parent.name,int(d.parent.name)) for a in cases+['equal10','equal25']
            for d in (x/a).glob('*/log') if 'hill failures' in d.read_text()[-120:]]


def group(i):
    return cases+(['equal10','equal25'] if i in selected else [])


if __name__=='__main__':
    # Independent repeats with only shear changed on the original failures.
    failures=[(s.split('/')[0],int(s.split('/')[1])) for s in sys.argv[2:]] or affected()
    jobs=[('paired',c,i) for c,i in failures]+[('shear',c,i) for c,i in failures]
    jobs.extend(('paired',c,i) for i in sorted({i for _,i in failures}) for c in group(i) if (c,i) not in failures)
    with ThreadPoolExecutor(int(sys.argv[1])) as pool:
        list(pool.map(run,jobs))
