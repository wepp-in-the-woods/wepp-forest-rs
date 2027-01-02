"""Reproduce the frozen I3 profiles in one-worker experimental scratch builds."""

import csv
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

study = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(study / "i0"))
from cases import GRADES, deck, matrix, weather, write
from pilot import manifest, sha

original = json.loads((study / "i0/manifest.json").read_text())
baseline = {r.pop("case"): r for r in csv.DictReader((study / "i0/hashes.csv").open())}
profiles = dict(matrix())
base = "straight-equal-RBF-C6"
whole = 366 * 24
rain = 6 * 24 + 6
peak = rain + 3
midnight = 7 * 24


def rule(
    count, steps=0, *, start=rain, end=midnight, outside=1, faces=6, mask=63, kahan=0
):
    return (start, end, count, outside, steps, faces, mask, kahan)


schedules = {
    "hour": rule(1),
    "ten": rule(6, start=0, end=whole, kahan=1),
    "adaptive": rule(0, start=0, end=whole, kahan=1),
    "storm10": rule(6),
    "hour12": rule(1, 12),
    "storm30": rule(2, 12),
    "storm20": rule(3, 12),
    "peak10": rule(6, start=peak, end=peak + 1),
    "five": rule(12, 12, faces=12),
    "one": rule(60, 60, faces=60),
    "adaptiveStorm": rule(0),
    "history10": rule(6, start=0, end=rain),
    "beforePeak": rule(6, end=peak),
    "exceptPeak": rule(1, start=peak, end=peak + 1, outside=6),
    "delay": rule(6, mask=0),
    "burnOnly": rule(6, mask=12),
    "forestOnly": rule(6, mask=48),
    "firstForest": rule(6, mask=16),
    "lastForest": rule(6, mask=32),
    "storm10x24": rule(6, 24),
    "hour24": rule(1, 24),
    "surface5": rule(6, 12, faces=12),
    "surface1": rule(6, 12, faces=60),
    "fiveFine": rule(12, 60, faces=60),
    "tenFine": rule(6, 60, faces=60),
    "twoFine": rule(30, 60, faces=60),
    "half": rule(120, 120, faces=120),
}
schedules.update(
    {
        "hourFine": rule(1, 60, faces=60),
        "thirtyFine": rule(2, 60, faces=60),
        "twentyFine": rule(3, 60, faces=60),
        "peakFollow": rule(6, start=peak, end=peak + 2),
        "fromPeak": rule(6, start=peak),
        "afterPeak": rule(6, start=peak + 1),
        "storm10plus": rule(6, start=rain, end=peak + 2),
        "peakDelay": rule(6, start=peak, end=peak + 1, mask=0),
        "fiveHalf": rule(12, 120, faces=120),
        "tenHalf": rule(6, 120, faces=120),
        "oneHalf": rule(60, 120, faces=120),
    }
)
schedules["first10"] = rule(6, end=rain + 1)
schedules["firstFollow"] = rule(6, end=rain + 2)
grid = (
    "hour",
    "ten",
    "adaptive",
    "storm10",
    "adaptiveStorm",
    "hour12",
    "storm30",
    "storm20",
    "five",
    "one",
    "half",
    "hourFine",
    "fiveFine",
    "tenFine",
)


def jobs():
    for g in GRADES:
        for c in ["RBF", "RBB"]:
            for k in [6, 4]:
                case = f"{g}-equal-{c}-C{k}"
                modes = list(grid)
                modes.extend(
                    ("peak10", "peakFollow") if k == 6 else ("first10", "firstFollow")
                )
                if g == "straight":
                    modes.extend(
                        (
                            "history10",
                            "delay",
                            "burnOnly",
                            "forestOnly",
                            "firstForest",
                            "lastForest",
                            "storm10x24",
                            "hour24",
                            "surface5",
                            "surface1",
                            "twoFine",
                            "thirtyFine",
                            "twentyFine",
                            "fiveHalf",
                            "tenHalf",
                            "oneHalf",
                        )
                    )
                    if k == 6:
                        modes.extend(
                            (
                                "beforePeak",
                                "exceptPeak",
                                "fromPeak",
                                "afterPeak",
                                "storm10plus",
                                "peakDelay",
                            )
                        )
                for name in modes:
                    yield case, name


def launch(root, pair):
    case, m = pair
    name, k = case.rsplit("-", 1)
    files = deck(**profiles[name])
    assert manifest(files) == original["profiles"][name]
    files["p.cli"] = weather(k)
    assert sha(files["p.cli"].encode()) == original["weather"][k]
    path = root / "runs" / case / m
    write(path, files)
    (path / "experiment").write_text(" ".join(map(str, schedules[m])) + "\n")
    with (path / "log").open("w") as log:
        proc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e %U %S %M",
                "-o",
                "time",
                root / "research",
                "hillslopes",
                "out",
                "run.toml",
                "--threads",
                "1",
            ],
            cwd=path,
            check=False,
            stdout=log,
            stderr=log,
        )
    if proc.returncode:
        print(case, m, (path / "log").read_text()[-350:], flush=True)
        return False
    if m == "hour":
        assert {
            str(f.relative_to(path / "out")): sha(f.read_bytes())
            for f in (path / "out").rglob("*")
            if f.is_file()
        } == baseline[case], case
    print(case, m, (path / "time").read_text().strip(), flush=True)
    return True


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda pair: launch(root, pair), jobs()))
    print(sum(results), len(results))
    assert all(results)
