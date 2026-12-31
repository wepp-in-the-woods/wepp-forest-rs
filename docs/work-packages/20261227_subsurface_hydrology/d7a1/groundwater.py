"""Conservative linear-reservoir replay and routing supply. Volumes in m³."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from simulate import D7, GRID, HERE, case_path, command, prepare, subset

sys.path.insert(0, str(D7))
from scores import AREA, CAL, N5, save

sys.path.insert(0, str(N5))
from hills import BALANCE, table

K = "0.115"
ANCHOR = "k" + K + "-b0.04"
SURVEY = "ksource-b0.04"
REPLAYS = ("0.01", "0.02", "0.1")
HILLS = range(1, 602)


def release(recharge, b):
    """Recharge precedes today's release. Carry only the remainder."""
    out = np.empty_like(recharge)
    stored = 0.0
    for j, x in enumerate(recharge):
        available = stored + x
        out[j] = b * available
        stored = available - out[j]
    return out


def driver_area(home, i):
    # driver.rs reads these separately as f32 before multiplying.
    lines = (home / f"runs/p{i}.slp").read_text().strip().splitlines()
    assert lines[0] == "97.5" and len(lines) == 3 + 2 * int(lines[1])
    lengths = [float(line.split()[1]) for line in lines[3::2]]
    return (np.asarray(lengths, dtype="f4") * np.float32(lines[2].split()[1])).astype(
        float
    )


def read_hill(home, i):
    path = home / f"hills/{i}/interchange"
    assert (home / f"output/H{i}.hbp").samefile(path.parent / f"H{i}.hbp")
    p = table(
        path / "H.pass.parquet", ["runvol", "sbrunv", "gwbfv", "gwdsv", "drrunv"], CAL
    )
    assert not p["gwdsv"].any() and not p["drrunv"].any()
    out = np.column_stack([p[k] for k in ("runvol", "sbrunv", "gwbfv")])
    assert np.isfinite(out).all() and (out >= 0).all()
    return out


def area_table(src):
    return (
        pd.read_csv(case_path(src, "D25") / "audit.csv").set_index("hill").sort_index()
    )


def audit(home, i):
    err = (home / f"{i}.err").read_text()
    bounds = BALANCE.findall(err)
    assert {r[0] for r in bounds} == {"surface", "soil", "link", "lateral", "hill"}
    assert all(
        int(n) == len(CAL) and abs(float(peak)) <= float(bound)
        for _, n, _, peak, bound in bounds
    )
    cost = err.splitlines()[-1].split()
    assert cost[0] == "cost" and "drainage=d6" in err
    return max(abs(float(r[3])) for r in bounds), float(cost[2]) + float(cost[3])


def inputs(src, work, survey=False):
    home = work / (SURVEY if survey else ANCHOR)
    prefix = "survey_" if survey else ""
    hills = area_table(src)
    assert abs(hills.area.sum() - AREA) < 0.001
    totals = np.zeros((len(CAL), 3))
    cols = [
        "Dp",
        "Area",
        "Ep",
        "Es",
        "Er",
        "RM",
        "SoilWaterTotal",
        "Snow-Water",
        "InterceptionStorage",
        "Q",
        "latqcc",
        "P",
    ]
    wat = np.zeros((len(CAL), 10))
    recharge = np.empty((len(CAL), len(hills)))
    passed = np.empty_like(recharge)
    records = []
    for i in HILLS:
        peak, cpu = audit(home, i)
        p = read_hill(home, i)
        totals += p
        passed[:, i - 1] = p[:, 2]
        t = table(home / f"hills/{i}/interchange/H.wat.parquet", cols, CAL)
        a = t["Area"][0]
        np.testing.assert_allclose(a.sum(), hills.at[i, "area"])
        drainage = t["Dp"]
        assert (drainage >= 0).all() and (t["Area"] == a).all()
        recharge[:, i - 1] = (drainage * driver_area(home, i)).sum(axis=1) / 1000
        for j, k in enumerate(
            [
                "Ep",
                "Es",
                "Er",
                "RM",
                "SoilWaterTotal",
                "Snow-Water",
                "InterceptionStorage",
            ]
        ):
            wat[:, j] += (t[k] * a).sum(axis=1)
        wat[:, 7] += t["Q"][:, -1] * a.sum()
        wat[:, 8] += t["latqcc"][:, -1] * a[-1]
        wat[:, 9] += (t["P"] * a).sum(axis=1)
        records.append([i, peak, cpu])
    d = pd.DataFrame(
        totals * 1000 / AREA, columns=["surface", "lateral", "base"], index=CAL
    )
    d["deep"] = recharge.sum(axis=1) * 1000 / AREA
    d["et"] = wat[:, :3].sum(axis=1) / AREA
    d[["liquid", "soil", "swe", "carry", "wat_surface", "wat_lateral", "precip"]] = (
        wat[:, 3:] / AREA
    )
    assert np.isfinite(d).all().all()
    assert (d[["soil", "swe", "base", "deep"]] >= 0).all().all()
    np.save(work / f"{prefix}recharge.npy", recharge)
    predicted = release(recharge, 0.04)
    error = np.abs(predicted - passed)
    # Dp and PASS are printed through separate single-precision fields.
    np.testing.assert_allclose(
        predicted, passed, rtol=4 * np.finfo("f4").eps, atol=np.finfo("f4").tiny
    )
    print("max 0.04 release error m3", error.max(), flush=True)
    info = pd.DataFrame(records, columns=["hill", "max_balance_m3", "cpu_s"])
    info["max_release_error_m3"] = error.max(axis=0)
    save(prefix + "checks", info, HERE)
    d.to_parquet(work / f"{prefix}land.parquet")
    return recharge


