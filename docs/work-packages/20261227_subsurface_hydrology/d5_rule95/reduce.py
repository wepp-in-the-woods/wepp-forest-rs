"""Read-only reduction of the rule tests and D2 controls, with HBP checks."""

import io
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run import CASES, D1, HILLS, ROOT, digest

HERE = Path(__file__).resolve().parent
SNOW = HERE.parents[1] / "20261226_hourly_snowpack"
sys.path.insert(0, str(SNOW / "kcb"))
from compare import balances
from extract import read

D2 = pd.read_csv(HERE.parent / "d2/runs.csv").set_index(["run", "rule"])
REF = pd.read_csv(SNOW / "surface/runs.csv").set_index("run")
FIELDS = ["surface", "lateral", "base", "delivery", "et"]
WAVES = ("stock", "power", "donor", "receiver")


def paths(work, b, m, h, case):
    if h in (20, 40, 80):
        key = f"{b}-1-D-room-{h}-{2 if h == 80 else 1}"
        src = (
            ROOT
            / ("forest-et-grid.dGvfXQ" if h == 80 else "forest-surface.FgN3yv")
            / b
            / f"D-room-{h}"
        )
        if case == "stock":
            path = src
            expected = REF.loc[key, "pass_sha256"]
        elif h == 40:
            path = D1.parent / "d2" / f"{case}-1" / key
            expected = D2.loc[(key, case), "sha256"]
        else:
            path = work / "planes" / b / str(h) / case
            expected = None
        for name in (
            "study-arm",
            "inflow",
            "trial",
            "runs/p1.run.toml",
            "runs/p1.cli",
            "runs/p1.sol",
            "runs/p1.slp",
            "runs/p1.man",
            "runs/pmetpara.txt",
            "runs/frost.txt",
            "runs/gwcoeff.txt",
        ):
            assert digest(path / name) == digest(src / name)
        return path / "hills/1", path / "1.err", 1, expected
    path = work / case / b / m / str(h)
    return path / "output", path / "err", h, None


def load(job):
    work, b, m, h, case = job
    path, err, i, expected = paths(*job)
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    folder = path / "interchange"
    files = {
        "pass": folder / "H.pass.parquet",
        "wat": folder / "H.wat.parquet",
        "hbp": path / f"H{i}.hbp",
    }
    meta = {"basin": b, "mode": m, "unit": h, "rule": case}
    meta.update({k: digest(v) for k, v in files.items()})
    if expected:
        assert meta["hbp"] == expected
    if h == 421 and case == "stock":
        for name, v in files.items():
            assert meta[name] == digest(D1 / b / m / "output" / v.relative_to(path))
    if m == "D":
        with err.open() as f:
            assert (
                f" target_m={1 if i == 1 and (h != 80 or case != 'stock') else 2} "
                in f.readline()
            )
        meta.update(balances(err, b))
    w = read(files["wat"], ["OFE", "Area", "Ep", "Es", "Er"], dates)
    area = w["Area"][0].astype(float)
    assert (
        (area > 0).all()
        and (w["Area"] == area).all()
        and (w["OFE"] == np.arange(1, len(area) + 1)).all()
    )
    if i == 1:
        assert len(area) == h and (area == 12800 / h).all()
        slope = (err.parent / "runs/p1.slp").read_text().splitlines()
        lengths = [float(row.split()[1]) for row in slope[3::2]]
        assert len(lengths) == int(slope[1]) == h and all(v == 80 / h for v in lengths)
    meta["area_m2"] = area.sum()
    x = pd.DataFrame(index=dates)
    x["et"] = ((w["Ep"] + w["Er"] + w["Es"]) * area).sum(axis=1) / area.sum()
    p = read(files["pass"], ["runvol", "sbrunv", "gwbfv"], dates)
    for k, col in zip(FIELDS[:3], ["runvol", "sbrunv", "gwbfv"]):
        assert p[col].shape == (len(dates), 1)
        x[k] = p[col][:, 0].astype(float) * 1000 / area.sum()
    x["delivery"] = x.surface + x.lateral + x.base
    if m == "D":
        text = subprocess.check_output([work / "hours", files["hbp"]])
        raw = pd.read_csv(io.BytesIO(text))
        if raw.empty:
            assert x.surface.eq(0).all()
            x["peak"] = 0.0
        else:
            y = raw.pivot(index=["year", "julian"], columns="hour", values="surface_m3")
            idx = pd.MultiIndex.from_arrays([dates.year, dates.day_of_year])
            assert y.columns.tolist() == list(range(1, 25)) and y.index.isin(idx).all()
            hourly = y.reindex(idx, fill_value=0).to_numpy() * 1000 / area.sum()
            assert (hourly >= 0).all()
            np.testing.assert_allclose(
                hourly.sum(axis=1),
                x.surface,
                rtol=5 * np.finfo(np.float32).eps,
                atol=24e-6 / area.sum(),
            )
            x["peak"] = hourly.max(axis=1)
    assert np.isfinite(x).all().all()
    return meta, x


def main(work, group):
    units = (
        [(b, "D", n) for b in HILLS for n in (20, 40, 80)]
        if group == "planes"
        else [(b, m, h) for b in HILLS for m in "DS" for h in HILLS[b]]
    )
    cases = WAVES if group == "planes" else CASES
    jobs = [(work, b, m, h, c) for b, m, h in units for c in cases]
    with ThreadPoolExecutor(6) as pool:
        records = list(pool.map(load, jobs))
    manifest = pd.DataFrame([v for v, _ in records])
    data = {j[1:]: x for j, (_, x) in zip(jobs, records, strict=True)}
    yearly = []
    events = []
    extremes = []
    for b, m, h in units:
        for c in cases:
            x = data[b, m, h, c]
            ref = data[b, m, h, "stock"]
            assert x.index.equals(ref.index)
            meta = {"basin": b, "mode": m, "unit": h, "rule": c}
            use = x.loc["1982" : "2002" if b == "cedar" else "2025"]
            y = use[FIELDS].groupby(use.index.year).sum()
            yearly.append(y.assign(**meta).rename_axis("year").reset_index())
            windows = (
                [("1994-10-26", 2), ("1999-11-25", 1)]
                if b == "cedar"
                else [("1997-01-01", 1)]
            )
            if h == 581:
                windows.extend([("1990-04-13", 1), ("1990-04-14", 1)])
            for start, days in windows:
                s = x.loc[start:].iloc[:days]
                events.append(
                    dict(
                        **meta,
                        start=start,
                        **s[FIELDS].sum().to_dict(),
                        peak=s.peak.max() if m == "D" else None,
                    )
                )
            for field in x.columns:
                z = x[field] - ref[field]
                t = z.abs().idxmax()
                changed = z[z != 0]
                extremes.append(
                    dict(
                        **meta,
                        field=field,
                        first=changed.index.min(),
                        date=t if len(changed) else None,
                        stock=ref.loc[t, field],
                        case=x.loc[t, field],
                        delta=z[t],
                        total=z.sum() if field != "peak" else None,
                    )
                )
    for k, frame in [
        ("manifest", manifest),
        ("years", pd.concat(yearly)),
        ("events", pd.DataFrame(events)),
        ("extremes", pd.DataFrame(extremes)),
    ]:
        frame.to_csv(work / f"{group}-{k}.csv", float_format="%.14g", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])
