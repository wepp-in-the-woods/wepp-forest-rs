"""Check USDA plot joins and estimate development-site paired rill responses."""

import csv
import hashlib
import itertools
import json
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fetch(url):
    return subprocess.check_output(
        ["curl", "-fsSL", "--retry", "2", "--max-time", "60", url]
    )


def inventory(base):
    base.mkdir(exist_ok=True)
    meta = base / "metadata.json"
    if not meta.exists():
        meta.write_bytes(
            fetch("https://api.figshare.com/v2/articles/25212464/versions/1")
        )
    info = json.loads(meta.read_bytes())
    assert info["doi"] == "10.15482/USDA.ADC/1504518" and info["version"] == 1
    files = []
    for f in info["files"]:
        if f["name"] == "Photos.zip":
            continue
        assert Path(f["name"]).name == f["name"]
        path = base / f["name"]
        if not path.exists():
            path.write_bytes(fetch(f["download_url"]))
        data = path.read_bytes()
        assert hashlib.md5(data).hexdigest() == f["computed_md5"]
        files.append((path.name, f["id"], len(data), hashlib.sha256(data).hexdigest()))
    return files


def rows(path):
    with path.open(encoding="latin1", newline="") as f:
        yield from csv.DictReader(f)


def save(out, name, fields, items):
    with (out / name).open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(items)


def key(row):
    return row["Site"], row["Year"], row["Plot_ID"]


def rill(group, rate):
    values = []
    for r in group:
        m, s = map(int, r["Plot_Time_mm_ss"].split(":"))
        q, c = float(r["Runoff_L_min"]), float(r["SedConc_g_L"])
        if min(q, c) < 0:
            return None
        values.append((60 * m + s, q, q * c))
    if (
        len(values) < 2
        or values[0][0] != 0
        or any(a[0] >= b[0] for a, b in itertools.pairwise(values))
    ):
        return None
    wet = {r[f"Runoff_Y_N_{rate}Lmin"] for r in group}
    if wet != {("Yes" if any(v[1] for v in values) else "No")}:
        return None
    return values


def integrate(curve, end):
    area = [0.0, 0.0]
    for (a, *left), (b, *right) in itertools.pairwise(curve):
        span = min(b, end) - a
        if span <= 0:
            break
        for i, (x, y) in enumerate(zip(left, right)):
            area[i] += (x + (y - x) * span / (2 * (b - a))) * span / 60
    return area


def study(base, out):
    save(out, "files.csv", "name id bytes sha256", inventory(base))
    stats = []
    pairs = []
    for kind in ("small", "large", "rill"):
        plots = list(rows(base / f"{kind}_plots.csv"))
        plot = {key(r): r for r in plots}
        assert len(plot) == len(plots)
        runs = defaultdict(list)
        for row in rows(base / f"{kind}_time_series.csv"):
            runs[*key(row), row.get("Run_Type", row.get("Rate_Lmin"))].append(row)
        for site in sorted({k[0] for k in runs}):
            local = [k for k in runs if k[0] == site]
            missing = {k[:3] for k in local if k[:3] not in plot}
            stats.append(
                [
                    kind,
                    site,
                    sum(k[0] == site for k in plot),
                    len({k[:3] for k in local}),
                    len(local),
                    len(missing),
                    sum(len(runs[k]) for k in local),
                ]
            )
        if kind != "rill":
            continue
        rates = ["15", "30", "45"]
        for k, r in plot.items():
            if k[0] == "Castlehead":
                continue
            trials = [rill(runs[*k, rate], rate) for rate in rates]
            if any(v is None for v in trials):
                continue
            end = min(480, *[v[-1][0] for v in trials])
            results = [integrate(v, end) for v in trials]
            pairs.append([*k, r["Bordered_Y_N"], end, *[x for a in results for x in a]])
    save(
        out,
        "inventory.csv",
        "experiment site plots plots_in_series runs unmatched_plots samples",
        stats,
    )
    save(
        out,
        "paired.csv",
        "site year plot bordered common_s L15 g15 L30 g30 L45 g45",
        pairs,
    )
    for site in sorted({p[0] for p in pairs}):
        group = [p for p in pairs if p[0] == site]
        print(
            site,
            len(group),
            Counter(p[3] for p in group),
            sum(p[4] == 480 for p in group),
        )
        for i in [5, 6]:
            print(
                "mean rates, medians by release",
                *[
                    statistics.median(p[f] * 60 / p[4] for p in group)
                    for f in [i, i + 2, i + 4]
                ],
            )
            print("strict increase", sum(p[i] < p[i + 2] < p[i + 4] for p in group))


if __name__ == "__main__":
    study(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else HERE)