def route(src, work, rate):
    if rate == "source":
        home = work / SURVEY
        rate = "0.04"
    else:
        home = work / ("k" + K + "-b" + rate)
    base = work / ANCHOR
    if rate == "0.04":
        model = src / "route"
    else:
        model = work / "diagnostic/target/release/wepp-forest-rs"
        prepare(case_path(src, "D25") / "runs", home, K, rate)
        for i in HILLS:
            target = home / f"output/H{i}.hbp"
            if not target.exists():
                target.symlink_to(base / f"output/H{i}.hbp")
            assert target.samefile(base / f"output/H{i}.hbp")
        values = release(np.load(work / "recharge.npy"), float(rate))
        rounded = np.floor(values.astype("f4").astype(float) / 1e-9 + 0.5) * 1e-9
        rounded.astype("<f8").tofile(home / "release.f64")
    rc = command(
        home,
        "route",
        [
            model,
            "watershed",
            "runs/width.toml",
            "out",
            "--threads",
            "10",
            "--pass-memory-mib",
            "4096",
        ],
    )
    if rc:
        raise SystemExit(rc)


def panel(src, work, n):
    hills = subset(area_table(src), n)
    results = []
    dates = CAL.year.to_numpy()
    for k in ("control", *GRID, K, "0.15", "sealed", "source"):
        home = case_path(src, "D25") if k == "control" else work / f"k{k}-b0.04"
        samples = []
        for i, area in hills.area.items():
            audit(home, i)
            samples.append(read_hill(home, i) * 1000 / area)
        x = np.array(samples)
        for first, last in [(1989, 2005), (1980, 2025)]:
            a = x[:, (dates >= first) & (dates <= last)].sum(axis=1) / (
                last - first + 1
            )
            y = a.mean(axis=0)
            results.append(
                [
                    n,
                    k,
                    first,
                    last,
                    *y,
                    y.sum(),
                    100 * y[2] / y.sum(),
                    *np.percentile(a[:, 2], [10, 50, 90]),
                ]
            )
    return pd.DataFrame(
        results,
        columns=[
            "hills",
            "k_mm_h",
            "first",
            "last",
            "surface",
            "lateral",
            "base",
            "delivery",
            "base_pct",
            "p10",
            "p50",
            "p90",
        ],
    )


def validate(src, work, rate):
    # Independent production hills with the new coefficient in gwcoeff.txt.
    selected = subset(area_table(src), 12)
    check = work / "validation" / ("k" + K + "-b" + rate)
    expected = release(
        np.load(work / "recharge.npy")[:, selected.index - 1], float(rate)
    )
    diffs = []
    for j, i in enumerate(selected.index):
        audit(check, i)
        p = read_hill(check, i)
        np.testing.assert_array_equal(p[:, :2], read_hill(work / ANCHOR, i)[:, :2])
        err = np.abs(expected[:, j] - p[:, 2])
        np.testing.assert_allclose(
            expected[:, j],
            p[:, 2],
            rtol=4 * np.finfo("f4").eps,
            atol=np.finfo("f4").tiny,
        )
        diffs.append(
            [rate, i, err.max(), np.max(np.abs(err[p[:, 2] > 0] / p[p[:, 2] > 0, 2]))]
        )
    return diffs


if __name__ == "__main__":
    src, work = (Path(p).resolve() for p in sys.argv[1:3])
    action = sys.argv[3]
    if action in ("inputs", "survey"):
        inputs(src, work, action == "survey")
    elif action == "route":
        route(src, work, sys.argv[4])
    elif action == "panel":
        x = pd.concat([panel(src, work, n) for n in (12, 36)])
        save("panel", x, HERE)
        print(x[x["first"] == 1989].to_string(index=False))
    elif action == "validate":
        x = [row for b in REPLAYS for row in validate(src, work, b)]
        save(
            "verification",
            pd.DataFrame(x, columns=["bfcoeff", "hill", "max_abs_m3", "max_relative"]),
            HERE,
        )
    else:
        raise ValueError(action)
