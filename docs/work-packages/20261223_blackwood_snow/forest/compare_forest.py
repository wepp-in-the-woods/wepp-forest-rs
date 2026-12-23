"""Match the archived wepp_260430 control to the existing S13 samples."""

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S13 = HERE.parent
sys.path.insert(0, str(S13 / "snow"))
import compare as snow

sys.path.insert(0, str(snow.S12 / "spring"))
from extract import COLUMNS, DATES, S8, read

AREA = pd.read_csv(S8 / "calibration/areas.csv")
MODES = ("obs", "D", "S", "F")
FLUX = ["F_p", "F_rm", "F_change"]


def ledger(x):
    assert x.index.equals(DATES) and not x[["tile", "seep", "ice"]].any().any()
    for name in ("soil", "swe"):
        x["open_" + name] = x[name].shift()
        x["d_" + name] = x[name] - x["open_" + name]
    x["delivery"] = x.surface + x.lateral + x.base
    x["snow_rem"] = x.precip - x.d_swe - x.liquid
    # Interception carry and temporary surface stores aren't in native WAT.
    x["unassigned"] = x.liquid - x.d_soil - x.et - x.deep - x.surface - x.lateral
    return x.loc[snow.DATES].copy()


def histories(archive, out):
    rows, hills = [], {}
    passes = {
        Path(path).name: digest
        for digest, path in (
            line.split()
            for line in (archive / "260430/passes.sha256").read_text().splitlines()
        )
    }

    def digest(path):
        rows.append(
            (path.relative_to(archive), hashlib.sha256(path.read_bytes()).hexdigest())
        )
        return rows[-1][1]

    for h in pd.read_csv(snow.DATA / "hills.csv").wepp_id:
        root = archive / f"260430/hills/{h}"
        cli = f"runs/p{h}.cli"
        assert (root / cli).read_bytes() == (snow.DATA / cli).read_bytes()
        assert np.loadtxt(root / "runs/snow.txt").tolist() == [-1.5, 100, 250]
        name = f"H{h}.pass.dat"
        assert digest(root / "output" / name) == passes[name]
        digest(root / f"output/H{h}.wat.dat")
        values, area = read(archive, h, "native")
        np.testing.assert_allclose(
            area, AREA.loc[AREA.hill == h, "area_m2"], rtol=0, atol=0.1
        )
        hills[h] = ledger(
            pd.DataFrame(values * 1000 / area.sum(), index=DATES, columns=COLUMNS)
        )
    digest(archive / "F.csv")
    basin = ledger(pd.read_csv(archive / "F.csv", index_col="date", parse_dates=True))
    pd.DataFrame(rows, columns=["file", "sha256"]).to_csv(
        out / "sources.csv", index=False
    )
    return hills, basin


def windows(x, intervals, donor=False):
    for r in intervals.itertuples():
        if donor:
            offset = 0 if r.phase == "event" else r.length
            z = (
                x[r.hill]
                .loc[pd.Timestamp(r.start) + offset * snow.DAY :]
                .iloc[: r.days]
            )
            keys = {
                "hill": r.hill,
                "start": r.start,
                "length": r.length,
                "phase": r.phase,
            }
        else:
            z = x.loc[r.start : r.end]
            keys = (
                {"event": r.event, "wet_days": r.wet_days, "phase": r.phase}
                if hasattr(r, "event")
                else {"period": r.period, "year": r.year}
            )
            keys.update(start=r.start, end=r.end)
        assert len(z) == r.days
        totals = z.drop(columns=["swe", "soil"]).sum()
        for k in ["open_soil", "open_swe"]:
            totals[k] = z[k].iloc[0]
        if donor:
            totals = totals.rename(
                {"open_soil": "soil0", "open_swe": "swe0", "liquid": "rm"}
            )
        else:
            np.testing.assert_allclose(totals.gauge, r.gauge, rtol=1e-11)
        yield dict(mode="F", **keys, days=len(z), **totals)


def budgets(hills, basin):
    def template(path):
        return pd.read_csv(S13 / (path + ".csv")).query('mode=="D"')

    q = pd.read_csv(
        snow.S12 / "calibrated/daily.csv", index_col="date", parse_dates=True
    )
    assert q.index.equals(basin.index)
    for dst, src in [("gauge", "obs"), ("outlet", "F")]:
        basin[dst] = q[src] * 86400 * 1000 / AREA.area_m2.sum()
    basin["error"] = basin.outlet - basin.gauge
    basin["net_route"] = basin.outlet - basin.delivery
    basin["estimated"] = q.estimated
    basin["native_flag"] = q.F_flag
    seasons = pd.DataFrame(windows(basin, template("outlet/years")))
    means = (
        seasons.drop(columns="year")
        .groupby(["mode", "period"], as_index=False)
        .mean(numeric_only=True)
    )
    for r in (
        pd.read_csv(snow.S12 / "calibrated/water.csv").query('model=="F"').itertuples()
    ):
        m = means.set_index("period").loc["annual" if r.period == "year" else r.period]
        for key in ("precip", "liquid", "delivery", "et", "deep"):
            np.testing.assert_allclose(m[key], getattr(r, key), rtol=1e-11)
    return {
        "seasons": seasons,
        "means": means,
        "events": list(windows(basin, template("outlet/events"))),
        "soil": list(windows(hills, template("soil/events"), True)),
    }


