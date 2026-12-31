"""One serial worker per hill with deterministic controls, paired scheduling and audited restart."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

log_lock=Lock()
x=Path(os.environ['X']).resolve()
model=x/'src/target/release/wepp-forest-rs'
profiles=json.loads((x/'profiles.json').read_text())

def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def one(job):
    p,k=job
    arm=p['profile']+str(k)
    i=p['hill']
    folder=x/arm/str(i)
    target=folder/'output'/f'H{i}.hbp'
    assert digest(folder/f'p{i}.soil.yaml')==p['soil_sha_'+str(k)]
    ok=folder/'ok'
    if ok.exists():
        assert digest(target)==ok.read_text().strip()
        return
    assert not (folder/'output').exists(), folder
    cmd=['/usr/bin/time','-o','time','-f','%e,%U,%S,%M',model,'hillslopes','output','run.toml','--threads','1']
    with (folder/'log').open('w') as stream:
        result=subprocess.run(cmd,cwd=folder,stdout=stream,stderr=stream)
    text=(folder/'log').read_text()
    bounds=re.findall(r'balance=(\w+) days=8766 .*?max_signed_m3=(\S+) bound_m3=(\S+)',text)
    if result.returncode or len(bounds)!=5 or any(abs(float(a))>float(b) for _,a,b in bounds):
        with log_lock:
            print(time.time(),arm,i,'failed',text[-290:],flush=True)
        return
    assert text.count('\nG ')==24*111*p['ofes']
    ok.write_text(digest(target)+'\n')
    with log_lock:
        print(time.time(),arm,i,'ok',(folder/'time').read_text().strip(),flush=True)

if __name__=='__main__':
    order=sorted(profiles,key=lambda p:sum(p['length'])*p['ofes'],reverse=True)
    jobs=[(p,k) for p in order for k in ([10,25] if p['hill']%2 else [25,10])]
    with ThreadPoolExecutor(max_workers=int(sys.argv[1])) as pool:
        list(pool.map(one,jobs))
