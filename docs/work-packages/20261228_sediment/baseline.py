"""Read the completed D7 archives. No model execution or deck generation."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
D7 = HERE.parent / "20261227_subsurface_hydrology"
S8 = HERE.parent / "20261222_s8_blackwood"
sys.path.insert(0, str(S8 / "calibration"))
import score


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def calendar(frame, dates, day="julian"):
    np.testing.assert_array_equal(frame.year, dates.year)
    np.testing.assert_array_equal(frame[day], dates.day_of_year)
    frame.index = dates


def audit(case, key, n, outlet, end, digest, *, erodibility=1e-6, critical=None):
    folder = case / "out/interchange"
    daily = folder / "sediment.channel.daily.parquet"
    ebe = folder / "ebe_pw0.parquet"
    water = folder / "chanwb.parquet"
    budget = case / "out/sediment_budget.csv"
    channel = case / "runs/pw0.chn"
    assert sha(water) == digest
    lines = channel.read_text().splitlines()
    assert int(lines[1]) == n
    k, tau = np.array([line.split()[1:3] for line in lines[12::10]], float).T
    assert (
        len(k) == n
        and np.all(k == erodibility)
        and np.all(
            tau == (critical if critical is not None else (19 if n == 315 else 140))
        )
    )
    dates = pd.date_range("1980-01-01", end)
    f = pd.read_csv(budget, engine="pyarrow")
    calendar(f, dates, "day")
    e = pd.read_parquet(ebe)
    w = pd.read_parquet(water)
    for x in [e, w]:
        calendar(x, dates)
    assert (e.element_id == outlet).all() and (w.Elmt_ID == outlet).all()
    np.testing.assert_array_equal(e.runoff_volume, w["Outflow (m^3)"])
    np.testing.assert_array_equal(e.sediment_yield, f.outlet_kg)
    f["volume_m3"] = e.runoff_volume
    source = pq.ParquetFile(daily)
    assert source.schema_arrow.metadata[b"sediment_mode"] == b"hourly"
    assert source.metadata.num_rows == n * len(dates)
    beds = []
    start = 0
    prior = np.zeros(n)
    worst = 0.0
    for batch in source.iter_batches(batch_size=128 * n, use_threads=False):
        chunk = batch.to_pandas()
        days = len(chunk) // n
        ix = dates[start : start + days]
        calendar(chunk, ix.repeat(n))
        np.testing.assert_array_equal(
            chunk.wepp_id, np.tile(np.arange(outlet - n + 1, outlet + 1), days)
        )

        def field(col, chunk=chunk):
            v = chunk[col].to_numpy().reshape(-1, n)
            assert np.isfinite(v).all() and v.min() >= 0
            return v

        dep = field("bed_deposition_kg")
        rel = field("bed_remobilization_kg")
        bed = field("bed_storage_end_kg")
        local = np.vstack([prior, bed[:-1]]) + dep - rel - bed
        worst = max(worst, float(np.abs(local).max()))
        prior = bed[-1].copy()
        beds.extend(bed.sum(axis=1))
        for a, b in [
            ("deposited_kg", dep.sum(axis=1)),
            ("released_kg", rel.sum(axis=1)),
            ("outlet_kg", field("sediment_export_kg")[:, -1]),
        ]:
            np.testing.assert_allclose(f.loc[ix, a], b, rtol=1e-12, atol=1e-9)
        start += days
    f["bed_kg"] = beds
    f["opening_bed_kg"] = f.bed_kg.shift(fill_value=0)
    f["bed_change_kg"] = f.bed_kg.diff().fillna(f.bed_kg)
    f["susp_change_kg"] = f.closing_suspended_kg - f.opening_suspended_kg
    for col in [
        "hills_kg",
        "detached_kg",
        "opening_suspended_kg",
        "closing_suspended_kg",
        "volume_m3",
    ]:
        assert (f[col] >= 0).all() and np.isfinite(f[col]).all()
    np.testing.assert_array_equal(
        f.opening_suspended_kg, f.closing_suspended_kg.shift(fill_value=0)
    )
    error = (
        f.hills_kg + f.detached_kg - f.outlet_kg - f.bed_change_kg - f.susp_change_kg
    )
    auditrow = {
        "run": key,
        "days": len(f),
        "reach_days": n * len(f),
        "max_reach_bed_error_kg": worst,
        "max_network_error_kg": error.abs().max(),
        "total_network_error_kg": error.sum(),
        "max_class_error_kg": f.max_class_error_kg.max(),
        "max_reported_residual_kg": f.residual_kg.abs().max(),
        "final_bed_t": beds[-1] / 1000,
        "channel_sha256": sha(channel),
        "budget_sha256": sha(budget),
        "bed_sha256": sha(daily),
        "outlet_sha256": sha(ebe),
        "water_sha256": digest,
    }
    assert np.isfinite(error).all()
    print(key, worst, error.abs().max(), error.sum(), flush=True)
    return f, auditrow


def summarize(key, label, f, q=None, loads=None):
    r = {
        "run": key,
        "period": label,
        "days": len(f),
        "water_Mm3": f.volume_m3.sum() / 1e6,
    }
    for k in ["hills", "detached", "bed_change", "susp_change", "outlet"]:
        r[k + "_t"] = f[k + "_kg"].sum() / 1000
    # A fixed-source mass bound is meaningful only for an unbroken interval.
    if len(f) == (f.index[-1] - f.index[0]).days + 1:
        r["opening_loose_t"] = f.opening_bed_kg.iloc[0] / 1000
        r["opening_suspended_t"] = f.opening_suspended_kg.iloc[0] / 1000
        r["closing_loose_t"] = f.bed_kg.iloc[-1] / 1000
        r["closing_suspended_t"] = f.closing_suspended_kg.iloc[-1] / 1000
        r["available_t"] = (
            r["opening_loose_t"]
            + r["opening_suspended_t"]
            + r["hills_t"]
            + r["detached_t"]
        )
    if q is not None:
        r["gauge_Mm3"] = q.loc[f.index].sum() * 86400 / 1e6
        r["water_pct"] = 100 * r["water_Mm3"] / r["gauge_Mm3"]
    if loads is not None:
        r["observed_t"] = loads.loc[f.index].sum() / 1000
        r["mass_pct"] = 100 * r["outlet_t"] / r["observed_t"]
        r["modeled_mg_L"] = r["outlet_t"] / r["water_Mm3"]
        r["observed_mg_L"] = r["observed_t"] / r["gauge_Mm3"]
    return r


def locate_storage(case, loads, windows, budget):
    """Locate sinks using differences of daily stocks on continuous windows."""
    path = case / "out/interchange/sediment.channel.daily.parquet"
    f = pd.read_parquet(
        path, columns=["year", "julian", "wepp_id", "bed_storage_end_kg"]
    )
    bed = f.pivot(
        index=["year", "julian"], columns="wepp_id", values="bed_storage_end_kg"
    )
    bed.index = pd.date_range("1980-01-01", "2025-12-31")
    spans = [("all", loads.index[0], loads.index[-1])]
    spans.extend(
        (str(w.event), pd.Timestamp(w.start), pd.Timestamp(w.end))
        for w in windows.itertuples()
    )
    result = []
    for label, start, end in spans:
        opening = bed.loc[start - pd.Timedelta(days=1)] / 1000
        closing = bed.loc[end] / 1000
        delta = closing - opening
        rec = next(r for r in budget if r["run"] == "D10" and str(r["period"]) == label)
        np.testing.assert_allclose(
            delta.sum(), rec["bed_change_t"], atol=1e-9, rtol=1e-12
        )
        result.append(
            {
                "period": label,
                "start": start.date(),
                "end": end.date(),
                "gains_t": delta.clip(lower=0).sum(),
                "losses_t": -delta.clip(upper=0).sum(),
                "largest_gain_id": delta.idxmax(),
                "largest_gain_t": delta.max(),
                "largest_loss_id": delta.idxmin(),
                "largest_loss_t": -delta.min(),
                "top10_gain_t": delta.nlargest(10).sum(),
                "outlet_change_t": delta.loc[916],
            }
        )
    return result


def main(a, w, t, out):
    out.mkdir(exist_ok=True)
    q, loads, event, windows = score.observations()
    q = q.mean_m3_s
    assert len(loads) == 3925
    bw = pd.read_csv(D7 / "d7a/outputs.csv", index_col="run")
    d7daily = pd.read_csv(D7 / "d7a/daily.csv", parse_dates=["date"], index_col="date")
    rule = D7 / "d7b/blackwood"
    bw.loc["Rule", "outlet"] = pd.read_csv(rule / "closure.csv", index_col="model").at[
        "Rule", "outlet"
    ]
    d7daily["Rule"] = pd.read_csv(
        rule / "daily.csv", index_col="date", parse_dates=True
    ).Rule
    cedar = D7 / "d7b/factorial/results"
    ce = pd.read_csv(cedar / "closure.csv", index_col="model")
    flow = pd.read_csv(cedar / "daily.csv", parse_dates=["date"], index_col="date")
    summary, events, checks, annual, diagnostics = [], [], [], [], []
    for key, folder in [
        ("D10", "base"),
        ("P10", "previous"),
        ("S10", "standard"),
        ("D25", "D25"),
        ("Rule", "Rule"),
    ]:
        path = (
            w / "blackwood"
            if key == "Rule"
            else a / folder / "blackwood" / ("S-both" if key == "S10" else "D-both")
        )
        f, row = audit(path, key, 315, 916, "2025-12-31", bw.at[folder, "outlet"])
        checks.append(row)
        np.testing.assert_allclose(f.volume_m3 / 86400, d7daily[key], rtol=1e-9)
        g = f.loc[loads.index]
        stats, details = score.sediment(g.outlet_kg, loads, event, windows)
        diagnostics.append(dict(run=key, **stats))
        for label, mask in [
            ("all", event >= 0),
            ("events", event > 0),
            ("outside", event == 0),
            ("Feb-Mar 1986", event.isin([22, 23])),
            ("other events", (event > 0) & ~event.isin([22, 23])),
        ]:
            rec = summarize(key, label, g[mask], q, loads)
            suffix = {"all": "_t", "events": "_events_t", "outside": "_outside_t"}.get(
                label
            )
            if suffix:
                np.testing.assert_allclose(
                    rec["outlet_t"], stats["sim" + suffix], rtol=1e-12
                )
                np.testing.assert_allclose(
                    rec["observed_t"], stats["obs" + suffix], rtol=1e-12
                )
            summary.append(rec)
        matched = [
            i
            for i, group in g.groupby(event)
            if i and group.volume_m3.sum() >= q.loc[group.index].sum() * 86400
        ]
        summary.append(
            summarize(key, "water at least observed", g[event.isin(matched)], q, loads)
        )
        for r in details.itertuples():
            rec = summarize(key, r.event, g.loc[r.start : r.end], q, loads)
            np.testing.assert_allclose(rec["outlet_t"] * 1000, r.modeled_kg)
            rec.update(start=r.start, end=r.end, band=r.band)
            events.append(rec)
        for year, frame in g.groupby(g.index.year):
            annual.append(summarize(key, year, frame, q, loads))
        if key == "D10":
            storage = locate_storage(path, loads, windows, summary + events)
    for key, folder in [("A", "map"), ("C", "half"), ("G", "both")]:
        f, row = audit(
            (w if key == "A" else t) / folder,
            key,
            371,
            1235,
            "2003-12-31",
            ce.at[folder, "outlet"],
        )
        checks.append(row)
        np.testing.assert_allclose(f.volume_m3 / 86400, flow[folder], rtol=1e-10)
        g = f.loc["1982":"2002"]
        summary.append(summarize(key, "1982–2002", g, flow.obs))
        for year, frame in g.groupby(g.index.year):
            annual.append(summarize(key, year, frame, flow.obs))
        for date in ("1994-10-27", "1999-11-25"):
            ix = pd.date_range(pd.Timestamp(date) - pd.Timedelta(days=3), periods=7)
            summary.append(summarize(key, date, g.loc[ix], flow.obs))
    for name, rows in [
        ("budget", summary),
        ("events", events),
        ("audit", checks),
        ("years", annual),
        ("scores", diagnostics),
        ("storage", storage),
    ]:
        pd.DataFrame(rows).to_csv(
            out / (name + ".csv"), index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
