"""Replay traced hourly models in the scratch directory prepared by replay.sh."""
import csv
import math
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FIELDS = ("P RM Q Ep EsEr Dp lateral soil SWE canopy pond bottom "
          "ET delta_storage land_residual snow_residual residual without_pond").split()


def budget(path, keys):
    rows = {}
    previous = None
    with path.open() as stream:
        for line in stream:
            parts = line.split()
            if parts[:1] == ["OPENWB"]:
                if previous is not None:
                    raise ValueError(f"{path} repeated opening")
                soil, snow, canopy = [1000 * float(v) for v in parts[1:]]
                previous = (soil, snow, canopy, 0., 0.)
            if parts[:1] != ["DAYWB"]:
                continue
            key = tuple(map(int, parts[1:4]))
            values = [1000 * float(v) for v in parts[4:]]
            if previous is None or key in rows or not all(map(math.isfinite, values + list(previous))):
                raise ValueError(f"{path} bad trace at {key}")
            p, rm, q, ep, es, dp, lat, *stores = values
            soil, snow, canopy, pond, bottom = [x - y for x, y in zip(stores, previous, strict=True)]
            previous = stores
            land = rm - q - ep - es - dp - lat - soil - canopy - pond - bottom
            sky = p - rm - snow
            total = land + sky
            rows[key] = values + [ep + es, soil + snow + canopy + pond + bottom,
                                  land, sky, total, total + pond]
            if max(abs(land), abs(sky), abs(total)) > .001:
                raise ValueError(f"{path} {key} daily closure (mm) {land=} {sky=} {total=}")
    if list(rows) != keys:
        raise ValueError(f"{path} trace calendar differs from checked daily.csv")
    drift = math.fsum(row[-2] for row in rows.values())
    if abs(drift) > .05:
        raise ValueError(f"{path} cumulative drift {drift} mm")
    return rows


def replay(deck):
    root = Path("cases") / deck.name
    runs = root / "runs"
    shutil.copytree(deck / "runs", runs)
    (root / "output").mkdir()
    with (runs / "p2.run").open() as control, (root / "native").open("w") as log:
        subprocess.run([Path("for/src/wepp_hill").resolve()], cwd=runs, stdin=control,
                       stdout=log, stderr=log, check=True)
    with (root / "rust").open("w") as log, (root / "daily.csv").open("w") as output:
        subprocess.run([Path("rs/target/release/wepp-forest-rs").resolve(), "run", "p2.run"],
                       cwd=runs, stdout=output, stderr=log, check=True)
    if (root / "daily.csv").read_bytes() != (deck / "daily.csv").read_bytes():
        raise ValueError(f"{deck} tracing changed Rust output")
    with (root / "daily.csv").open() as stream:
        keys = [tuple(map(int, row[:3])) for row in list(csv.reader(stream))[1:]]
    native = budget(root / "native", keys)
    rust = budget(root / "rust", keys)
    with (root / "output/H2.wat.dat").open() as stream:
        if "HOURLY SEEPAGE" not in next(stream):
            raise ValueError(f"{deck} wrong balance mode")
        reports = [line.split() for line in stream if line.split() and line.split()[0].isdigit()]
    for key, row in zip(keys, reports, strict=True):
        if (int(row[0]), int(row[2]), int(row[1])) != key or any(float(row[i]) for i in (10, 11, 17, 18)):
            raise ValueError(f"{deck} unexpected date, runon, tile or irrigation at {key}")
    return [(deck.name, *k, native[k], rust[k]) for k in keys]


def main():
    with ThreadPoolExecutor(4) as pool:
        cases = list(pool.map(replay, sorted(Path("ag").iterdir())))
    pairs = [row for case in cases for row in case]
    if (len(cases), len(pairs)) != (25, 19349):
        raise ValueError("incomplete agricultural suite")
    for model, j in (("Forest", 4), ("Rust", 5)):
        peak = max(pairs, key=lambda r: abs(r[j][-2]))
        drift = max((math.fsum(r[j][-2] for r in case) for case in cases), key=abs)
        print(model, "peak", peak[:4], peak[j][-2], "largest signed schedule drift", drift)
        if sum(abs(r[j][-1]) > .01 for r in pairs) != 22:
            raise ValueError(f"{model} missing expected thaw signal in negative control")
    with Path("comparison.csv").open("w", newline="") as stream:
        write = csv.writer(stream, lineterminator="\n").writerow
        write(["mm", "forest_sum", "rust_sum", "mae", "over_0.01", "max_gap",
               "schedule", "ofe", "year", "day", "forest", "rust"])
        for i, field in enumerate(FIELDS):
            gaps = [abs(a[i] - b[i]) for *_, a, b in pairs]
            peak = pairs[gaps.index(max(gaps))]
            totals = ["", ""] if 7 <= i <= 11 else [
                math.fsum(r[j][i] for r in pairs) for j in (4, 5)]
            write([field, *totals, math.fsum(gaps) / len(gaps), sum(g > .01 for g in gaps),
                   max(gaps), *peak[:4], peak[4][i], peak[5][i]])


if __name__ == "__main__":
    main()
