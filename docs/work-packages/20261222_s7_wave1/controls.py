"""Match the shifted 1641 ledger to S4 and both refused 1143 station cases to S3."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_s5_coupled"))
from consumers import read, save


# S4 ran two schedules side by side. Keep the selected adaptive schedule,
# all six directions of forced joins, and the fixed-minute control.
def shifts(path, paired):
    results = {}
    active = False
    with path.open() as stream:
        for line in stream:
            if line.startswith("SHIFT "):
                _, s, t, m, k, h, *steps = line.split()
                t = int(t)
                active = True
                entries = {}
                for lane, dt in zip(
                    ("outlet", "span") if paired else ("span",), steps, strict=True
                ):
                    if paired and t in (0, 4) and lane == "outlet":
                        continue
                    test = (
                        ([0, 1, 3, 5, 7][t] + int(lane == "span" and 0 < t < 4))
                        if paired
                        else t
                    )
                    key = (int(s), test, m, int(k), int(h))
                    assert key not in results
                    results[key] = entries[lane] = [int(dt)]
            elif line.startswith("DONE"):
                active = False
            elif active:
                if line.startswith(("SUPPLY ", "MASS ", "BINS ")):
                    name, lane, rest = line.split(maxsplit=2)
                    if lane in entries:
                        entries[lane].append(name + " " + rest)
                # S4 shared a throwaway bed between two trials. Compare individual BED deposits.
                elif line.startswith("TAG ") and lane in entries:
                    entries[lane].append(line)
    assert len(results) == 60 * 8 * 2 * 3 * 2
    return results


if not __debug__:
    raise SystemExit("Enable assertions")
root, prior = map(Path, sys.argv[1:])
observed = shifts(root / "probe/check/1641/log", False)
reference = shifts(prior / "1641/log", True)
assert reference.keys() == observed.keys()
for key, rows in observed.items():
    assert rows == reference[key], (key, rows[:2], reference[key][:2])

target = [
    r
    for r in read(HERE.parent / "20261222_s3_reduction/stations.csv")
    if r["rule"] == "fixed5" and r["used"] == "True"
]
seen = []
with (root / "probe/check/1143/log").open() as stream:
    for line in stream:
        if line.startswith("ACCEPT "):
            _, day, ofe, dt, start, n = line.split()
            assert day == "1189" and ofe == "4" and dt == "5"
            row = target[len(seen)]
            assert (start, n) == (row["start_min"], row["cells"])
            for m in stream:
                if m.startswith("MASS "):
                    fields = m.split()
                    assert fields[2:6] == [day, ofe, dt, start]
                    assert fields[6:8] == [row["det_kg"], row["dep_kg"]]
                    seen.append(row)
                    break
assert len(seen) == len(target) == 2
save(root / "retries.csv", seen)
print(len(observed), "shifted OFE-hours matched", len(seen), "station retries matched")
