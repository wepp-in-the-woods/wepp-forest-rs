"""Read all dates before slicing windows. HBP is authoritative for terminal volumes."""

import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from replay import load, put, sha

calendar = pd.date_range("1980-01-01", "2003-12-31")
dates = load("events").query("autumn").reset_index(drop=True)
idx = dates.first_index.to_numpy()[:, None] - 1 + np.arange(7)
assert len(np.unique(idx)) == 161
evaluation = calendar.year >= 1982
sept = evaluation & (calendar.month == 9)


def get(wat, ids):
    return duckdb.sql(f"""select wepp_id hill,sim_day_index t,OFE j,Area,RM,P,Q,SubRIn,latqcc,Dp,Ep,Es,Er,SoilWaterTotal,ProfilePorosityCap,ProfileFCStore,ProfileWPStore
 from '{wat}' where wepp_id in ({",".join(map(str, ids))}) order by hill,t,j""").df()


def reduce_arm(work, gw, arm, archive=False):
    dest = work / "results"
    r = pd.read_csv(dest / "ofes.csv")
    decks = pd.read_csv(dest / "decks.csv").set_index("hill")
    output = gw / "full/Map/output" if archive else work / arm
    ids = sorted(r.hill.unique())
    file = output / "interchange/H.wat.parquet"
    summary = []
    days = []
    local = []
    annual = []
    checks = []
    if not archive:
        log = re.sub(r"\{[^{}\n]*\}\n?", "", (work / (arm + ".log")).read_text())
        for key in ["surface", "soil", "link", "lateral", "hill"]:
            records = re.findall(
                r"balance="
                + key
                + r" days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
                log,
            )
            assert len(records) == len(ids), (arm, key, len(records))
            n, drift, peak, bound = np.array(records, float).T
            assert (n == len(calendar)).all() and (abs(peak) <= bound).all()
            checks.append(
                {
                    "arm": arm,
                    "ledger": key,
                    "hills": len(n),
                    "max_peak_m3": max(abs(peak)),
                    "max_drift_m3": max(abs(drift)),
                }
            )
        put(pd.DataFrame(checks), dest / f"audit_{arm}.csv")
    x = get(file, ids)
    reference = pd.read_csv(gw / "full/Map/verified.csv").set_index("hill")
    for i, b in x.groupby("hill"):
        g = r[r.hill.eq(i)]
        hbp = sha(output / f"H{i}.hbp")
        same = hbp == reference.loc[i, "new_sha256"]
        if arm == "A" or decks.loc[i, "values_changed"] == 0:
            assert same, (arm, i)
        n = len(g)
        assert np.array_equal(
            b.t.values, np.repeat(np.arange(1, 8767), n)
        ) and np.array_equal(b.j.values, np.tile(np.arange(1, n + 1), 8766))

        def values(key, b=b, n=n):
            return b[key].to_numpy(dtype=float).reshape(-1, n)

        area = values("Area")[0]
        np.testing.assert_allclose(area, g.area_m2, rtol=1e-10)
        total = area.sum()
        assert np.min(values("SoilWaterTotal")) >= 0
        path = output / f"interchange/H{i}.recharge.parquet"
        p = pd.read_parquet(path)
        assert np.array_equal(p.date.values, calendar.date) and p.tile_m3.eq(0).all()
        assert (p[["surface_m3", "lateral_m3", "bottom_drainage_m3"]] >= 0).all().all()
        q = p.surface_m3.to_numpy() * 1000 / total
        lateral = p.lateral_m3.to_numpy() * 1000 / total
        basal = p.bottom_drainage_m3.to_numpy() * 1000 / total
        weights = area / total
        soil = values("SoilWaterTotal")
        rm = values("RM")
        et = values("Ep") + values("Es") + values("Er")
        incoming = values("SubRIn")
        transfers = (
            incoming[:, 1:] * area[1:] - values("latqcc")[:, :-1] * area[:-1]
        ) / 1000
        differences = np.column_stack(
            [
                q - values("Q")[:, -1],
                lateral - values("latqcc")[:, -1] * weights[-1],
                basal - values("Dp") @ weights,
            ]
        )
        if arm == "A":
            np.testing.assert_allclose(
                values("ProfilePorosityCap").min(axis=0), g.sat_mm, rtol=1e-10
            )
        # H.wat omits mobile surface stocks. Use native component checks for closure.
        cap = values("ProfilePorosityCap")[0]
        water = soil @ weights
        daily = {
            "surface": q,
            "lateral": lateral,
            "recharge": basal,
            "liquid": rm @ weights,
            "et": et @ weights,
            "soil": water,
        }
        for year in range(1982, 2004):
            mask = calendar.year == year
            annual.append(
                dict(
                    hill=i,
                    year=year,
                    **{k: z[mask].sum() for k, z in daily.items() if k != "soil"},
                    september=water[mask & sept].mean(),
                )
            )
        s = {
            "hill": i,
            "area_m2": total,
            "hbp_sha256": hbp,
            "hbp_identical": same,
            "capacity": cap @ weights,
            "fc": values("ProfileFCStore")[0] @ weights,
            "wp": values("ProfileWPStore")[0] @ weights,
            "september": water[sept].mean(),
            "max_link_m3": np.abs(transfers).max(initial=0),
            "max_handoff_mm": np.abs(differences).max(),
            "sum_handoff_mm": np.max(abs(differences.sum(axis=0))),
        }
        for k, z in daily.items():
            if k != "soil":
                s[k + "_annual"] = z[evaluation].sum() / 22
        summary.append(s)
        days.append(
            pd.DataFrame(
                dict(
                    hill=i,
                    date=calendar[idx.ravel()].strftime("%Y-%m-%d"),
                    event=np.repeat(dates.date, 7),
                    **{k: z[idx].ravel() for k, z in daily.items()},
                )
            )
        )
        for j in range(n):
            local.append(
                pd.DataFrame(
                    {
                        "hill": i,
                        "ofe": j + 1,
                        "event": dates.date,
                        "capacity": cap[j],
                        "opening": soil[idx[:, 0] - 1, j],
                        "closing": soil[idx[:, -1], j],
                        "arrival": incoming[idx, j].sum(axis=1),
                        "departure": values("latqcc")[idx, j].sum(axis=1),
                        "liquid": rm[idx, j].sum(axis=1),
                        "basal": values("Dp")[idx, j].sum(axis=1),
                        "et": et[idx, j].sum(axis=1),
                    }
                )
            )
    assert len(summary) == len(ids)
    for name, frame in [
        ("histories", pd.DataFrame(summary)),
        ("days", pd.concat(days)),
        ("local", pd.concat(local)),
        ("annual", pd.DataFrame(annual)),
    ]:
        print(arm, name, len(frame), flush=True)
        put(frame, dest / f"{name}_{arm}.csv")
    print(
        pd.DataFrame(summary)[["max_link_m3", "max_handoff_mm", "sum_handoff_mm"]].max()
    )
    print("pass identical", sum(k["hbp_identical"] for k in summary))


