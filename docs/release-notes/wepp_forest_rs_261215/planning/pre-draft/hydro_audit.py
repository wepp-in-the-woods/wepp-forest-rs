"""Check matched outlet histories, controls and balances directly from archived run files.

Python 3.11+, standard library. No program reruns or network access. Invoke from the
repository root with --work pointing at the run directory described in methods.md.
Supply --blackwood and --cedar to check original gauge units instead of using the
stored daily means. Select a subset with --checks. A complete check also requires
the unmodified Grand Lake example run with extra sediment reports.
"""

import argparse
import collections
import csv
import hashlib
import json
import math
import statistics
import struct
import tomllib
import zlib
from datetime import date, timedelta
from pathlib import Path

cmd = argparse.ArgumentParser(description=__doc__)
cmd.add_argument(
    "--work",
    type=Path,
    required=True,
    help="directory with hill, grand2, run, common, sweep",
)
cmd.add_argument("--repo", type=Path, default=Path.cwd())
cmd.add_argument(
    "--blackwood",
    type=Path,
    help="USGS daily 10336660-00060.json and 10336660-80155.json directory",
)
cmd.add_argument(
    "--cedar",
    type=Path,
    help="USGS Cedar Creek gauge.csv with date, mean_cfs, estimated",
)
cmd.add_argument(
    "--sweep", type=Path, help="alternative directory of 1,102 furrow trials"
)
cmd.add_argument(
    "--grand-output", type=Path, help="unmodified Grand Lake example's output directory"
)
cmd.add_argument(
    "--element", type=Path, help="Rust Hoytville hourly periodic ELEMENT CSV"
)
components = ["basins", "hills", "sweep", "chemistry", "grand"]
cmd.add_argument("--checks", choices=components, nargs="+", default=components)
args = cmd.parse_args()
if not __debug__:
    cmd.error("Use Python without -O to enable assertions")
A = args.work
R = args.repo
D = R / "docs/release-notes/wepp_forest_rs_261215/planning/pre-draft/data"
W = R / "docs/work-packages"


def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def keyed(p):
    records = rows(p)
    a = {date.fromisoformat(r["date"]): r for r in records}
    assert len(records) == len(a)
    return a


def close(a, b, lim=1e-7):
    assert math.isclose(float(a), float(b), abs_tol=lim, rel_tol=1e-10), (a, b)


