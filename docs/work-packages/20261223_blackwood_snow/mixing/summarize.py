"""Derive paired annual-block intervals and empirical controls from station trials."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from mixing import HERE, KEYS, MAIN, SITES


class Intervals:
    def __init__(self, z):
        self.years = np.sort(z.year.unique())
        n = len(self.years)
        self.counts = np.random.default_rng(20261225).multinomial(
            n, np.full(n, 1 / n), 10000
        )

    def estimate(self, value, year):
        # Match stations, diagnostic alternatives and event dates in each draw.
        assert year.isin(self.years).all() and value.notna().all()
        blocks = (
            value.groupby(year).agg(["sum", "size"]).reindex(self.years, fill_value=0)
        )
        total, n = (self.counts @ blocks.to_numpy()).T
        return np.quantile(total[n > 0] / n[n > 0], [0.025, 0.975])


def subsets(z):
    dry = z[z.dry]
    gain = z[z.gain]
    spring = dry[dry.month.isin([3, 4])]
    cold = gain[gain.cold]
    flat = spring[spring.ds == 0]
    yield from {
        "gain": gain,
        "cold": cold,
        "cold_no_melt": cold[cold["melt"] == 0],
        "cold_gauge": cold[cold.ds <= cold.gauge],
        "excess": gain[gain.ds > gain.gauge],
        "within": gain[gain.ds <= gain.gauge],
        "gain_V": gain[gain.verified],
        "dry": dry,
        "dry_V": dry[dry.verified],
        "flat": dry[dry.ds == 0],
        "spring": spring,
        "spring_V": spring[spring.verified],
        "spring_flat": flat,
        "spring_flat_no_melt": flat[flat["melt"] == 0],
        "spring_loss": spring[spring.ds < 0],
        "spring_rise": spring[spring.ds > 0],
        "spring_nonincreasing": spring[spring.ds <= 0],
    }.items()


def days(z, ci, full):
    for label, x in subsets(z):
        if not full and label not in ("gain", "cold", "dry", "spring"):
            continue
        cols = [
            "change",
            "raw",
            "add",
            "settle",
            "loss",
            "fixed",
            "one",
            "warm",
            "split",
            "neutral",
            "err",
            "split_err",
            "mae",
            "split_mae",
        ]
        if full:
            cols += ["early", "late", "even"]
        low, high = ci.estimate(x.err * 100, x.year)
        yield dict(
            group=label,
            days=len(x),
            years=x.year.nunique(),
            **(100 * x[cols].mean()).to_dict(),
            err_low=low,
            err_high=high,
            unchanged=(x.change == 0).sum(),
        )


def spell_data(z, ci):
    endpoints = z[z.length == z.day]
    for name, x in [
        ("gain", endpoints[endpoints.gain]),
        ("dry", endpoints[endpoints.dry]),
    ]:
        low, high = ci.estimate(x.drift * 100, x.year)
        yield {
            "group": name,
            "n": len(x),
            "bias": 100 * x.drift.mean(),
            "low": low,
            "high": high,
            "mae": 100 * x.drift.abs().mean(),
        }
    # Compare first with last at equal spell weights and common endpoints.
    dry = z[z.dry].copy()
    dry["spring"] = dry.month.isin([3, 4])
    for name, x in [("spring", dry), ("after_gain", dry[dry.event.notna()])]:
        g = x.groupby(["site", "spell"])
        a = g.first()
        pick = (a.length > 1) & g.spring.all()
        a = a[pick]
        b = g.last()[pick]
        for k, error in [
            ("first", a.err),
            ("last", b.err),
            ("last_minus_first", b.err - a.err),
            ("carried", b.drift),
        ]:
            low, high = ci.estimate(error * 100, a.year)
            yield {
                "group": name + "_" + k,
                "n": len(a),
                "bias": 100 * error.mean(),
                "low": low,
                "high": high,
                "mae": 100 * error.abs().mean(),
            }


def events(z):
    linked = z[z.event.notna()].copy()
    linked["within"] = linked.dry | (linked.ds <= linked.gauge)
    linked["freezing"] = linked.dry | linked.cold
    g = linked.groupby(["site", "event"])
    a = g.agg(
        start=("date", "first"),
        end=("date", "last"),
        year=("year", "first"),
        gains=("gain", "sum"),
        dry_days=("dry", "sum"),
        within=("within", "all"),
        cold=("freezing", "all"),
        initial_swe=("s0", "first"),
        initial_depth=("d0", "first"),
    )
    assert (a.gains + a.dry_days == (a.end - a.start).dt.days + 1).all()
    ends = linked[linked.day == linked.length].set_index(["site", "event"])
    for label, k in [("gain", False), ("end", True)]:
        x = ends[ends.dry == k]
        assert x.index.is_unique and x.index.sort_values().equals(a.index)
        for name in ["d1", "bulk", "layer", "s1", "raw1", "raw_s1"]:
            a[label + "_" + name] = x[name]
    return a.reset_index()


def summarize_events(a, ci):
    for site, at in [("all", a), *a.groupby("site")]:
        controls = [
            ("all", at),
            ("cold", at[at.cold]),
            ("within", at[at.within]),
            ("both", at[at.within & at.cold]),
        ]
        for name, x in controls:
            bulk = (x.gain_bulk - x.gain_d1) * 100
            split = (x.gain_layer - x.gain_d1) * 100
            final = (x.end_bulk - x.end_d1) * 100
            alt = (x.end_layer - x.end_d1) * 100
            for stage, e, f in [
                ("gain", bulk, split),
                ("dry_change", final - bulk, alt - split),
                ("end", final, alt),
            ]:
                delta = f.abs() - e.abs()
                low, high = ci.estimate(delta, x.year)
                yield {
                    "site": site,
                    "group": name,
                    "stage": stage,
                    "n": len(x),
                    "years": x.year.nunique(),
                    "bulk_bias": e.mean(),
                    "split_bias": f.mean(),
                    "bulk_mae": e.abs().mean(),
                    "split_mae": f.abs().mean(),
                    "delta": delta.mean(),
                    "low": low,
                    "high": high,
                    "better": (delta < 0).sum(),
                    "worse": (delta > 0).sum(),
                }


def assumptions(z, ci):
    ends = z[z.dry & z.event.notna() & (z.day == z.length)]
    for label, q in [("all", ends), ("both", ends[ends.within & ends.cold])]:
        for name in ["baseline", "surface", "early", "even", "late"]:
            prefix = "" if name in ["baseline", "surface"] else name + "_"
            one = (q[prefix + "bulk"] - q.d1).abs() * 100
            layer = (
                q["surface" if name == "surface" else prefix + "layer"] - q.d1
            ).abs() * 100
            low, high = ci.estimate(layer - one, q.year)
            yield {
                "group": label,
                "trial": name,
                "n": len(q),
                "bulk": one.mean(),
                "layer": layer.mean(),
                "delta": (layer - one).mean(),
                "low": low,
                "high": high,
            }


def paired(df):
    for (case, site), z in df.groupby(["case", "site"]):
        keys = ["date", "dry"]
        d = z[z["mode"] == "D"].set_index(keys)
        s = z[z["mode"] == "S"].set_index(keys)
        both = d.index.intersection(s.index)
        diff = (
            d.loc[both, ["raw", "one", "split", "temp"]]
            - s.loc[both, ["raw", "one", "split", "temp"]]
        ).abs()
        checks = {}
        if case == MAIN:
            for target in ["bulk", "layer"]:
                u = d[target].dropna()
                v = s[target].dropna()
                assert u.index.equals(v.index)
                checks["max_event_" + target + "_mm"] = 1000 * (u - v).abs().max()
        yield dict(
            **checks,
            case=case,
            site=site,
            shared=len(both),
            only_d=len(d) - len(both),
            only_s=len(s) - len(both),
            max_raw_mm=1000 * diff.raw.max(),
            max_one_mm=1000 * diff.one.max(),
            max_split_mm=1000 * diff.split.max(),
            max_temp_c=diff.temp.max(),
            max_date=diff.one.idxmax()[0].date(),
        )


def save(rows, name):
    pd.DataFrame(rows).to_csv(HERE / (name + ".csv"), index=False, float_format="%.10g")


if __name__ == "__main__":
    all_data = pd.read_parquet(Path(sys.argv[1]) / "pairs.parquet")
    df = all_data[all_data.shift_days == 0]
    assert set(df.case) == set(KEYS) and set(df.site) == set(SITES.index)
    z = df[(df["mode"] == "D") & (df.case == MAIN)]
    ci = Intervals(z)
    rows = []
    for (case, mode, shift), x in all_data.groupby(["case", "mode", "shift_days"]):
        for site, v in [("all", x), *x.groupby("site")]:
            primary = case == MAIN and mode == "D" and shift == 0
            if not primary and site != "all":
                continue
            for row in days(v, ci, primary):
                rows.append(
                    dict(site=site, case=case, mode=mode, shift_days=shift, **row)
                )
    save(rows, "days")
    save(paired(df), "paired")
    save(spell_data(z, ci), "spells")
    a = events(z)
    save(a, "events")
    linked = z.merge(
        a[["site", "event", "cold", "within"]],
        on=["site", "event"],
        suffixes=("_day", ""),
    )
    save(assumptions(linked, ci), "assumptions")
    save(summarize_events(a, ci), "contrasts")
    for key, part in [("month", z), ("day", z[z.dry & z.month.isin([3, 4])])]:
        group = part.groupby(["dry", key])
        summary = (
            100 * group[["change", "raw", "one", "split", "warm", "err", "mae"]].mean()
        )
        summary["n"] = group.size()
        save(summary.reset_index(), key)