def compare(work):
    dest = work / "results"

    def read(name):
        return pd.read_csv(dest / (name + ".csv"))

    def paired(name, keys):
        a, b = (read(name + "_" + arm).set_index(keys) for arm in "AB")
        assert a.index.equals(b.index)
        return a.add_suffix("_A").join(b.add_suffix("_B"))

    decks = read("decks").set_index("hill")
    h = paired("histories", ["hill"]).join(
        decks[["role", "values_changed", "labels_changed"]]
    )
    daily = paired("days", ["hill", "event", "date"])
    grouped = daily.groupby(level=[0, 1])
    events = grouped.sum().drop(columns=["soil_A", "soil_B"])
    for arm in "AB":
        events["peak_" + arm] = grouped["surface_" + arm].max()
        events["quick_" + arm] = events["surface_" + arm] + events["lateral_" + arm]
        h["autumn_" + arm] = events["quick_" + arm].groupby(level=0).sum()
        h["surface_" + arm] = events["surface_" + arm].groupby(level=0).sum()
        h["lateral_" + arm] = events["lateral_" + arm].groupby(level=0).sum()
    for frame in [events, h]:
        for f in list(frame.columns):
            if f.endswith("_A") and not f.startswith("hbp"):
                frame["d_" + f[:-2]] = frame[f[:-2] + "_B"] - frame[f]
    for frame in [h, events]:
        z = frame.loc[
            frame.index.get_level_values("hill").isin(
                decks.index[decks.values_changed == 0]
            )
        ]
        assert (z.filter(regex="^d_") == 0).all().all()
    put(events.reset_index(), dest / "events.csv")
    put(h.reset_index(), dest / "paired.csv")
    x = read("boundaries").query("entry").copy()
    loc = paired("local", ["hill", "ofe", "event"])
    means = loc.groupby(level=[0, 1]).mean()
    x = x.join(means, on=["hill", "ofe"])
    # Attribute arrivals to each receiving area once, keeping repeated contacts distinct.
    x["received_m3"] = x.arrival_A * x.area_m2 / 1000
    x["source_mm"] = x.received_m3 * 1000 / x.upslope_m2
    x["channel_mid_m"] = (x.channel_min_m + x.channel_max_m) / 2
    x["d_arrival"] = x.arrival_B - x.arrival_A
    x["d_opening"] = x.opening_B - x.opening_A
    x["hill_weight"] = 1 / x.groupby("hill").hill.transform("size")
    put(x, dest / "contacts.csv")
    summary = []
    for key in ["shape", "mode", "terminal", "role"]:
        for group, g in list(x.groupby(key)) + ([("all", x)] if key == "role" else []):
            for label, weight in [
                ("receiver_area", g.area_m2),
                ("hill", 1 / g.groupby("hill").hill.transform("size")),
            ]:
                fields = [
                    "arrival_A",
                    "arrival_B",
                    "received_m3",
                    "source_mm",
                    "mapped_rock",
                    "upslope_m2",
                    "mean_grade",
                    "grade_change_pp",
                    "toe_to_channel_m",
                    "d_opening",
                ]
                summary.append(
                    dict(
                        variable=key,
                        group=group,
                        hills=g.hill.nunique(),
                        contacts=len(g),
                        weight=label,
                        **{f: np.average(g[f], weights=weight) for f in fields},
                    )
                )
    put(pd.DataFrame(summary), dest / "groups.csv")
    corrs = []
    for k in [
        "mean_grade",
        "grade_change_pp",
        "upslope_m2",
        "relative_start",
        "channel_mid_m",
        "downslope_soil_m",
        "mapped_rock",
        "mean_elev_m",
    ]:
        for response in [
            "arrival_A",
            "received_m3",
            "source_mm",
            "d_arrival",
            "d_opening",
        ]:
            a = x.groupby("hill")[[k, response]].mean().rank()
            corrs.append(
                {
                    "predictor": k,
                    "response": response,
                    "hills": len(a),
                    "spearman": a[k].corr(a[response]),
                }
            )
    put(pd.DataFrame(corrs), dest / "relations.csv")
    candidates = h[h.role.isin(["majority", "plurality"])]
    event_rows = []
    for date, g in events.loc[candidates.index].groupby(level="event"):
        g = g.droplevel("event")
        for label, w in [
            ("area", candidates.loc[g.index, "area_m2_A"]),
            ("hill", np.ones(len(g))),
        ]:
            event_rows.append(
                dict(
                    event=date,
                    weight=label,
                    lower=(g.d_quick < 0).sum(),
                    higher=(g.d_quick > 0).sum(),
                    **{
                        k: np.average(g[k], weights=w)
                        for k in [
                            "quick_A",
                            "quick_B",
                            "d_quick",
                            "d_surface",
                            "d_lateral",
                            "d_recharge",
                        ]
                    },
                )
            )
    put(pd.DataFrame(event_rows), dest / "windows.csv")
    fields = ["d_capacity", "d_fc", "d_september", "d_surface", "d_lateral", "d_autumn"]
    put(
        candidates[fields].rank().corr().rename_axis("measure").reset_index(),
        dest / "responses.csv",
    )
    impact = []
    for kind, ids in [
        ("all", h.index[h.role.isin(["majority", "plurality"])]),
        ("majority", h.index[h.role == "majority"]),
        ("plurality", h.index[h.role == "plurality"]),
        ("control", h.index[h.role == "control"]),
        ("diagnostic", [1]),
        ("61829", x[x["mode"] == 61829].hill.unique()),
        (
            "61859 only",
            x.loc[~x.hill.isin(x[x["mode"] == 61829].hill), "hill"].unique(),
        ),
    ]:
        a = h.loc[sorted(ids)]
        for wt, w in [("area", a.area_m2_A), ("hill", np.ones(len(a)))]:
            for k in [
                "capacity",
                "fc",
                "september",
                "surface_annual",
                "lateral_annual",
                "recharge_annual",
                "et_annual",
                "liquid_annual",
                "surface",
                "lateral",
                "autumn",
            ]:
                v = a["d_" + k]
                impact.append(
                    {
                        "group": kind,
                        "weight": wt,
                        "hills": len(a),
                        "area_m2": a.area_m2_A.sum(),
                        "measure": k,
                        "A": np.average(a[k + "_A"], weights=w),
                        "B": np.average(a[k + "_B"], weights=w),
                        "delta": np.average(v, weights=w),
                        "lower": (v < 0).sum(),
                        "higher": (v > 0).sum(),
                        "min": v.min(),
                        "max": v.max(),
                    }
                )
    put(pd.DataFrame(impact), dest / "impact.csv")
    pairs = read("matches").query("eligible>0")
    table = []
    for k in [
        "capacity_A",
        "september_A",
        "surface_annual_A",
        "lateral_annual_A",
        "autumn_A",
    ]:
        ref = h.loc[pairs.reference, k].to_numpy()
        cases = h.loc[pairs.hill, k].to_numpy()
        table.append(
            {
                "metric": k,
                "hills": len(cases),
                "unique_refs": pairs.reference.nunique(),
                "candidate": cases.mean(),
                "control": ref.mean(),
                "mean_delta": (cases - ref).mean(),
                "median_delta": np.median(cases - ref),
            }
        )
    put(pd.DataFrame(table), dest / "paired_controls.csv")


if __name__ == "__main__":
    work, gw = map(Path, sys.argv[1:3])
    duckdb.execute("SET threads=4")
    if sys.argv[3] == "compare":
        compare(work)
    else:
        reduce_arm(work, gw, sys.argv[3], len(sys.argv) > 4)
