"""Verify donor debits and receiving volumes at the hourly soil boundary."""

import argparse
import io
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ["hill", "ofe", "model"]
SCHEMA = {
    "A": "hill model ofe area before after fin funded deep lat ret es ep carry plant net interception direct_in direct_out width length entered",
    "P": "hill model ofe hour area input incoming return_in deep lat ret wet unsupported mask storage local",
    "W": "hill ofe before after opening closing transit_in transit_out intake outflow et",
}


def parse(work, include_d):
    text = {k: io.StringIO() for k in SCHEMA}
    for mode in ["standard", "distributed"] if include_d else ["standard"]:
        for h in range(1, 602):
            lines = (work / f"trace/{mode}/{h}.log").read_text().splitlines()
            assert lines[-1].startswith("END,")
            for line in lines:
                if line[1:2] == "," and line[0] in text:
                    text[line[0]].write(str(h) + line[1:] + "\n")
    items = []
    for name, buf in text.items():
        buf.seek(0)
        if not buf.getvalue():
            items.append(None)
            continue
        t = pd.read_csv(buf, names=SCHEMA[name].split())
        assert np.isfinite(t.select_dtypes("number")).all().all()
        items.append(t)
    return items


def save(df, path):
    df.to_csv(path, index=False, float_format="%.12g")


def native(work, out):
    rows = [
        s[6:].split()
        for s in (work / "native/trace").read_text().splitlines()
        if s.startswith("TRACE ")
    ]
    x = pd.DataFrame(
        rows,
        columns=[
            "year",
            "day",
            "ofe",
            "hour",
            "fin_m",
            "lateral_m",
            "layer",
            "before_m",
            "after_m",
            "ul_m",
            "supported",
        ],
    ).astype(float)
    assert len(x) == 192 and x.day.eq(139).all() and x.year.eq(2005).all()
    x["draw_mm"] = (x.before_m - x.after_m) * 1000
    x["excluded_mm"] = x.draw_mm * (1 - x.supported)
    assert x.draw_mm.min() >= 0
    g = x.groupby(["ofe", "hour"])
    np.testing.assert_allclose(
        g.draw_mm.sum(), g.lateral_m.first() * 1000, atol=0.00002, rtol=0.0
    )
    print("H417 native", x.groupby("ofe")[["draw_mm", "excluded_mm"]].sum())
    save(x, out / "native417.csv")


def shallow(p, out):
    # Only bit 0 set guarantees the top layer was the only possible donor.
    active = p[p.model.isin(["S", "D"]) & p.lat.gt(0)].copy()
    active["top_only"] = active["mask"].eq(1)
    by_hill = active.groupby(["model", "hill", "top_only"]).agg(
        hours=("lat", "size"), gross_lateral_m3=("lateral_out_m3", "sum")
    )
    save(by_hill.reset_index(), out / "shallow.csv")


