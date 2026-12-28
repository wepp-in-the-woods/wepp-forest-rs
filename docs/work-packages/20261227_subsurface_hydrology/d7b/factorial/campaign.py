"""Manual Cedar D7b screen. Keep original decks and completed histories read-only."""

import hashlib
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from run_case import HASH, digest, simulate

# Map multiplier, layer anisotropy. Recession varies downstream of recharge.
SOILS = {
    "map": (0.25, 10),
    "half": (0.125, 10),
    "fast": (0.25, 25),
    "both": (0.125, 25),
}
CONTROL = pd.read_csv(HERE.parent / "cedar/closure.csv").set_index("model").loc["Map"]
FOOT = re.compile(r"^1 10000\.0 ([\d.e-]+)$", re.MULTILINE)
LAYER = re.compile(r"^([\d.]+ [\d.]+ [\d.]+ )(10\.0|1\.0) ", re.MULTILINE)


def stage(base, home, factor, ratio):
    runs = home / "runs"
    runs.mkdir(parents=True)
    (home / "output").mkdir()
    hits = [0, 0, 0]
    for src in sorted((base / "runs").iterdir()):
        dst = runs / src.name
        if not re.fullmatch(r"p\d+\.sol", src.name):
            dst.symlink_to(src)
            continue
        s = src.read_text()
        k = float(re.search(r"map_value=([^,]+),", s)[1])
        orig = FOOT.findall(s)
        assert orig and all(float(v) == k / 4 for v in orig)
        hits[0] += len(orig)
        layers = LAYER.findall(s)
        for _, val in layers:
            hits[1 if val == "10.0" else 2] += 1
        if factor != 0.25:
            s = FOOT.sub(f"1 10000.0 {k * factor}", s)
        if ratio != 10:
            s = LAYER.sub(
                lambda m: m[1] + (f"{ratio}.0 " if m[2] == "10.0" else "1.0 "), s
            )
        dst.write_text(s)
    assert hits == [1904, 4330, 3095], hits
    print(home.name, digest(runs), flush=True)


def start(work, previous, root, workers):
    simulate.model = work / "d6"
    assert (
        hashlib.sha256(simulate.model.read_bytes()).hexdigest()
        == HASH["binaries"]["d6"]
    )
    base = previous / "map"
    assert digest(base / "runs") == CONTROL.inputs
    hills = pd.read_csv(previous / "checks/map/audit.csv").sort_values(
        "cpu_s", ascending=False
    )
    assert sorted(hills.hill) == list(range(1, 865))
    assert (
        hashlib.sha256(
            "".join(hills.sort_values("hill").pass_sha256).encode()
        ).hexdigest()
        == CONTROL.passes
    )
    (root / "map").symlink_to(base)
    with ThreadPoolExecutor(workers) as pool:
        for label, params in SOILS.items():
            if label == "map":
                continue
            home = root / label
            stage(base, home, *params)
            jobs = []
            for i in hills.hill:
                # Entirely isotropic hills have identical inputs at both ratios.
                other = root / ("map" if label == "fast" else "half")
                if (
                    params[1] == 25
                    and (other / f"runs/p{i}.sol").read_bytes()
                    == (home / f"runs/p{i}.sol").read_bytes()
                ):
                    for item in (
                        f"hills/{i}",
                        f"output/H{i}.hbp",
                        f"{i}.err",
                        f"{i}.log",
                    ):
                        (home / item).parent.mkdir(exist_ok=True)
                        (home / item).symlink_to(other / item)
                else:
                    jobs.append((home, i))
            print(label, len(jobs), "new histories", flush=True)
            codes = list(pool.map(simulate.simulate, jobs))
            assert not any(codes), sum(codes)
            print(label, "ready", flush=True)


if __name__ == "__main__":
    start(*(Path(x).resolve() for x in sys.argv[1:4]), int(sys.argv[4]))
