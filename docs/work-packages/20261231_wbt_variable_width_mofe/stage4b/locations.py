"""Use matched sediment settings for each member of an affected comparison."""
from pathlib import Path
import os

def location(case,i):
    x=Path(os.environ['X'])
    p=x/'paired'/case/str(i)
    if p.exists():
        assert (p/'ok').is_file(),p
        return p
    return x/case/str(i)
