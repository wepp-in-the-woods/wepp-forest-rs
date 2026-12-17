"""Read original event tables, require complete date coverage and rescore each series."""

import csv
import datetime as dt
import hashlib
import math
import sys
from pathlib import Path

import numpy as np

from basins import checksum
from fields import rows


def save(path, values):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(values[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(values)


def series(path, site, router):
    start, year, count, outlet = {
        "black": (1980, 1992, 4749, 892),
        "cedar": (1980, 2003, 8766, 1235),
        "grand": (1, 1, 365, 2),
    }[site]
    origin = dt.date(start, 1, 1)
    daily = {}
    if router == "beta":
        assert (
            "WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY"
            in (path / "route.log").read_text()
        )
        file = path / "output/ebe_pw0.txt"
        for line in file.read_text().splitlines()[9:]:
            v = line.split()
            assert len(v) == 11 and int(v[-1]) == outlet, line
            date = dt.date(int(v[2]) + start - 1, int(v[1]), int(v[0]))
            assert date not in daily
            daily[date] = [float(v[i]) for i in (4, 5, 6)]
    else:
        file = path / "routed/water_events.csv"
        for row in rows(file):
            date = dt.date(int(row["year"]), 1, 1) + dt.timedelta(
                days=int(row["day"]) - 1
            )
            assert date not in daily and int(row["element"]) == outlet
            daily[date] = [
                float(row[k]) for k in ("volume_m3", "peak_m3_s", "outlet_sediment_kg")
            ]
    assert len(daily) == count
    assert list(daily) == [origin + dt.timedelta(days=i) for i in range(count)]
    assert max(daily) == dt.date(year, 12, 31)
    v = np.array(list(daily.values()))
    assert np.isfinite(v).all() and v.min() >= 0
    return list(daily), v, checksum(file)


def score(q, o):
    r = np.corrcoef(q, o)[0, 1]
    ratio = q.mean() / o.mean()
    kge = 1 - math.hypot(r - 1, ratio - 1, q.std() / o.std() - 1)
    nse = 1 - np.square(q - o).sum() / np.square(o - o.mean()).sum()
    return {"bias_pct": 100 * (ratio - 1), "kge": kge, "nse": nse}


def execute(work, archive, dest, sites):
    packages = Path(__file__).resolve().parents[4] / "work-packages"
    summaries = []
    contrasts = []
    scores = []
    peaks = []
    for site in sites:
        branches = {
            "grand": {
                "BB": "grand2/beta/beta",
                "BR": "grand2/beta/rust",
                "RB": "grand2/rust/beta",
                "RR": "grand2/rust/rust",
                "paired": "grand2/paired/rust",
            },
            "black": {
                "BB": "run/black/beta/beta",
                "BR": "common/beta/rust",
                "RB": "common/rust/beta",
                "RR": "common/rust/rust",
                "paired": "run/black/rust/rust",
            },
            "cedar": {
                p + r: "run/cedar/" + prod + "/" + router
                for p, prod in [("B", "beta"), ("R", "rust")]
                for r, router in [("B", "beta"), ("R", "rust")]
            },
        }[site]
        values = {}
        digests = {}
        for failure, reason in {
            "black": [
                ("run/black/beta/rust", "require interval sediment"),
                ("run/black/rust/beta", "unsupported state representation"),
            ],
            "grand": [("grand2/paired/beta", "invalid source component flag")],
            "cedar": [],
        }[site]:
            assert reason in (work / failure / "route.log").read_text(errors="replace")

        for code, directory in branches.items():
            path = work / directory
            router = "beta" if code.endswith("B") else "rust"
            dates, x, sha = series(path, site, router)
            values[code] = x
            source = path.parent / "output"
            passes = sorted(source.glob("H*.hbp"))
            assert len(passes) == {"black": 586, "cedar": 864, "grand": 1}[site]
            inventory = hashlib.sha256()
            for f in passes:
                digest = checksum(f)
                assert digest == checksum(path / "output" / f.name)
                inventory.update(f.name.encode() + b"\0" + bytes.fromhex(digest))
            digests[code] = inventory.hexdigest()
            if code in ("BR", "RR"):
                assert digests[code] == digests[code[0] + "B"]

            if site != "grand" and code == ("paired" if site == "black" else "RR"):
                assert sha == checksum(
                    archive / site / "old-ref/routed/water_events.csv"
                )
            summaries.append(
                {
                    "site": site,
                    "run": code,
                    "days": len(dates),
                    "volume_m3": math.fsum(x[:, 0]),
                    "sediment_t": math.fsum(x[:, 2]) / 1000,
                    "peak_m3_s": x[:, 1].max(),
                    "peak_date": dates[x[:, 1].argmax()],
                    "first_day_m3": x[0, 0],
                    "first_day_kg": x[0, 2],
                    "output_sha256": sha,
                    "passes_sha256": digests[code],
                }
            )
            if site == "grand":
                continue
            if site == "black":
                obs = {
                    r["date"]: float(r["q"])
                    for r in rows(
                        packages / "20261214_blackwood_hydrology/observed.csv"
                    )
                    if r["q"]
                }
                begin, end = dt.date(1986, 1, 1), dt.date(1992, 9, 29)
            else:
                obs = {
                    r["date"]: float(r["Observed"])
                    for r in rows(
                        packages / "20261214_cedar_calibration/frost/daily.csv"
                    )
                    if r["Observed"]
                }
                begin, end = dt.date(1995, 1, 1), dt.date(2003, 9, 29)
            ix = [
                i
                for i, d in enumerate(dates)
                if begin <= d <= end
                and d.isoformat() in obs
                and math.isfinite(obs[d.isoformat()])
            ]
            q = x[ix, 0] / 86400
            o = np.array([obs[dates[i].isoformat()] for i in ix])
            assert len(ix) == (2464 if site == "black" else 3194)
            stats = score(q, o)
            if code == ("paired" if site == "black" else "RR"):
                earlier = next(
                    r
                    for r in rows(packages / "20261216_blackwood_cedar_110/flow.csv")
                    if r["site"] == site
                    and r["case"] == "old-ref"
                    and r["period"] == "test"
                )
                assert all(
                    math.isclose(stats[k], float(earlier[k]), rel_tol=1e-8)
                    for k in stats
                )
            scores.append(
                dict(
                    site=site,
                    run=code,
                    start=begin,
                    end=end,
                    days=len(ix),
                    observed_m3=math.fsum(o) * 86400,
                    volume_m3=math.fsum(q) * 86400,
                    sediment_t=math.fsum(x[ix, 2]) / 1000,
                    **stats,
                )
            )
            for i in ix:
                if (
                    site == "black"
                    and dt.date(1986, 2, 11) <= dates[i] <= dt.date(1986, 3, 15)
                ) or (
                    site == "cedar"
                    and dt.date(1999, 11, 16) <= dates[i] <= dt.date(1999, 11, 30)
                ):
                    peaks.append(
                        {
                            "site": site,
                            "run": code,
                            "date": dates[i],
                            "observed_m3_s": obs[dates[i].isoformat()],
                            "mean_m3_s": x[i, 0] / 86400,
                            "modeled_peak_m3_s": x[i, 1],
                        }
                    )
        pairs = [("BB", "BR"), ("RB", "RR"), ("BB", "RB"), ("BR", "RR"), ("BB", "RR")]
        if "paired" in branches:
            pairs += [("BB", "paired"), ("RR", "paired")]
        for a, b in pairs:
            for k, item in enumerate(["volume_m3", "peak_m3_s", "sediment_kg"]):
                delta = values[b][:, k] - values[a][:, k]
                i = int(np.argmax(abs(delta)))
                contrasts.append(
                    {
                        "site": site,
                        "reference": a,
                        "alternative": b,
                        "quantity": item,
                        "period_difference": math.fsum(delta)
                        if k != 1
                        else "not additive",
                        "date": dates[i],
                        "reference_on_date": values[a][i, k],
                        "alternative_on_date": values[b][i, k],
                        "max_abs": abs(delta[i]),
                    }
                )
    for name, items in [
        ("routes", summaries),
        ("contrasts", contrasts),
        ("gauge", scores),
        ("floods", peaks),
    ]:
        if items:
            save(dest / f"{name}.csv", items)


if __name__ == "__main__":
    execute(
        *[Path(p) for p in sys.argv[1:4]], sys.argv[4:] or ["grand", "black", "cedar"]
    )
