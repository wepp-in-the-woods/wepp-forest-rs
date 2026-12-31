"""Select cases using geometry only. Replay equal width with all other G2 OFE inputs frozen."""
import json
from pathlib import Path
import shutil
from statistics import pstdev, mean
from concurrent.futures import ThreadPoolExecutor
from run import x,profiles,one

def ratio(b):
    w=b['width']
    return sum(w[-2:])/sum(w[:2])

def select():
    result={}
    for top in [True,False]:
        side='head' if top else 'side'
        pool=[p for p in profiles if p['profile']=='g2' and p['ofes']==5 and p['land']==42 and (p['t']%10==1)==top]
        for name,criterion in [('narrow',ratio),('wide',lambda b:-ratio(b)),('uniform',lambda b:pstdev(b['width'])/mean(b['width']))]:
            pick=min(pool,key=lambda b:(criterion(b),b['t']))
            result[pick['hill']]=dict(pick,kind=f'{name} {side}',ratio=ratio(pick))
    return list(result.values())

def setup():
    jobs=[]
    for p in select():
        i=p['hill']
        for k in (10,25):
            base=x/f'g2{k}'/str(i)
            dest=x/f'equal{k}'/str(i)
            dest.mkdir(parents=True,exist_ok=True)
            for name in ['run.toml','pmetpara.txt','frost.txt',f'p{i}.man',f'p{i}.soil.yaml',f'p{i}.cli']:
                if not (dest/name).exists():
                    (dest/name).symlink_to(base/name)
            f=f'p{i}.slp'
            lines=(base/f).read_text().splitlines()
            width=p['pixels']*100/sum(p['length'])
            for j in range(2,len(lines),3):
                az,_,z=lines[j].split()
                lines[j]=f'{az} {width} {z}'
            (dest/f).write_text('\n'.join(lines)+'\n')
            jobs.append((dict(p,profile='equal'),k))
    (x/'controls.json').write_text(json.dumps(select(),indent=1))
    return jobs

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one,setup()))