def analyze(work, out, include_d):
    e = pd.read_csv(work / "event.csv")
    e["toe"] = e.ofe == e.n
    e["single"] = e.n == 1
    e["lateral_toe_m3"] = e.lateral_m3.where(e.toe, 0)
    e["abs_link_m3"] = e.link_error_m3.abs()
    e["soil_gain_m3"] = (e.closing_soil_mm - e.opening_soil_mm) * e.area_m2 / 1000
    for field in ("opening_swe", "opening_soil", "liquid", "et", "deep"):
        e[field + "_m3"] = e[field + "_mm"] * e.area_m2 / 1000
    save(
        e.groupby(["model", "single"])
        .sum(numeric_only=True)
        .filter(regex="_m[23]$")
        .reset_index(),
        out / "groups.csv",
    )
    a, p, w = parse(work, include_d)
    # Recover the exact binary areas from Rust's shortest f32 decimal display.
    for frame in (a, p):
        frame["area"] = frame.area.astype("float32").astype(float)
    assert not a.duplicated(KEYS).any() and not p.duplicated(KEYS + ["hour"]).any()
    assert (a.groupby("model").size() == 2335).all()
    assert p.hour.between(1, 24).all() and p.groupby(KEYS).size().eq(24).all()
    assert (p.loc[~p.model.isin(["B", "UB"]), "unsupported"] == 0.0).all()
    n = e[e.model == "S"][["hill", "ofe", "n"]]
    a = a.merge(n, on=["hill", "ofe"], validate="many_to_one")
    a["toe"] = a.ofe == a.n
    a["single"] = a.n == 1
    a["place"] = np.select(
        [a.single, a.toe, a.ofe == 1], ["single", "toe", "first"], default="middle"
    )
    a["gain"] = a.after - a.before
    opening = e[e.model.isin(["S", "D"])].set_index(KEYS).opening_carry_mm
    ref = a[KEYS].copy()
    ref["model"] = ref.model.where(ref.model == "D", "S")
    a["old_carry"] = opening.reindex(pd.MultiIndex.from_frame(ref)).to_numpy() / 1000
    assert a.old_carry.notna().all()
    # EVAPPM puts evaporated residue water into Es. Only net soil withdrawals enter this balance.
    a["soil_et"] = a.es + a.ep + a.carry - a.interception - a.old_carry
    a["deficit"] = (-a.fin).clip(lower=0)
    a["unfunded"] = (a.deficit - a.funded).clip(lower=0)
    p["lateral_in_m3"] = p.incoming - p.return_in
    p["lateral_out_m3"] = p.lat * p.area
    p["return_out_m3"] = p.ret * p.area
    p["negative"] = (-p.input).clip(lower=0)
    sums = (
        p.groupby(KEYS)[
            ["lateral_in_m3", "return_in", "unsupported", "input", "negative", "local"]
        ]
        .sum()
        .reset_index()
    )
    a = a.merge(sums, on=KEYS, validate="one_to_one")
    a["balance"] = a.input - a.gain - a.deep - a.soil_et - a.lat - a.ret
    for name in [
        "before",
        "after",
        "gain",
        "soil_et",
        "deep",
        "lat",
        "ret",
        "unsupported",
        "local",
        "input",
        "deficit",
        "funded",
        "unfunded",
        "negative",
        "net",
        "balance",
    ]:
        a[name + "_m3"] = a[name] * a.area
    a["lat_toe_m3"] = a.lat_m3.where(a.toe, 0)
    a["ret_toe_m3"] = a.ret_m3.where(a.toe, 0)
    a["ret_inside_m3"] = a.ret_m3.where(~a.toe, 0)
    a["direct_toe_m3"] = (a.direct_out * a.width).where(a.toe, 0)
    a["affected"] = a.unsupported > 0
    a["negative_fin"] = a.deficit > 0
    b = a[a.model.isin(["S", "D"])].merge(e, on=KEYS, validate="one_to_one")
    check = []
    for model, g in b.groupby("model"):
        q = p[p.model == model].sort_values(["hill", "hour", "ofe"])
        previous = q.groupby(["hill", "hour"])
        error = q.lateral_in_m3 - previous.lateral_out_m3.shift(fill_value=0.0)
        row = {
            "model": model,
            "links": len(q[q.ofe > 1]),
            "max_link_m3": error.abs().max(),
            "sum_abs_link_m3": error.abs().sum(),
            "max_soil_balance_mm": 1000 * g.balance.abs().max(),
            "sum_balance_m3": g.balance_m3.sum(),
            "max_toe_surface_m3": (g.toe_surface_m3 - g.direct_toe_m3 - g.ret_toe_m3)
            .abs()
            .max(),
            "max_lateral_m3": (g.lateral_m3 - g.lat_m3).abs().max(),
            "max_closing_mm": (g.after * 1000 - g.closing_soil_mm).abs().max(),
            "max_opening_mm": (g.before * 1000 - g.opening_soil_mm).abs().max(),
        }
        if model == "S":
            row["max_return_link_m3"] = (
                (q.return_in - previous.return_out_m3.shift(fill_value=0.0)).abs().max()
            )
        check.append(row)
    print("Checks", check)
    save(pd.DataFrame(check), out / "checks.csv")
    fields = [
        "negative_fin",
        "affected",
        "unfunded_m3",
        "deficit_m3",
        "negative_m3",
        "input_m3",
        "net_m3",
        "lateral_in_m3",
        "lat_m3",
        "lat_toe_m3",
        "unsupported_m3",
        "ret_inside_m3",
        "ret_toe_m3",
        "direct_toe_m3",
        "gain_m3",
        "soil_et_m3",
        "deep_m3",
        "balance_m3",
    ]
    agg = a.groupby("model")[fields].sum()
    print(agg.T.round(3).to_string())
    save(agg.reset_index(), out / "matched.csv")
    save(
        a.groupby(["model", "place"])[fields].sum().reset_index(), out / "positions.csv"
    )
    save(a.sort_values(KEYS), work / "ofe.csv")
    shallow(p, out)
    save(p, work / "hourly.csv")
    save(p[p.hill.isin([417, 90, 72, 341, 7])], out / "examples.csv")
    save(a[a.hill.isin([417, 90, 72, 341, 7])], out / "example-days.csv")
    base = p[p.model == "S"][["hill", "ofe", "hour", "mask"]].rename(
        columns={"mask": "actual"}
    )
    pair = p[p.model.isin(["U", "B", "UB", "R", "Z"])].merge(
        base, on=["hill", "ofe", "hour"], validate="many_to_one"
    )
    diff = pair[pair.actual != pair["mask"]].groupby(KEYS).hour.min()
    save(
        diff.groupby("model").value_counts().rename("ofes").reset_index(),
        out / "first-change.csv",
    )
    print("Changed masks", diff.groupby("model").size().to_dict())
    if w is not None:
        g = a[a.model == "D"].merge(w, on=["hill", "ofe"], validate="one_to_one")
        g["surface_change_m3"] = (g.closing - g.opening) * g.area
        g["transit_change_m3"] = g.transit_out - g.transit_in
        g["surface_residual_m3"] = (
            g.net_m3
            + g.intake
            - g.entered * g.area
            + g.ret_m3
            - g.outflow
            - g.surface_change_m3
        )
        g["crossing_m3"] = (
            g.groupby("hill").outflow.shift(fill_value=0.0)
            - g.intake
            - g.transit_change_m3
        )
        g["opening_surface_m3"] = g.opening * g.area
        g["closing_surface_m3"] = g.closing * g.area
        g["toe_m3"] = g.outflow.where(g.toe, 0)
        print(
            g[
                [
                    "surface_change_m3",
                    "transit_change_m3",
                    "surface_residual_m3",
                    "crossing_m3",
                ]
            ].agg(["sum", "min", "max"])
        )
        save(
            g[
                [
                    "hill",
                    "ofe",
                    "surface_change_m3",
                    "transit_change_m3",
                    "surface_residual_m3",
                    "crossing_m3",
                    "intake",
                    "outflow",
                    "opening_surface_m3",
                    "closing_surface_m3",
                    "transit_in",
                    "transit_out",
                    "toe_m3",
                ]
            ],
            out / "surface.csv",
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--standard-only", action="store_true")
    args = ap.parse_args()
    native(args.work, args.out)
    analyze(args.work, args.out, not args.standard_only)
