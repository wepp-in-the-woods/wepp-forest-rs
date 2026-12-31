"""Match every decoded recharge projection and copy the new receipt identity."""

import json
from concurrent.futures import ThreadPoolExecutor

import pyarrow.parquet as pq
from histories import ref, sha, x

root = x / "network/archive/output"


def verify(i):
    name = f"interchange/H{i}.recharge.parquet"
    a, b = (pq.read_table(p / name, use_threads=False) for p in [root, ref / "output"])
    assert a.equals(b) and len(a) == 16802, i
    return len(a)


with ThreadPoolExecutor(6) as pool:
    days = sum(pool.map(verify, range(1, 602)))
record = {
    "verified_hill_days": days,
    "published": sha(root / "H.recharge.json"),
    "historical": sha(ref / "output/H.recharge.json"),
}
print(record)
(x / "results/publication.json").write_text(json.dumps(record, indent=2) + "\n")
