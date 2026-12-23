"""Use the S5 consumer checks, keeping the controlled reroutes separate."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S5 = HERE.parent / "20261222_s5_coupled"
sys.path.insert(0, str(S5))
import consumers as prior

if not __debug__:
    raise SystemExit("Enable assertions")
root, ref = map(Path, sys.argv[1:])
original = prior.trace
water = {}


def trace(path, expected=None):
    daily, mineral, counts, solves = original(path, expected)
    if expected is not None:
        i = int(path.parent.name)
        water[i] = daily
        if i == 1143:
            # Chain::route also counts each cloned OFE on the five-minute replay.
            with path.open("rb") as stream:
                extra = sum(line == b"SHIFT retry\n" for line in stream)
            assert extra == int(prior.timing.CASES[i]["ofes"]) == 5
            counts[1] -= extra
    return daily, mineral, counts, solves


prior.trace = trace
manifest, changed, rows = [], [], []
for i in prior.IDS:
    row = prior.check(i, root, ref, manifest, changed)
    # The S5 writer reused "water" for runoff volume after checking the digest.
    # Publish the actual validated digest in this version.
    row["water_sha256"] = water[i]
    rows.append(row)
    print(i, row["solves"], row["files"], flush=True)
prior.save(root / "consumers.csv", rows)
for name, data in [("products", manifest), ("timing_fields", changed)]:
    path = root / (name + ".csv")
    prior.save(path, data)
    assert path.read_bytes() == (S5 / path.name).read_bytes()
for old, new in zip(
    prior.read(S5 / "consumers.csv"), prior.read(root / "consumers.csv"), strict=True
):
    assert all(new[k] == v for k, v in old.items() if k != "water_sha256")
