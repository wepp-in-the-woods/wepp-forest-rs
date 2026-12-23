"""Manual production replay against the integrated depth comparison."""

import sys
from pathlib import Path

from replay import IDS, products, timing

prior, current = (Path(x).resolve() for x in sys.argv[1:])
for i in IDS:
    group = "challenge" if i in timing.CHALLENGE else "full"
    jobs = [(group, "standard")]
    if i in (1617, 1660):
        jobs.extend([("common", "standard"), ("common", "distributed")])
    for series, mode in jobs:
        d = Path(series, str(i), "1", mode)
        expected = products(prior / d)
        assert expected
        assert timing.run(current, current / d, i, mode, series != "common")[-1]
        assert products(current / d) == expected, d
        print(d, len(expected), "matched", flush=True)
