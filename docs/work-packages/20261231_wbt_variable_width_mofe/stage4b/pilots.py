"""Prove observational equivalence on the same two Cedar decks before routing."""
from pathlib import Path
import os
import subprocess
import shutil
from acceptance import pilots
from run import x,model

for case in ('rect10','g210'):
    origin=x/case/'1'
    for dest,binary in [(x/'verify'/case,Path(os.environ['R'])),(x/f'probe-{case}',model)]:
        dest.mkdir(parents=True,exist_ok=True)
        assert not (dest/'output').exists()
        for name in ['p1.man','p1.slp','p1.soil.yaml','p1.cli','run.toml','pmetpara.txt','frost.txt']:
            (dest/name).symlink_to(origin/name)
        with (dest/'log').open('w') as output:
            subprocess.run(['/usr/bin/time','-o','time','-f','%e,%U,%S,%M',
                            binary,'hillslopes','output','run.toml','--threads','1'],
                           cwd=dest,stdout=output,stderr=output,check=True)
print(pilots())
