"""R1 terrain crosswalk and outcome-blind controls."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import cohort, load, put


def relative(row, pool):
    a = abs(pool.aspect - row.aspect) % 360
    sep = np.minimum(a, 360 - a)
    dz = pool.elevation - row.elevation
    dg = 100 * (pool.slope_scalar - row.slope_scalar)
    return pd.DataFrame(
        {
            "dz_m": dz,
            "dg_pp": dg,
            "aspect_deg": sep,
            "distance": np.sqrt((dz / 100) ** 2 + (dg / 10) ** 2 + (sep / 180) ** 2),
        },
        index=pool.index,
    )


def pairs(h, targets, controls, geometry):
    out = []
    for i in sorted(targets):
        r = h.loc[i]
        p = h.loc[sorted(controls)]
        d = relative(r, p)
        if geometry:
            d["distance"] = np.sqrt(
                d.distance**2
                + np.log(p.length / r.length) ** 2
                + np.log(p.area_m2 / r.area_m2) ** 2
            )
        support = d[d.dg_pp.abs().le(10) & d.dz_m.abs().le(100)]
        # Keep the nearest off-support analogue labelled separately.
        q = (
            (support if len(support) else d)
            .sort_values("distance", kind="stable")
            .iloc[0]
        )
        out.append(dict(hill=i, reference=q.name, eligible=len(support), **q.to_dict()))
    return pd.DataFrame(out).set_index("hill")


def vegetation(dest):
    cover = []
    matched = []
    for basin in ["cedar", "blackwood"]:
        h = pd.read_csv(dest / f"{basin}_cover.csv").set_index("hill")
        sums = (
            pd.read_csv(dest / f"{basin}_shares.csv").groupby("mukey").comppct_r.sum()
        )
        h = h[h.landuse.isin([41, 42, 43])].copy()
        h.loc[h.assigned.map(sums).lt(100), "group"] = "incomplete"
        pairs0 = pairs(
            h,
            h[h.group.isin(["dominant", "mixed"])].index,
            h[h.group == "none"].index,
            False,
        )
        matched.append(pairs0.assign(basin=basin))
        fields = ["mrlc", "tree2021", "shrub2021", "tree_history", "shrub_history"]
        for group, d in h.groupby("group"):
            result = {
                "basin": basin,
                "group": group,
                "hills": len(d),
                "area_ha": d.area_m2.sum() / 1e4,
            }
            for k in fields:
                result[k] = np.average(d[k], weights=d.area_m2)
            ids = d.index.intersection(pairs0[pairs0.eligible.gt(0)].index)
            if len(ids):
                refs = pairs0.loc[ids, "reference"]
                result.update(
                    matched=len(ids),
                    distinct=refs.nunique(),
                    max_use=refs.value_counts().max(),
                )
                for k in fields:
                    result[k + "_delta"] = np.average(
                        d.loc[ids, k].values - h.loc[refs, k].values,
                        weights=d.loc[ids].area_m2,
                    )
            cover.append(result)
    put(pd.concat(matched).reset_index(), dest / "cover_pairs.csv")
    put(pd.DataFrame(cover), dest / "cover_summary.csv")


def network(gw):
    # Preserve entry uncertainty for side hills with inflow along the receiving reach.
    path = gw / "full/Map/runs"
    structure = (path / "pw0.str").read_text().splitlines()[1:]
    lines = (path / "pw0.slp").read_text().splitlines()
    assert len(structure) == 371 and int(lines[1]) == 371
    links = {}
    dist = {}
    hill = {}
    for j in reversed(range(len(structure))):
        ch = 865 + j
        values = list(map(int, structure[j].split()))
        length = float(lines[3 + 3 * j].split()[1])
        toe = 0 if ch == 1235 else dist[links[ch]]
        dist[ch] = toe + length
        for up in values[4:7]:
            if up:
                assert up < ch and up not in links
                links[up] = ch
        for i in values[1:4]:
            if i:
                assert i not in hill
                hill[i] = {"reach": ch, "channel_min_m": toe, "channel_max_m": dist[ch]}
    assert set(hill) == set(range(1, 865))
    return pd.DataFrame.from_dict(hill, orient="index")


def terrain(work, gw):
    dest = work / "results"
    r = cohort().reset_index(drop=True).join(network(gw), on="hill")
    h = pd.read_csv(dest / "cedar_cover.csv").set_index("hill")
    assert (h.loc[r.hill, "assigned"].to_numpy() == r.assigned).all()
    h["length"] = r.groupby("hill").length_m.sum()
    controls = r[r.role == "control"].hill.unique()
    candidates = r[r.role.isin(["majority", "plurality"])].hill.unique()
    matches = pairs(h, candidates, controls, True)
    put(matches.reset_index(), dest / "matches.csv")
    print(
        "matched",
        matches.eligible.gt(0).sum(),
        matches[matches.eligible.gt(0)].reference.nunique(),
    )
    units = load("units").set_index("mukey")
    comp = load("components")
    # Choose the actual dominant component of each map unit in the cached soil.
    selected = (
        comp[comp.cache_cokey.notna()]
        .sort_values(["mukey", "comppct_r"], ascending=[True, False])
        .drop_duplicates("mukey")
        .set_index("mukey")
    )
    restrictions = load("restrictions").set_index("cokey")
    foot = load("footprints").merge(units.reset_index()[["mukey", "rock"]])
    for field, which in [("rubble", "Rubble land"), ("outcrop", "Rock outcrop")]:
        shares = comp[comp.compname.eq(which)].groupby("mukey").comppct_r.sum() / 100
        r[field] = (
            r.set_index(["hill", "ofe"]).index.map(
                (foot.mukey.map(shares).fillna(0) * foot.pixels)
                .groupby([foot.hill, foot.ofe])
                .sum()
            )
            / r.pixels
        )
    np.testing.assert_allclose(r.outcrop, r.mapped_rock, atol=1e-10)
    r["cokey"] = r["mode"].map(selected.cokey)
    r["component"] = r["mode"].map(selected.compname)
    r["contact_cm"] = r.cokey.map(restrictions.resdept_r)
    r["kind"] = r.cokey.map(restrictions.reskind)
    r["slope_start_m"] = r.groupby("hill").length_m.cumsum() - r.length_m
    r["upslope_m2"] = r.groupby("hill").area_m2.cumsum() - r.area_m2
    r["relative_start"] = r.slope_start_m / r.hill.map(h.length)
    r["downslope_soil_m"] = 0.0
    knots = []
    layers = []
    for hill, g in r.groupby("hill"):
        # Mirrors R0's physical lengths. Integrate piecewise linear rise/run for display.
        source = work / "decks" / f"p{hill}"
        slp = source.with_suffix(".slp").read_text().splitlines()
        sol = iter(
            source.with_suffix(".sol")
            .read_text()
            .split("Any comments:\n")[1]
            .splitlines()[1:]
        )
        assert int(slp[1]) == len(g)
        z = 0
        path = []
        for row in g.itertuples():
            n, length = map(float, slp[1 + 2 * row.ofe].split())
            pts = np.fromstring(
                slp[2 + 2 * row.ofe].replace(",", " "), sep=" "
            ).reshape(-1, 2)
            assert (
                len(pts) == n
                and length == row.length_m
                and pts[0, 0] == 0
                and pts[-1, 0] in (1, 0.9999)
                and (np.diff(pts[:, 0]) >= 0).all()
            ), (hill, row.ofe)
            # Preserve the final 0.9999 station and explicitly extend the last grade to the toe.
            if pts[-1, 0] < 1:
                pts = np.vstack([pts, [1, pts[-1, 1]]])
            p = pts[:, 0] * length
            s = pts[:, 1]
            dz = np.diff(p) * (s[1:] + s[:-1]) / 2
            zrel = z - np.r_[0, dz.cumsum()]
            z = zrel[-1]
            for order, ((frac, slope), local, rel) in enumerate(
                zip(pts, p, zrel, strict=True)
            ):
                path.append(
                    {
                        "hill": hill,
                        "ofe": row.ofe,
                        "knot": order + 1,
                        "extension": order >= n,
                        "fraction": frac,
                        "x_m": row.slope_start_m + local,
                        "gradient_pct": 100 * slope,
                        "relative_z_m": rel,
                    }
                )
            r.loc[row.Index, ["mean_grade", "first_grade", "last_grade"]] = [
                100 * dz.sum() / length,
                100 * s[0],
                100 * s[-1],
            ]
            after = g[g.ofe > row.ofe]
            r.loc[row.Index, "downslope_soil_m"] = (
                after.length_m * (1 - after.mapped_rock)
            ).sum()
            n = int(next(sol).rsplit("'", 1)[1].split()[0])
            for j in range(n):
                fields = list(map(float, next(sol).split()))
                layers.append(
                    {
                        "hill": hill,
                        "ofe": row.ofe,
                        "layer": j + 1,
                        "depth_mm": fields[0],
                        "k_mm_h": fields[2],
                        "anisotropy": fields[3],
                        "fc": fields[4],
                        "fragments_pct": fields[10],
                    }
                )
            assert np.isclose(float(next(sol).split()[2]), row.bottom_k_mm_h)
        # Anchor to the area-weighted mean DEM elevation. The survey has no pixel-to-knot link.
        frame = pd.DataFrame(path)
        x = frame.x_m.to_numpy()
        z = frame.relative_z_m.to_numpy()
        slopes = frame.gradient_pct.to_numpy() / 100
        avg = (
            np.diff(x) * (z[:-1] - np.diff(x) * (2 * slopes[:-1] + slopes[1:]) / 6)
        ).sum() / x[-1]
        frame["elevation_m"] = z - avg + np.average(g.mean_elev_m, weights=g.pixels)
        knots.append(frame)
        assert next(sol, None) is None
    knots = pd.concat(knots)
    put(knots, dest / "knots.csv")
    put(pd.DataFrame(layers), dest / "layers.csv")
    r["spatial_depth_mm"] = (
        pd.DataFrame(layers).groupby(["hill", "ofe"]).depth_mm.max().values
    )
    r["grade_change_pp"] = r.groupby("hill").mean_grade.diff()
    r["face_change_pp"] = r.first_grade - r.groupby("hill").last_grade.shift()
    put(r, dest / "ofes.csv")
    t = load("transitions").merge(
        r, on=["hill", "ofe"], suffixes=("_r0", ""), validate="1:1"
    )
    assert len(t) == 71 and (t["mode"] == t.mode_r0).all()
    # Descriptive bins only. Apply the same cut to comparison boundaries.
    cut = t.grade_change_pp.abs().quantile(1 / 3)
    r["shape"] = np.where(
        r.grade_change_pp.abs() <= cut,
        "least change",
        np.where(r.grade_change_pp > 0, "steepening", "flattening"),
    )
    z = r[r.ofe > 1].merge(
        load("transitions")[["hill", "ofe", "all_forest_origin", "majority"]],
        how="left",
        on=["hill", "ofe"],
    )
    z["entry"] = z.majority.notna()
    put(z, dest / "boundaries.csv")
    print(len(knots), "knots", len(z), "boundaries", cut)
    print(z[z.entry].groupby("shape").grade_change_pp.agg(["min", "max", "size"]))
    print(
        "face jumps",
        t.face_change_pp.abs().max(),
        "controls",
        r[r.role == "control"].slope_pct.agg(["min", "max"]),
    )
    print(t.groupby("mode").terminal.agg(["size", "sum"]))


if __name__ == "__main__":
    work = Path(sys.argv[1])
    vegetation(work / "results")
    terrain(work, Path(sys.argv[2]))
