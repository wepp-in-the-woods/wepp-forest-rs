"""Prepare and audit 45 years of paired inputs. No Forest code changes."""

from pathlib import Path
from hashlib import sha256
import sys
import pandas as pd
import numpy as np

from acquire import FIELDS, mapping
from halo import stencil

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cases import ARCHIVE, HERE

CAL = pd.date_range("1981-01-01", "2025-12-31", name="date")
HEAD = "Name,Longitude,Latitude,Elevation (m),Date,ppt (mm),tmin (degrees C),tmax (degrees C),tdmean (degrees C),vpdmin (hPa),vpdmax (hPa),soltotal (MJ/m^2/day)"
NAMES = FIELDS.split()


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def read(root):
    f = stencil()
    lookup = f.drop_duplicates("cell").set_index("cell")
    batches = []
    hashes = []
    for year in range(1981, 2026, 5):
        start, end = f"{year}-01-01", f"{year + 4}-12-31"
        dates = pd.date_range(start, end)
        batch = {}
        for folder in ["raw", "halo"]:
            file = root / folder / f"{year}-{year + 4}.csv"
            with file.open() as stream:
                header = [next(stream).strip() for _ in range(11)]
            assert header[10] == HEAD and f"Period: {start} - {end}" in header
            assert (
                "Spatial resolution: 800m" in header
                and "Grid Cell Interpolation: Off" in header
            )
            assert (
                "PRISM day definition: 24 hours ending at 1200 UTC on the day shown"
                in header
            )
            x = pd.read_csv(file, skiprows=10, parse_dates=["Date"])
            hashes.append(
                dict(
                    file=str(file.relative_to(root)),
                    sha256=digest(file),
                    records=len(x),
                    data_sha256=sha256(
                        file.read_bytes().split(b"Name,Longitude,")[1]
                    ).hexdigest(),
                )
            )
            for name, g in x.groupby("Name"):
                assert name not in batch and pd.DatetimeIndex(g.Date).equals(dates)
                assert abs(g.Longitude - lookup.at[name, "lon"]).max() < 0.000051
                assert abs(g.Latitude - lookup.at[name, "lat"]).max() < 0.000051
                v = g.iloc[:, 5:].to_numpy(dtype=float)
                assert (
                    np.isfinite(v).all()
                    and (v[:, [0, 4, 5, 6]] >= 0).all()
                    and (v[:, 1] <= v[:, 2]).all()
                )
                batch[name] = v
        assert set(batch) == set(lookup.index)
        batches.append(batch)
    pd.DataFrame(hashes).to_csv(root / "source.csv", index=False)
    return {key: np.vstack([g[key] for g in batches]) for key in lookup.index}


def historic(root):
    area = (
        pd.read_csv(HERE.parents[1] / "20261222_s8_blackwood/calibration/areas.csv")
        .groupby("hill")
        .area_m2.sum()
    )
    assert area.index.tolist() == list(range(1, 602))
    total = []
    for i in range(602):
        name = "pw0" if not i else f"p{i}"
        x = np.loadtxt(ARCHIVE / f"runs/{name}.cli", skiprows=15 + 366)
        np.testing.assert_array_equal(
            x[:, :3], np.column_stack([CAL.day, CAL.month, CAL.year])
        )
        if not i:
            wind = x[:, 10:12].copy()
        else:
            np.testing.assert_array_equal(x[:, 10:12], wind)
            total.append(x[:, 3] / 1.2)
    np.savez(root / "archive.npz", mm=np.stack(total), area=area.to_numpy(), wind=wind)


def make(root):
    grids = read(root)
    old = np.load(root / "archive.npz")
    locations = mapping()
    derived = root / "inputs"
    derived.mkdir(exist_ok=True)
    rain = []
    native = []
    rows = []
    exceptions = []
    for i, s in stencil().groupby(level=0):
        name = "pw0" if not i else f"p{i}"
        vals = sum(grids[r.cell] * r.weight for r in s.itertuples())
        df = pd.DataFrame(vals, columns=NAMES, index=CAL)
        assert df.tmin.le(df.tmax).all()
        bad = df.vpdmin.gt(df.vpdmax)
        for t, r in df[bad].iterrows():
            exceptions.append(
                dict(
                    file=name,
                    date=t.date(),
                    low_hPa=r.vpdmin,
                    high_hPa=r.vpdmax,
                    ppt_mm=r.ppt,
                )
            )
        df.loc[bad, ["vpdmin", "vpdmax"]] = vals[bad, 4:6][:, ::-1]
        if i:
            rain.append(vals[:, 0].copy())
            native.append(grids[locations.at[i, "cell"]][:, 0])
        df["ppt_x120"] = df.ppt * 1.2
        df[["wind", "direction"]] = old["wind"]
        path = derived / f"{name}.prn.parquet"
        df.reset_index().to_parquet(path, index=False)
        sat = lambda t: 611 * np.exp(17.3 * t / (237.3 + t))
        a = 1 - df.vpdmin * 100 / sat(df.tmin)
        b = 1 - df.vpdmax * 100 / sat(df.tmax)
        rows.append(
            dict(
                file=name,
                source_sha256=digest(path),
                vpd_swaps=bad.sum(),
                td_below_min=(df.tdmean < df.tmin).sum(),
                invalid_rh=((b <= 0) | (a <= 0) | (a < b)).sum(),
                wet_invalid_rh=(((b <= 0) | (a <= 0) | (a < b)) & (df.ppt > 0)).sum(),
            )
        )
    pd.DataFrame(rows).to_csv(root / "prepared.csv", index=False)
    pd.DataFrame(
        exceptions, columns=["file", "date", "low_hPa", "high_hPa", "ppt_mm"]
    ).to_csv(root / "reordered.csv", index=False)
    print(pd.DataFrame(rows).sum(numeric_only=True))
    compare(root, old, np.array(rain), np.array(native))


def compare(root, old, rain, native):
    a = old["area"] / old["area"].sum()
    rows = []
    daily = pd.DataFrame(index=CAL)
    for label, mm in [
        ("Daymet deck", old["mm"]),
        ("PRISM interpolated", rain),
        ("PRISM nearest", native),
    ]:
        basin = a @ mm
        daily[label] = basin
        for month in range(13):
            keep = CAL.month == month if month else np.ones(len(CAL), bool)
            x = mm[:, keep]
            y = basin[keep]
            p = a @ x.sum(axis=1) / 45
            wet = a @ (x > 0).sum(axis=1) / 45
            rows.append(
                dict(
                    source=label,
                    month=month,
                    mm=p,
                    x120=p * 1.2,
                    positive=wet,
                    ge01=a @ (x >= 0.1).sum(axis=1) / 45,
                    ge1=a @ (x >= 1).sum(axis=1) / 45,
                    ge10=a @ (x >= 10).sum(axis=1) / 45,
                    ge25=a @ (x >= 25).sum(axis=1) / 45,
                    trace_mm=a @ np.where(x < 0.1, x, 0).sum(axis=1) / 45,
                    mm_per_wet_day=p / wet,
                    basin_p99=np.quantile(y, 0.99),
                    max_day=y.max(),
                    max_date=CAL[keep][y.argmax()].date(),
                )
            )
    out = pd.DataFrame(rows)
    out.to_csv(root / "precip.csv", index=False, float_format="%.10g")
    daily.to_csv(root / "precip_daily.csv", float_format="%.10g")
    print(out[out.month == 0].to_string(index=False))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "archive":
        historic(root)
    elif sys.argv[2] == "inputs":
        make(root)
    else:
        raise ValueError(sys.argv[2])
