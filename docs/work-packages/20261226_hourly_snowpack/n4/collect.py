"""Align each accepted full history and independently audit water and heat."""

import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RUNS = pd.read_csv(HERE / "runs.csv")


def save(rows, name):
    pd.DataFrame(rows).to_csv(HERE / (name + ".csv"), index=False, float_format="%.12g")


def trace(lines, fields):
    tag = fields[0] + ","
    return pd.read_csv(
        io.StringIO("\n".join(line for line in lines if line.startswith(tag))),
        names=fields.split(),
        index_col=["year", "j"],
    ).drop(columns=tag[0])


def extract(work, r, issues, checks):
    folder = work / str(r.id)
    x = pd.read_parquet(folder / (r.weather + ".parquet"))
    log = (folder / (r.key + ".log")).read_text()
    lines = log.splitlines()
    key = {"id": r.id, "key": r.key}
    if "[simulation]" in log:
        msg = next(line for line in lines if "[simulation]" in line)
        year, j, res, bound = re.search(
            r"hillslope at \((\d+), (\d+), 1\): residual (\S+) m3 exceeds (\S+)", msg
        ).groups()
        date = pd.to_datetime(year + "-" + j, format="%Y-%j")
        probe = (folder / (r.key + ".frost")).read_text()
        assert msg in probe
        _, _, _, area, entry, close, gain = next(
            v for v in probe.splitlines() if v.startswith(f"F,{year},{j},")
        ).split(",")
        assert abs(float(res) + float(gain)) <= float(bound)
        issues.append(
            dict(
                **key,
                date=date.date(),
                **x.loc[date, ["pr", "tmin", "tmax"]],
                residual_m3=float(res),
                bound_m3=float(bound),
                area_m2=float(area),
                frost_open_m=float(entry),
                frost_close_m=float(close),
                gain_m3=float(gain),
                remainder_m3=float(res) + float(gain),
            )
        )
        return
    c = trace(lines, "C year j depth rho swe pending cover front")
    winter = trace(
        lines, "W year j wet snow rain ros omitted melt freeze heat max_heat max_water"
    )
    assert (
        len(c) == r.days == len(x)
        and winter.index.is_unique
        and winter.index.isin(c.index).all()
    )
    t = pd.read_parquet(folder / r.key / "interchange/H.wat.parquet")
    assert t.OFE.eq(1).all() and len(t) == r.days
    for i, v in enumerate([x.index.year, x.index.day_of_year]):
        np.testing.assert_array_equal(v, c.index.get_level_values(i))
        np.testing.assert_array_equal(v, t[["year", "julian"][i]])
    z = c.join(winter)
    z.index = x.index
    z["winter"] = z.wet.notna()
    z = z.fillna(0.0)
    z[["swe", "pending"]] *= 1000
    z[winter.columns[1:]] *= 1000
    np.testing.assert_allclose(z.swe, t["Snow-Water"], rtol=5e-7, atol=1e-7)
    for a, b in [("release", "RM"), ("received", "P"), ("frozen", "frozwt")]:
        z[a] = t[b].to_numpy()
    z.loc[~z.winter, "rain"] = z.loc[~z.winter, "received"]
    if r.case in ["legacy", "phase"]:
        z[["melt", "freeze", "heat", "max_heat", "max_water"]] = np.nan
    audits = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+) at=\((\d+), (\d+), (\d+)\)",
        log,
    )
    assert len(audits) == (5 if r.mode == "D" else 0)
    for name, days, drift, peak, bound, y, j, ofe in audits:
        assert int(days) == r.days and abs(float(peak)) <= float(bound)
        checks.append(
            dict(
                **key,
                ledger=name,
                drift_m3=float(drift),
                max_signed_m3=float(peak),
                bound_m3=float(bound),
                year=y,
                j=j,
                ofe=ofe,
            )
        )
    totals = z[
        [
            "received",
            "snow",
            "rain",
            "omitted",
            "release",
            "ros",
            "wet",
            "winter",
            "melt",
            "freeze",
            "heat",
        ]
    ].sum(min_count=1)
    row = dict(
        **key,
        days=len(z),
        climate=x.pr.sum(),
        **totals,
        end_swe=z.swe.iloc[-1],
        pending=z.pending.iloc[-1],
        max_heat=z.max_heat.max(),
        max_water=z.max_water.max(),
    )
    for label, err in [
        ("arrival", x.pr - z.received - z.pending.diff().fillna(z.pending)),
        ("phase", z.received - z.snow - z.rain - z.omitted),
        ("pack", z.received - z.release - z.omitted - z.swe.diff().fillna(z.swe)),
    ]:
        peak = err.abs().idxmax()
        row.update(
            {label: err.sum(), label + "_peak": err[peak], label + "_date": peak.date()}
        )
    z.to_parquet(folder / (r.key + ".parquet"))
    return row


def compare(work):
    for r in RUNS[RUNS["mode"] == "D"].itertuples():
        folder = work / str(r.id)
        if not (folder / r.key / "interchange/H.wat.parquet").exists():
            continue
        d = pd.read_parquet(folder / (r.key + ".parquet"))
        s = pd.read_parquet(folder / (r.key.replace("-D-", "-S-") + ".parquet"))
        for var in ["swe", "depth", "release", "snow", "ros", "frozen"]:
            diff = d[var] - s[var]
            date = diff.abs().idxmax()
            yield {
                "id": r.id,
                "key": r.key,
                "field": var,
                "day": date.date(),
                "D": d.at[date, var],
                "S": s.at[date, var],
                "delta": diff[date],
                "mae": diff.abs().mean(),
                "total_D": d[var].sum(),
                "total_S": s[var].sum(),
            }


if __name__ == "__main__":
    work = Path(sys.argv[1])
    issues, checks = [], []
    rows = [extract(work, r, issues, checks) for r in RUNS.itertuples()]
    save(issues, "failures")
    save(checks, "audit")
    save([v for v in rows if v], "ledger")
    save(compare(work), "pairs")