def pairs(hills, balance):
    bands = dict(snow.masks())
    years, samples, spells, storms = [], [], [], []
    for site, h in snow.PAIRS:
        ids = {"site": site, "hill": h}
        m = snow.model(balance, h)
        f = hills[h]
        m["F_p"], m["F_rm"], m["F_change"] = f.precip, f.liquid, f.d_swe
        m["F_open"] = f.open_swe
        m["F_swe"] = f.swe
        m["F_mismatch"] = (m.F_open.gt(0) != m.D_open.gt(0)) | (
            m.F_p.gt(0) != m.D_p.gt(0)
        )
        obs = snow.observations(site)
        for lag in [0, -1, 1]:
            x = snow.classify(m.join(obs.set_axis(obs.index - lag * snow.DAY)))
            x[snow.FLAGS] = x[snow.FLAGS].astype("boolean").fillna(False).astype(bool)
            for label, mask in bands.items():
                for row in snow.classes(x, mask, lag, FLUX + ["F_mismatch"]):
                    samples.append(dict(**ids, period=label, **row))
            if lag:
                continue
            years.extend(dict(**ids, lag=0, **r) for r in snow.annual(x, MODES))
            storms.extend(
                dict(**ids, lag=0, **r) for r in snow.events(x, MODES, snow.FLUX + FLUX)
            )
            z = snow.spells(x, FLUX)
            for (kind, temp), group in z.groupby(["kind", "temp"]):
                spells.append(
                    dict(
                        **ids,
                        kind=kind,
                        temp=temp,
                        days=group.days.sum(),
                        spells=len(group),
                        **group[FLUX].sum(),
                    )
                )
    years = pd.DataFrame(years)
    peaks = []
    for (site, h), z in years.groupby(["site", "hill"], sort=False):
        for mode in MODES[1:]:
            peak = z[mode + "_peak"]
            err = peak - z.obs_peak
            peaks.append(
                {
                    "site": site,
                    "hill": h,
                    "mode": mode,
                    "years": len(z),
                    "observed": z.obs_peak.mean(),
                    "simulated": peak.mean(),
                    "bias": err.mean(),
                    "mae": err.abs().mean(),
                    "below": (err < 0).sum(),
                    "date_bias_days": (
                        z[mode + "_peak_date"] - z.obs_peak_date
                    ).dt.days.mean(),
                }
            )
    return {
        "years": years,
        "samples": samples,
        "spells": spells,
        "storm": storms,
        "peaks": peaks,
    }


def audit(hills, basin, balance):
    for h, f in list(hills.items()) + [("basin", basin)]:
        if h == "basin":
            d = pd.read_csv(
                snow.S12 / "calibrated/daily.csv", index_col="date", parse_dates=True
            )
            series = {"flow_m3_s": (d.D, d.F)}
        else:
            d = pd.read_csv(
                balance / f"D{h}.csv", index_col="date", parse_dates=True
            ).loc[f.index]
            series = {
                "P": (d.p, f.precip),
                "RM": (d.rm, f.liquid),
                "SWE": (d.swe, f.swe),
            }
        for name, (a, b) in series.items():
            t = (a - b).abs().idxmax()
            stock = name == "SWE"
            factor = 86400 if name == "flow_m3_s" else 1
            yield {
                "hill": h,
                "quantity": name,
                "date": t.date(),
                "D": a[t],
                "F": b[t],
                "D_minus_F": a[t] - b[t],
                "D_total": None if stock else a.sum() * factor,
                "F_total": None if stock else b.sum() * factor,
            }
        for name in ["snow_rem", "unassigned"]:
            t = f[name].abs().idxmax()
            yield {
                "hill": h,
                "quantity": name,
                "date": t.date(),
                "F": f.at[t, name],
                "F_total": f[name].sum(),
            }


def snow_gaps(archive):
    # Four WAT fields printed at 0.01 mm. Compare integer counts before averaging.
    for h in pd.read_csv(snow.DATA / "hills.csv").wepp_id:
        path = archive / f"260430/hills/{h}/output/H{h}.wat.dat"
        a = np.loadtxt(path, skiprows=28, usecols=(3, 4, 15)).reshape(len(DATES), -1, 3)
        p, rm, swe = np.rint(100 * a).astype(int).transpose(2, 0, 1)
        gap = p[1:] - rm[1:] - np.diff(swe, axis=0)
        for i, j in zip(
            *np.where((np.abs(gap) > 2) & (DATES[1:].year >= 1982)[:, None])
        ):
            yield {
                "hill": h,
                "ofe": j + 1,
                "date": DATES[i + 1].date(),
                "opening": swe[i, j] / 100,
                "p": p[i + 1, j] / 100,
                "rm": rm[i + 1, j] / 100,
                "closing": swe[i + 1, j] / 100,
                "gap": gap[i, j] / 100,
            }


def main(archive, root):
    out = root / "forest"
    out.mkdir(exist_ok=True)
    hills, basin = histories(archive, out)
    tab = budgets(hills, basin)
    tab.update(pairs(hills, root / "balance"))
    tab["gaps"] = list(snow_gaps(archive))
    tab["audit"] = list(audit(hills, basin, root / "balance"))
    for hill in {h for _, h in snow.PAIRS}:
        x = hills[hill]
        tab[f"hill{hill}"] = pd.DataFrame(
            {
                "date": x.index,
                "F_swe": x.swe,
                "F_change": x.d_swe,
                "F_p": x.precip,
                "F_rm": x.liquid,
            }
        )
    for name, rows in tab.items():
        pd.DataFrame(rows).to_csv(
            out / f"{name}.csv", index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    main(args.archive, args.root)