def filehash(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def dates(first, last):
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def black_original(param):
    a = {}
    for item in json.loads(
        (args.blackwood / ("10336660-" + param + ".json")).read_text()
    )["features"]:
        p = item["properties"]
        dt = date.fromisoformat(p["time"])
        assert (
            dt not in a
            and p["monitoring_location_id"] == "USGS-10336660"
            and p["approval_status"] == "Approved"
            and p["parameter_code"] == param
            and p["statistic_id"] == "00003"
        )
        assert p["unit_of_measure"] == ("ft^3/s" if param == "00060" else "tons/day")
        a[dt] = (float(p["value"]), bool(p["qualifier"]))
    return a


def metrics(x, y):
    mx = statistics.mean(x)
    my = statistics.mean(y)
    ratio = my / mx
    return [
        100 * (ratio - 1),
        1
        - math.hypot(
            1 - statistics.correlation(x, y),
            1 - statistics.stdev(y) / statistics.stdev(x),
            1 - ratio,
        ),
        1
        - math.fsum((a - b) ** 2 for a, b in zip(x, y))
        / math.fsum((a - mx) ** 2 for a in x),
    ]


def route(site, run):
    root = A / "run" / site
    if site == "grand":
        root = A / "grand2"
    if site == "black" and run not in ["BB", "paired"]:
        root = A / "common"
    labels = {"B": "beta", "R": "rust"}
    if run == "paired":
        subdir = root / ("paired" if site == "grand" else "rust") / "rust"
    else:
        subdir = root / labels[run[0]] / labels[run[1]]
    series = {}
    yfirst = 1 if site == "grand" else 1980
    if run[-1] == "B":
        path = subdir / "output/ebe_pw0.txt"
        for line in path.read_text().splitlines():
            r = line.split()
            if not r or not r[0].isdigit():
                continue
            dt = date(yfirst + int(r[2]) - 1, int(r[1]), int(r[0]))
            assert (
                dt not in series
                and int(r[-1]) == {"grand": 2, "black": 892, "cedar": 1235}[site]
            )
            series[dt] = [float(r[i]) for i in (4, 5, 6)]
    else:
        path = subdir / "routed/water_events.csv"
        for r in rows(path):
            dt = date(int(r["year"]), 1, 1) + timedelta(days=int(r["day"]) - 1)
            assert (
                dt not in series
                and int(r["element"]) == {"grand": 2, "black": 892, "cedar": 1235}[site]
            )
            series[dt] = [
                float(r[i]) for i in ("volume_m3", "peak_m3_s", "outlet_sediment_kg")
            ]
    assert list(series) == dates(
        date(yfirst, 1, 1),
        date({"grand": 1, "black": 1992, "cedar": 2003}[site], 12, 31),
    )
    tab = next(
        r for r in rows(D / "routes.csv") if (r["site"], r["run"]) == (site, run)
    )
    assert filehash(path) == tab["output_sha256"]
    assert all(math.isfinite(v) and v >= 0 for t in series.values() for v in t)
    close(math.fsum(v[0] for v in series.values()), tab["volume_m3"])
    close(math.fsum(v[2] for v in series.values()) / 1000, tab["sediment_t"])
    peak = max(series, key=lambda d: series[d][1])
    assert str(peak) == tab["peak_date"]
    close(series[peak][1], tab["peak_m3_s"])
    return series


def basin(site):
    first, last, flood = {
        "black": ("1986-01-01", "1992-09-29", "1986-03-08"),
        "cedar": ("1995-01-01", "2003-09-29", "1999-11-25"),
    }[site]
    period = dates(date.fromisoformat(first), date.fromisoformat(last))
    flood = date.fromisoformat(flood)
    if site == "black":
        original = keyed(W / "20261214_blackwood_hydrology/observed.csv")
        field = "q"
        raw = black_original("00060") if args.blackwood else None
    else:
        raw = (
            {
                d: (float(r["mean_cfs"]), bool(int(r["estimated"])))
                for d, r in keyed(args.cedar).items()
            }
            if args.cedar
            else None
        )
        original = keyed(W / "20261214_cedar_calibration/frost/daily.csv")
        field = "Observed"
    if raw is None:
        print(site, "from stored gauge columns")
        obs = {d: float(original[d][field]) for d in period}
        flags = [d for d in period if not int(original[d]["estimated"])]
    else:
        print(site, "from source ft³/s")
        obs = {d: raw[d][0] * 0.3048**3 for d in period}
        flags = [d for d in period if not raw[d][1]]
    for d, q in obs.items():
        close(q, original[d][field], 1e-9)
        if raw:
            assert bool(int(original[d]["estimated"])) == raw[d][1]
    total = math.fsum(obs.values()) * 86400
    print(
        site,
        len(period),
        len(period) - len(flags),
        "estimated",
        "observed volume",
        total,
        "flood",
        flood,
        obs[flood],
        "estimated?",
        flood not in flags,
        "max",
        max(obs, key=obs.get),
    )
    z = {}
    score = {}
    for item in rows(D / "gauge.csv"):
        if item["site"] != site:
            continue
        run = item["run"]
        q = z[run] = route(site, run)
        assert len(period) == int(item["days"])
        close(total, item["observed_m3"])
        close(math.fsum(q[d][0] for d in period), item["volume_m3"])
        close(math.fsum(q[d][2] for d in period) / 1000, item["sediment_t"])
        score[run] = mx = metrics(list(obs.values()), [q[d][0] / 86400 for d in period])
        for k, v in zip(["bias_pct", "kge", "nse"], mx):
            close(v, item[k], 1e-8)
        clean = metrics([obs[d] for d in flags], [q[d][0] / 86400 for d in flags])
        print(
            run,
            "bias/KGE/NSE",
            *[round(m, 7) for m in mx],
            "excluding estimates",
            *[round(m, 5) for m in clean],
            "flood V,Q,peak",
            q[flood][0],
            q[flood][0] / 86400,
            q[flood][1],
        )
        for r in rows(D / "floods.csv"):
            if r["site"] == site and r["run"] == run:
                d = date.fromisoformat(r["date"])
                close(obs[d], r["observed_m3_s"])
                close(q[d][0] / 86400, r["mean_m3_s"])
                close(q[d][1], r["modeled_peak_m3_s"])
    for a, b in (("BB", "BR"), ("RB", "RR")):
        dx = {d: abs(z[a][d][0] - z[b][d][0]) for d in z[a]}
        print(
            a,
            b,
            "delta kge",
            score[b][1] - score[a][1],
            "max daily delta",
            max(dx.values()),
            max(dx, key=dx.get),
            "max in score",
            max(dx[d] for d in period),
        )
    if site != "black":
        return
    rawsed = black_original("80155") if args.blackwood else None
    windows = keyed(W / "20261214_sediment_calibration/10336660.csv")
    kg = {
        d: rawsed[d][0] * 907.18474 if rawsed else float(original[d]["sed"])
        for d in period
    }
    groups = collections.defaultdict(list)
    for d in period:
        close(kg[d], original[d]["sed"])
        close(kg[d], windows[d]["obs_sed"])
        groups[
            windows[d]["event"] if windows[d]["event"] not in ("0", "") else "outside"
        ].append(d)
    active = sorted(
        (k for k in groups if k != "outside"),
        key=lambda k: math.fsum(kg[d] for d in groups[k]),
        reverse=True,
    )
    assert len(active) == 17
    print("two largest", [(k, min(groups[k]), max(groups[k])) for k in active[:2]])
    groups["two_largest"] = [d for k in active[:2] for d in groups[k]]
    groups["other_events"] = [d for k in active[2:] for d in groups[k]]
    groups["all"] = period
    for item in rows(D / "events.csv"):
        k = item["event"]
        ds = groups[k]
        assert len(ds) == int(item["days"])
        if k in active:
            assert ds == dates(
                date.fromisoformat(item["start"]), date.fromisoformat(item["end"])
            )
        estimates = math.fsum(kg[d] for d in ds) / 1e3
        close(estimates, item["observed_suspended_t"])
        mass = {run: math.fsum(q[d][2] for d in ds) / 1e3 for run, q in z.items()}
        for run, v in mass.items():
            close(v, item[run + "_t"])
        if k not in active:
            print(k, len(ds), estimates, mass)


def first_file(path, g):
    (p,) = path.glob(g)
    return p


def beta_wat(path):
    p = first_file(path / "output", "*.wat.dat")
    return [
        r
        for line in p.read_text().splitlines()
        if (r := line.split()) and r[0].isdigit()
    ]


def water(case, ofe=1):
    base = A / "hill" / case
    b = [r for r in beta_wat(base / "beta") if int(r[0]) == ofe]
    st = int(b[0][2])
    u = [r for r in rows(base / "rust/daily.csv") if int(r["ofe"]) == ofe]
    assert len(b) == len(u)
    for i, (x, y) in enumerate(zip(b, u)):
        dt = date(st, 1, 1) + timedelta(days=i)
        assert (
            dt.year == int(x[2]) == int(y["simulation_year"]) + st - 1
            and int(x[1]) == int(y["julian_day"]) == dt.timetuple().tm_yday
        ), (case, i, dt, x[:3])
    summary = {
        r["quantity"]: r
        for r in rows(D / "water.csv")
        if r["case"] == case and int(r["ofe"]) == ofe
    }

    def pair(ix, col):
        values = [
            math.fsum(float(r[ix]) for r in b),
            math.fsum(float(r[col]) for r in u),
        ]
        item = summary[col]
        assert int(item["days"]) == len(b) and item["basis"] == "sum"
        for value, version in zip(values, ("beta", "rust")):
            close(value, item[version])
        return values

    print(case, len(b), "runoff", *[round(q, 6) for q in pair(5, "runoff_mm")])
    if case.startswith(("tile", "variant")):
        print(
            "tile",
            pair(17, "tile_mm"),
            "deep",
            pair(9, "deep_percolation_mm"),
            "file",
            filehash(first_file(base / "beta/output", "*.wat.dat"))[:15],
            (base / "beta/runs/p2.sol").read_text().splitlines()[-1],
        )
    if case == "tile/hourly":
        for ix, col in [(15, "snow_water_mm"), (5, "runoff_mm"), (17, "tile_mm")]:
            diff = [
                (i + 1, float(x[ix]), float(y[col]))
                for i, (x, y) in enumerate(zip(b, u))
                if abs(float(x[ix]) - float(y[col])) > 0.005
            ]
            print(col, "first difference exceeding 0.005 mm", diff[0])
        print(
            "day 146 soil",
            b[145][20],
            u[145]["soil_water_total_mm"],
            "tile through 146",
            sum(float(x[17]) for x in b[:146]),
            sum(float(y["tile_mm"]) for y in u[:146]),
        )
    if case.startswith("snow"):
        rho = int(case.split("/")[1])
        assert [
            float(v) for v in (base / "beta/runs/snow.txt").read_text().split()
        ] == [0, rho, 250]
        close(float(b[0][15]), 5.9 * 10 * rho / 1000)
        close(u[0]["snow_water_mm"], 5.9, 1e-6)
        print(
            "snow",
            b[0][15],
            u[0]["snow_water_mm"],
            "max delta",
            max(
                (
                    abs(float(x[15]) - float(y["snow_water_mm"])),
                    i + 1,
                    x[2],
                    x[1],
                    x[15],
                    y["snow_water_mm"],
                )
                for i, (x, y) in enumerate(zip(b, u))
            ),
        )
    if case.endswith("furrow-depletion"):
        print("irrigation", pair(18, "irrigation_mm"))
        for d in (150, 168, 169, 170):
            x, y = b[d - 1], u[d - 1]
            print(
                d,
                "P",
                x[3],
                y["precipitation_mm"],
                "water",
                x[20],
                y["soil_water_total_mm"],
                "applied",
                x[18],
                y["irrigation_mm"],
            )
    if case.startswith(("forest2006", "roads", "agriculture")):
        rust = {
            (int(y["simulation_year"]) + st - 1, int(y["julian_day"])): float(
                y["sed_leave_kg_m"]
            )
            for y in u
        }
        for kind in ("element", "ebe"):
            beta = {}
            p = first_file(base / "beta/output", "*." + kind + ".dat")
            for line in p.read_text().splitlines():
                x = line.split()
                if not x or not x[0].isdigit():
                    continue
                if kind == "element":
                    if int(x[0]) != ofe:
                        continue
                    dd, mm, yr = map(int, x[1:4])
                    v = float(x[-3])
                else:
                    dd, mm, yr = map(int, x[:3])
                    v = float(x[-2])
                dt = date(st + yr - 1, mm, dd)
                k = (dt.year, dt.timetuple().tm_yday)
                assert k not in beta and k in rust
                beta[k] = v
            calc = (
                math.fsum(beta.values()),
                math.fsum(rust[k] for k in beta),
                math.fsum(rust[k] for k in rust.keys() - beta.keys()),
            )
            report = next(
                r
                for r in rows(
                    D / ("element.csv" if kind == "element" else "sediment.csv")
                )
                if r["case"] == case
            )
            if kind == "element":
                keys = ("beta_sum_kg_m", "rust_same_rows_kg_m", "rust_other_rows_kg_m")
                assert int(report["beta_rows"]) == len(beta)
            else:
                keys = (
                    "beta_export_kg_m",
                    "rust_same_dates_kg_m",
                    "rust_other_dates_kg_m",
                )
                assert int(report["beta_dates"]) == len(beta)
            for key, v in zip(keys, calc):
                close(v, report[key])
            print(kind, len(beta), calc)
            if case == "roads/mcminnville":
                print("2015 day 321", beta[(2015, 321)], rust[(2015, 321)])


def sweep():
    control = A / "hill/management/release_audit/furrow-depletion"
    summary = {
        (s["version"], round(float(s["threshold"]) * 10000)): s
        for s in rows(D / "threshold.csv")
    }
    for version in ("rust", "beta"):
        base = control / version

        def extract(p, version=version):
            if version == "beta":
                t = beta_wat(p)
                return t, [float(r[18]) for r in t]
            t = rows(p / "daily.csv")
            return t, [float(r["irrigation_mm"]) for r in t]

        start, _ = extract(base)
        results = {}
        rest = {
            p.name: filehash(p)
            for p in (base / "runs").iterdir()
            if p.name != "furrow.dep"
        }
        for k in range(2500, 3051):
            directory = (args.sweep or A / "sweep") / version / str(k)
            assert rest == {
                p.name: filehash(p)
                for p in (directory / "runs").iterdir()
                if p.name != "furrow.dep"
            }
            config = (directory / "runs/furrow.dep").read_text().splitlines()
            assert (
                config[3] == "1 1 0.003 3600 1 0.5 0.3 150 1 168 1"
                and config[4] == f"1 1 0.003 3600 1 0.5 {k / 10000:.4f} 169 1 210 1"
            )
            vals, irr = extract(directory)
            assert len(vals) == 365 and vals[:168] == start[:168]
            if k == 3000:
                assert vals == start
            data = summary[version, k]
            close(irr[168], data["day169_mm"])
            close(irr[169], data["day170_mm"])
            close(math.fsum(irr), data["annual_mm"])
            results[k] = irr[168]
        last = max(k for k, v in results.items() if v > 0)
        assert all((v > 0) == (k <= last) for k, v in results.items())
        print(
            version,
            "threshold last yes / first no",
            last,
            results[last],
            last + 1,
            results[last + 1],
        )


def hills():
    tile = A / "hill/tile/hourly/beta"
    for case, record in [
        ("variant/bed-low", "1 1 0.001"),
        ("variant/bed-high", "1 1 10"),
        ("variant/bed-open", "0 1 0.01"),
    ]:
        other = A / "hill" / case / "beta"
        assert (tile / "runs/p2.sol").read_text().splitlines()[:-1] == (
            other / "runs/p2.sol"
        ).read_text().splitlines()[:-1]
        assert (other / "runs/p2.sol").read_text().splitlines()[-1] == record
        for src in (tile / "runs").iterdir():
            if src.name != "p2.sol":
                assert src.read_bytes() == (other / "runs" / src.name).read_bytes()
        assert (
            first_file(tile / "output", "*.wat.dat").read_bytes()
            == first_file(other / "output", "*.wat.dat").read_bytes()
        )
    for ext in ("cli", "slp", "man"):
        files = {
            first_file(
                A / "hill/forest2006" / key / "beta/runs", "*." + ext
            ).read_bytes()
            for key in ("forest-loam", "high-sev-fire-loam", "high-sev-fire-clay-loam")
        }
        assert len(files) == 1
    for case in (
        "tile/hourly",
        "tile/daily",
        "variant/bed-low",
        "variant/bed-high",
        "variant/bed-open",
        "variant/depth-shallow",
        "variant/bed-daily",
        "snow/50",
        "snow/100",
        "snow/200",
        "management/release_audit/furrow-depletion",
        "forest2006/forest-loam",
        "forest2006/high-sev-fire-loam",
        "forest2006/high-sev-fire-clay-loam",
        "agriculture/alfalfa-with-cuttings",
        "roads/mcminnville",
    ):
        water(case, 3 if case == "roads/mcminnville" else 1)
    if args.element:
        h = A / "hill/tile/hourly"
        bw = beta_wat(h / "beta")[0]
        rw = rows(h / "rust/daily.csv")[0]
        be = (
            first_file(h / "beta/output", "*.element.dat")
            .read_text()
            .splitlines()[2]
            .split()
        )
        re = rows(args.element)[0]
        assert float(bw[3]) == float(rw["precipitation_mm"]) == 3.87
        assert float(be[4]) == float(re["precipitation_mm"]) == 0
        print("Hoytville day 1 WAT 3.87 mm ELEMENT 0.00 mm in both versions")


def chemical():
    folder = A / "hill/wq"
    for version in ("beta", "rust"):
        config = tomllib.loads(
            (folder / "control" / version / "runs/p1.chm").read_text()
        )
        spec = config["pesticide"][0]
        expected = math.fsum(spec["soil_kg_ha"]) + spec["foliage_kg_ha"]
        assert expected == 4
        ledger = [
            r
            for r in rows(folder / "control" / version / "ledger.csv")
            if r["ofe"] == "1" and r["species"] == "3"
        ]
        assert len(ledger) == 1095 and [
            int(ledger[0][k]) for k in ("year", "month", "day")
        ] == [2005, 1, 1]
        for quantity in ("decay", "applied"):
            record = next(
                r
                for r in rows(D / "chemistry.csv")
                if r["case"] == "wq/control"
                and r["ofe"] == "1"
                and r["species"] == "3"
                and r["quantity"] == quantity
            )
            close(math.fsum(float(r[quantity]) for r in ledger), record[version])
        print(
            version,
            "pesticide opening",
            ledger[0]["opening"],
            "applied",
            math.fsum(float(r["applied"]) for r in ledger),
            "decay",
            math.fsum(float(r["decay"]) for r in ledger),
        )
        if version == "rust":
            close(ledger[0]["opening"], expected)
        else:
            soil = (
                (folder / "control/beta/runs/p1.wq.dailyChemicals.txt")
                .read_text()
                .splitlines()[2:5]
            )
            depth = 0
            inventory = spec["foliage_kg_ha"]
            for line, value in zip(soil, spec["soil_kg_ha"]):
                bottom, density = map(float, line.split()[7:9])
                inventory += value * (bottom - depth) * density / 1e5
                depth = bottom
            # Printed density has three decimal places in kg/m³.
            close(ledger[0]["opening"], inventory, 0.000003)
        empty = folder / "zero_organic_n" / version
        chm = tomllib.loads((empty / "runs/p1.chm").read_text())
        assert (
            chm["initial"]["organic_n"] == [0, 1, 1]
            and chm["initial"]["organic_p"][0] > 0
        )
        if version == "beta":
            stop = (empty / "log").read_text()
            assert "SIGFPE" in stop and "computeNutrientMineralization.f90:107" in stop
        else:
            assert len(rows(empty / "daily.csv")) == 1095
            assert all(
                math.isfinite(float(x["closing"])) for x in rows(empty / "ledger.csv")
            )
    print(
        "Empty organic N in the top layer only. Beta trap at 107. Rust completed 1,095 days."
    )


def delivery():
    # Read just the known first event in the one-year 2.1 Grand Lake example.
    # Versioned PS02 header, daily class concentrations and 24-value arrays.
    out = args.grand_output or A / "examples/run-files/output"
    raw = (out / "H1.hbp").read_bytes()
    assert raw == (A / "grand2/paired/rust/output/H1.hbp").read_bytes()
    assert struct.unpack_from("<8sHH", raw) == (b"WFPHBP01", 2, 1)
    assert b"wepp-forest-rs/hourly-v1" in raw[:90]
    assert struct.unpack_from("<II8s", raw, len(raw) - 16) == (366, 1, b"ENDHBP01")
    # Skip the variable-length calendar and climate names, then the particle
    # diameters, annual descriptor and state registry. Each directory record
    # is 29 bytes in this version of the pass.
    cursor = struct.unpack_from("<I", raw, 13)[0]
    assert struct.unpack_from("<IIiHHH", raw, cursor) == (1, 1, 1, 5, 1, 10)
    cursor += struct.calcsize("<IIiHHH")
    for skip in (3, 0):
        cursor += 4 + struct.unpack_from("<I", raw, cursor)[0] + skip
    cursor += struct.calcsize("<qI5d32sIIIHHHB")
    count = struct.unpack_from("<I", raw, cursor)[0]
    cursor += 4
    for _ in range(count):
        cursor += 12 + struct.unpack_from("<I", raw, cursor + 8)[0]
    assert struct.unpack_from("<I", raw, cursor) == (366,)
    directory = cursor + 4 + 366 * struct.calcsize("<IiHBIHIII")
    block = struct.unpack_from("<IIIHHQIIBII", raw, directory)
    assert block[:5] == (1, 0, 1, 366, 366)
    start, length, expanded = block[5:8]
    payload = zlib.decompress(raw[start : start + length])
    assert len(payload) == expanded and struct.unpack_from("<IIHBHH", payload)[:5] == (
        1,
        1,
        1,
        2,
        1,
    )
    data = struct.unpack_from("<dddqqqqqqdqqI5dI5dI24dI24d", payload, 15)
    assert data[12] == data[18] == 5 and data[24] == data[49] == 24
    volume = data[4] / 1e9
    classes = [x * volume for x in data[13:18]]
    water = data[25:49]
    sediment = data[50:74]
    close(math.fsum(water), volume)
    print(
        "First two water and mass bins",
        water[:2],
        sediment[:2],
        "kg from daily concentrations",
        math.fsum(classes),
        "kg from bins",
        math.fsum(sediment),
    )
    # Day 1 has no changing side source or upstream reach. Six equal
    # 600 s intervals per hour. Only the endpoints survive summation.
    predicted = 300 * (water[-1] - water[0]) / 3600
    budget = rows(out / "sediment_budget.csv")
    assert len(budget) == 365
    print(
        "Day-one water residual from hourly supply",
        predicted,
        "reported",
        budget[0]["water_residual_m3"],
        "annual",
        math.fsum(float(row["water_residual_m3"]) for row in budget),
    )
    steps = rows(out / "sediment_steps.csv")
    assert len(steps) == 365 * 144
    water_events = route("grand", "paired")
    for i, r in enumerate(steps):
        assert (int(r["day"]), int(r["element"]), int(r["end_s"])) == (
            i // 144 + 1,
            2,
            (i % 144 + 1) * 600,
        )
    outlet = {}
    for day in range(1, 366):
        intervals = steps[(day - 1) * 144 : day * 144]
        outlet[day] = [
            math.fsum(float(r[f"class{c}_kg"]) for r in intervals) for c in range(1, 6)
        ]
        _, _, s = water_events[date(1, 1, 1) + timedelta(days=day - 1)]
        close(math.fsum(outlet[day]), s)
        close(s, budget[day - 1]["outlet_kg"])
        assert float(budget[day - 1]["residual_kg"]) == 0
        for row in intervals:
            assert all(float(row[f"class{c}_kg"]) >= 0 for c in range(1, 6))
    print("Step outlet mass by class, kg", outlet[1])
    storage = rows(out / "bed_storage.csv")
    reach = [r for r in storage if r["element"] == "2"]
    network = [r for r in storage if r["element"] == "0"]
    assert len(reach) == len(network) == 365 * 5
    stock = collections.defaultdict(float)
    err = []
    bed_err = []
    for index, (row, totals) in enumerate(zip(reach, network)):
        day, c = int(row["day"]), int(row["class"])
        assert day == index // 5 + 1 and c == index % 5 + 1
        assert all(row[k] == totals[k] for k in row if k != "element")
        if day == 1:
            close(classes[c - 1], row["local_hill_kg"])
        close(
            outlet[day][c - 1], float(row["out_hill_kg"]) + float(row["out_channel_kg"])
        )
        for origin in ("hill", "channel"):

            def mass(key, row=row, origin=origin):
                return float(row[key + "_" + origin + "_kg"])

            close(stock[(c, origin)], mass("opening"))
            generated = float(row["fresh_kg"]) if origin == "channel" else 0.0
            err.append(
                math.fsum(
                    [
                        mass("opening"),
                        mass("in"),
                        generated,
                        -mass("closing"),
                        -mass("out"),
                    ]
                )
            )
            bed_err.append(
                math.fsum(
                    [
                        mass("opening"),
                        mass("deposited"),
                        -mass("released"),
                        -mass("closing"),
                    ]
                )
            )
            stock[(c, origin)] = mass("closing")
    # Allow rounding on sums of 144 binary64 terms in a class-day.
    bound = 144 * math.ulp(max(classes))
    assert max(map(abs, err)) <= bound and max(map(abs, bed_err)) <= bound
    print(
        "Max absolute class/origin imbalance, kg",
        max(map(abs, err)),
        "bed",
        max(map(abs, bed_err)),
        "year-end bed",
        math.fsum(stock.values()),
    )


def basins():
    for site in ("black", "cedar"):
        basin(site)
    for run in ("BB", "BR", "RB", "RR", "paired"):
        route("grand", run)


if __name__ == "__main__":
    for name in args.checks:
        {
            "basins": basins,
            "hills": hills,
            "sweep": sweep,
            "chemistry": chemical,
            "grand": delivery,
        }[name]()
