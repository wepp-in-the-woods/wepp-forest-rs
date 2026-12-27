"""Stage and replay the fixed N5 panel in scratch. Never modify the archive."""

import csv
import hashlib
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "storage"))
import replay
from replay import IDS, N5, original

ARMS = ["partial", "water", "pores"]
SOURCE = defaultdict(list)
with (HERE.parent / "storage/source.csv").open() as f:
    for r in csv.DictReader(f):
        SOURCE[r["mukey"]].append(r)


def prepare(text, arm):
    lines = text.splitlines()
    keys = [
        Path(s).name.split("-")[0]
        for s in lines
        if "/soils/" in s and s.endswith(".sol")
    ]
    start = lines.index("Any comments:") + 1
    assert list(map(int, lines[start].split())) == [len(keys), 1]
    j = start + 1
    for key in keys:
        count = int(lines[j].split("'")[4].split()[0])
        ends = []
        for i in range(j + 1, j + count + 1):
            a = lines[i].split()
            h = next(h for h in SOURCE[key] if float(h["bottom"]) >= float(a[0]))
            assert [float(a[k]) for k in (1, 4, 5, 10)] == [
                float(h[k]) for k in ("bd", "fc", "wp", "rock_pct")
            ]
            if i == j + count:
                assert h["last"] == "True" and float(a[0]) == float(h["bottom"])
                a[0] = str(int(h["hzdepb_r"]) * 10)
            ends.append(float(a[0]))
            if arm != "partial":
                if h["wthirdbar_r"]:
                    a[4:6] = [
                        str(float(h[k]) / 100) for k in ("wthirdbar_r", "wfifteenbar_r")
                    ]
                else:
                    assert h["chkey"] == "84846484"
                    a[4:6] = [h["fc_recovered"], h["wp_recovered"]]
            lines[i] = " ".join(a)
        assert 200 in ends and all(x < y for x, y in zip([0] + ends, ends))
        j += count + 2
    return "\n".join(lines) + "\n"


def run(archive, work, workers):
    replay.binary = work / "model/target/release/wepp-forest-rs"
    assert b"study-arm" in replay.binary.read_bytes()
    hashes = pd.read_csv(N5 / "inputs.csv")
    jobs = []
    cases = []
    for b, ids in IDS.items():
        for m in "DS":
            src = archive / b / (m + "-both")
            before = original(archive, b, m)
            h = hashlib.sha256()
            for f in sorted((src / "runs").iterdir()):
                h.update(
                    f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest()
                )
            assert (
                h.hexdigest()
                == hashes.query("basin==@b and mode==@m and case=='both'").sha256.item()
            )
            cost = pd.read_csv(src / "audit.csv").set_index("hill").cpu_s
            for ref in ["active", "archive", "listed"]:
                target = work / "daily" / b / (m + "-" + ref)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(
                    archive / "storage/daily" / b / target.name,
                    target_is_directory=True,
                )
            for arm in ARMS:
                home = work / b / (m + "-" + arm)
                dest = home / "runs"
                dest.mkdir(parents=True)
                (home / "study-arm").write_text(arm)
                for name in ("frost.txt", "gwcoeff.txt", "pmetpara.txt"):
                    (dest / name).symlink_to(before / "runs" / name)
                for i in ids:
                    for ext in ("man", "slp", "cli", "run.toml"):
                        name = f"p{i}.{ext}"
                        if ext == "cli":
                            assert (before / "runs" / name).read_bytes() == (
                                src / "runs" / name
                            ).read_bytes()
                        (dest / name).symlink_to(before / "runs" / name)
                    path = f"p{i}.sol"
                    text = (before / "runs" / path).read_text()
                    assert (
                        text
                        == (
                            archive / "storage" / b / (m + "-listed") / "runs" / path
                        ).read_text()
                    )
                    (dest / path).write_text(prepare(text, arm))
                    jobs.append((home, i, cost.loc[i]))
                cases.append((archive, work, b, m, arm))
    jobs.sort(key=lambda j: -j[2])
    with ThreadPoolExecutor(workers) as pool:
        failures = list(pool.map(replay.launch, jobs))
    print(len(jobs), sum(bool(f) for f in failures), flush=True)
    assert not any(failures)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(replay.collect, cases))


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
