"""H572 attribution and checks on the loss of sensitivity to upper-horizon tuning."""

import pandas as pd
from common import SITES, dest, run, save

h = pd.read_csv(dest / "hours-mm.csv")
x = h[(h.hill == 572) & (h.day < 139)]
z = x.pivot(index=["day", "hour"], columns="model", values="input")
assert len(z) == 720 and (z.max(axis=1) == z.min(axis=1)).all()
q = h[(h.hill == 572) & (h.day == 139)]
tr = pd.read_csv(dest / "trace-check.csv")
assert tr[tr.hill.eq(572) & tr.model.isin(["C10", "C25"])].trace_sha256.nunique() == 1
records = []
for m, v in x.groupby("model"):
    e = q[q.model.eq(m)].set_index("hour")
    at = e.loc[13]
    mid = e.loc[1]
    row = {
        "model": m,
        "day1_top_mm": v.top200.iloc[0],
        "day1_lower_mm": v.lower.iloc[0],
        "prior_input_mm": v.input.sum(),
        "prior_net_into_l3_mm": v.net_down2.sum(),
        "prior_lateral_mm": v.lateral.sum(),
        "midnight_top_mm": mid.top200,
        "midnight_lower_mm": mid.lower,
        "pulse_top_mm": at.top200,
        "pulse_lower_mm": at.lower,
        "pulse_input_mm": at.input,
        "pulse_l2_up_mm": at.up2,
        "pulse_l2_down_mm": at.down2,
        "h14_l2_down_mm": e.loc[14, "down2"],
        "lateral_mm": e.lateral.sum(),
        "peak_hourly_lateral_mm": e.lateral.max(),
        "drainage_hours": (e.lateral > 0).sum(),
        "shallow_mm": e.surface_donor.sum(),
        "bottom_mm": e.bottom_donor.sum(),
    }
    records.append(row)
save(pd.DataFrame(records), "h572-summary")
sw = pd.read_csv(dest / "swaps.csv")
assert len(sw) == 192
save(
    sw.query("start==13")
    .groupby(["ratio", "profile", "input_source", "rule"])[
        ["shallow_mm", "bottom_mm", "lateral_mm", "return_mm", "deep_mm"]
    ]
    .sum()
    .reset_index(),
    "swaps-total",
)


# The archived pass contains hillslope endpoint delivery and sediment. Compare its
# bytes separately from integrated volumes so no numerical tolerance masks changes.
def sensitivity():
    soils = []
    for j in range(1, 602):
        a = (run("D10") / f"runs/p{j}.sol").read_bytes().splitlines()
        k = [
            float(v[3])
            for s in a
            if len(v := s.partition(b"#")[0].split()) == 11 and v[0][:1].isdigit()
        ]
        assert k and set(k) <= {1.0, 10.0}
        cat = "mixed" if len(set(k)) > 1 else "all-10" if k[0] == 10 else "all-1"
        soils.append(
            {
                "hill": j,
                "category": cat,
                "ratio10": k.count(10.0),
                "ratio1": k.count(1.0),
                "area_m2": SITES.at[j, "sum"],
            }
        )
    g = pd.DataFrame(soils).set_index("hill")
    assert g.ratio10.sum() == 6901 and g.ratio1.sum() == 3085
    for prefix in ["D", "C"]:
        t = []
        for m in [prefix + "10", prefix + "25"]:
            sha = pd.read_csv(dest / f"passes-{m}.csv").set_index("hill").hbp_sha256
            cols = ["lateral_m3", "surface_m3", "supply_m3"]
            d = pd.read_csv(dest / f"hill-water-{m}.csv").set_index(["period", "hill"])[
                cols
            ]
            t.append((sha, d))
        g[prefix + "_identical"] = t[0][0].eq(t[1][0])
        assert g[g.category == "all-1"][prefix + "_identical"].all()
        delta = t[1][1] - t[0][1]
        for name in ["annual", "Apr-Jul", "event", "week"]:
            for col in cols:
                g[f"{prefix}_{name}_{col}"] = delta.loc[name, col]
    save(g.reset_index(), "anisotropy-hills")
    rows = []
    for name, part in [("all", g), *g.groupby("category")]:
        for prefix in ["D", "C"]:
            identical = part[prefix + "_identical"]
            w = {
                "group": name,
                "solver": prefix,
                "hills": len(part),
                "identical": identical.sum(),
                "hills_pct": 100 * identical.mean(),
                "identical_area_pct": 100
                * part.area_m2[identical].sum()
                / part.area_m2.sum(),
            }
            for col in [
                "annual_lateral_m3",
                "Apr-Jul_lateral_m3",
                "annual_surface_m3",
                "Apr-Jul_supply_m3",
                "event_lateral_m3",
            ]:
                w["net_" + col] = part[prefix + "_" + col].sum()
                w["sum_abs_" + col] = part[prefix + "_" + col].abs().sum()
            rows.append(w)
    save(pd.DataFrame(rows), "sensitivity")


sensitivity()
