"""Manual R0 reduction of the archived Cedar Map experiment. No model execution."""

import argparse
import hashlib
import re
import shutil
import sqlite3
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import numpy as np
import pandas as pd
import rasterio

HERE = Path(__file__).resolve().parent
PACKAGES = HERE.parents[1]
H = PACKAGES / "20261227_subsurface_hydrology/d7b"
M = PACKAGES / "20261228_groundwater/gw8/results"
N5 = PACKAGES / "20261226_hourly_snowpack/n5"
refs = {
    143: (651, 4),
    149: (671, 5),
    178: (801, 2),
    790: (3461, 3),
    793: (3471, 2),
    796: (3481, 3),
    862: (3761, 3),
}


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(name, d):
    compression = {"method": "gzip", "mtime": 0} if name == "pixels" else None
    d.to_csv(
        out / (name + ".csv" + (".gz" if compression else "")),
        compression=compression,
        index=False,
        float_format="%.12g",
        lineterminator="\n",
    )


def record(p):
    p = Path(p)
    for prefix, base in roots.items():
        if p.is_relative_to(base):
            break
    else:
        raise ValueError(p)
    key = prefix + "/" + p.relative_to(base).as_posix()
    if key not in files:
        files[key] = sha(p)
    return p


def survey(keys):
    # Use the original database plus WAL in scratch. Never open the project DB in place.
    with TemporaryDirectory() as td:
        db = C / "soils/ssurgo_tabular_cache.sqlite"
        for suffix in ["", "-wal"]:
            shutil.copyfile(record(str(db) + suffix), Path(td) / (db.name + suffix))
        record(str(db) + ".meta.md")
        with sqlite3.connect(Path(td) / db.name) as c:
            relevant = {"mukey": keys}
            for tab in (
                "component",
                "chorizon",
                "chfrags",
                "chtexturegrp",
                "corestrictions",
                "bad_component_mukey",
                "bad_chorizon_cokey",
                "bad_corestrictions_cokey",
                "bad_chfrags_chkey",
                "bad_chtexturegrp_chkey",
            ):
                rows = pd.read_sql(f"select * from {tab}", c)
                key = rows.columns[0]
                rows = rows[rows[key].isin(relevant[key])]
                if tab == "component":
                    relevant["cokey"] = rows.cokey
                if tab == "chorizon":
                    relevant["chkey"] = rows.chkey
                save("cache_" + tab, rows.sort_values(list(rows.columns[:2])))
                if tab == "component":
                    cache = rows[rows.mukey.isin(keys)].copy()
    with sqlite3.connect(
        args.survey.resolve().as_uri() + "?mode=ro&immutable=1", uri=True
    ) as c:

        def query(tab, fields, col, ids):
            rows = pd.read_sql(
                f"select {fields} from {tab} where {col} in ({','.join(map(str, ids))})",
                c,
            )
            return rows.sort_values(list(rows.columns[:2]))

        units = query("mapunit", "mukey,musym,muname,mukind", "mukey", keys)
        comp = query(
            "component",
            "mukey,cokey,compname,comppct_l,comppct_r,comppct_h,majcompflag,compkind,hydgrp,localphase,otherph",
            "mukey",
            keys,
        )
        hz = query(
            "chorizon",
            "cokey,chkey,hzname,desgnmaster,hzdept_r,hzdepb_r,hzthk_r,ksat_l,ksat_r,ksat_h,dbthirdbar_r,sandtotal_r,claytotal_r,om_r,cec7_r,fraggt10_r,frag3to10_r,wthirdbar_r,wfifteenbar_r",
            "cokey",
            comp.cokey,
        )
        res = query(
            "corestrictions",
            "cokey,corestrictkey,reskind,reshard,resdept_l,resdept_r,resdept_h,resdepb_r",
            "cokey",
            comp.cokey,
        )
        save("horizons", hz)
        save("restrictions", res)
    selected = comp.loc[comp.compname.str.lower() == "rock outcrop", "cokey"]
    contacts = res[res.cokey.isin(selected)]
    rock_hz = hz[hz.cokey.isin(selected)]
    assert len(rock_hz) == len(contacts) == len(selected) == 5
    assert (
        contacts.resdept_r.eq(0).all() and contacts.reskind.eq("Lithic bedrock").all()
    )
    assert rock_hz.hzname.eq("R").all() and rock_hz.ksat_r.isna().all()
    assert (
        set(keys) == set(comp.mukey)
        and comp.groupby("mukey").comppct_r.sum().eq(100).all()
    )
    comp["outcrop"] = comp.compname.str.lower().eq("rock outcrop")
    comp["horizons"] = comp.cokey.map(hz.cokey.value_counts()).fillna(0).astype(int)
    comp["restrictions"] = (
        comp.cokey.map(res.cokey.value_counts()).fillna(0).astype(int)
    )
    join = ["mukey", "compname", "comppct_r"]
    cross = (
        cache[join + ["cokey"]]
        .rename(columns={"cokey": "cache_cokey"})
        .merge(comp, how="outer", on=join, validate="1:1", indicator="match")
    )
    save(
        "components",
        cross.sort_values(
            ["mukey", "comppct_r", "compname"], ascending=[True, False, True]
        ),
    )
    rock = comp.comppct_r.where(comp.outcrop, 0).groupby(comp.mukey).sum() / 100
    units = units.set_index("mukey")
    units["rock"] = rock
    units["cache_pct"] = cache.groupby("mukey").comppct_r.sum()
    units["major_pct"] = (
        comp[comp.majcompflag == "Yes"].groupby("mukey").comppct_r.sum()
    )
    print("crosswalk", cross.groupby(["match", "majcompflag"], observed=True).size())
    return units


def raster():
    assert "nlcd/ever_forest/2024" in record(C / "landuse.nodb").read_text()
    hill = pd.read_parquet(record(C / "watershed/hillslopes.parquet")).set_index(
        "topaz_id"
    )
    land = pd.read_parquet(record(C / "landuse/landuse.parquet")).set_index("wepp_id")
    soil = pd.read_parquet(record(C / "soils/soils.parquet")).set_index("wepp_id")
    a = {}
    grids = []
    for key, path in [
        ("topaz", "dem/topaz/SUBWTA.ARC"),
        ("ofe", "watershed/mofe.tif"),
        ("mukey", "soils/ssurgo.tif"),
        ("nlcd", "landuse/nlcd.tif"),
        ("elev", "dem/dem.tif"),
        ("direction", "dem/topaz/FLOVEC.ARC"),
    ]:
        with rasterio.open(record(C / path)) as ds:
            a[key] = ds.read(1)
            t = ds.transform
            assert (
                ds.crs.to_epsg() == 32610
                and ds.shape == a["topaz"].shape
                and t.a == 10
                and t.e == -10
                and t.b == t.d == 0
                and abs(t.c - 566594) < 5
                and abs(t.f - 5035952) < 5
            )
            grids.append(
                {
                    "layer": key,
                    "file": path,
                    "crs": str(ds.crs),
                    "west": t.c,
                    "north": t.f,
                    "nodata": ds.nodata,
                }
            )
    save("grids", pd.DataFrame(grids))
    mask = np.isin(a["topaz"], hill.index)
    y, x = np.where(mask)
    p = pd.DataFrame({k: v[mask] for k, v in a.items()})
    p["hill"] = hill.loc[p.topaz, "wepp_id"].values
    p = p.astype({k: int for k in p if k != "elev"})
    p["row"] = y
    p["col"] = x
    assert (
        len(p) == 192583
        and p.ofe.min() == 1
        and p.mukey.min() > 0
        and p.nlcd.ne(250).all()
    )
    # TOPAZ directions form row-major order from the northwest. Follow every D8 path to the first non-hill.
    g = np.full(mask.shape, -1, int)
    g[mask] = np.arange(len(p))
    v = p.direction.values
    nxt = g[y - 1 + (v - 1) // 3, x + (v - 1) % 3 - 1]
    valid = nxt >= 0
    assert (
        a["topaz"][y - 1 + (v - 1) // 3, x + (v - 1) % 3 - 1][~valid] % 10 == 4
    ).all()
    assert np.all(p.topaz.values[nxt[valid]] == p.topaz.values[valid])
    step = p.ofe.values[nxt[valid]] - p.ofe.values[valid]
    assert np.isin(step, [0, 1]).all()
    dist = 10 * np.where(v % 2 == 1, np.sqrt(2), 1.0)
    # Pointer doubling, with a sentinel of zero distance at the channel.
    ix = np.where(valid, nxt, len(p))
    d = np.r_[dist, 0.0]
    ix = np.r_[ix, len(p)]
    for _ in range(len(p).bit_length()):
        if (ix == len(p)).all():
            break
        d += d[ix]
        ix = ix[ix]
    assert (ix == len(p)).all()
    p["distance_m"] = d[:-1]
    print("D8 links", np.unique(step, return_counts=True), "exits", sum(~valid))
    keys = ["hill", "ofe"]
    r = p.groupby(keys).agg(
        topaz=("topaz", "first"),
        pixels=("ofe", "size"),
        mean_d8_m=("distance_m", "mean"),
        mean_elev_m=("elev", "mean"),
    )
    r["mapped_m2"] = 100 * r.pixels
    r["landuse"] = land.loc[r.index.get_level_values(0), "key"].astype(int).values
    for df in [land, soil]:
        np.testing.assert_array_equal(
            df.loc[r.index.get_level_values(0), "topaz_id"], r.topaz
        )
    r["specialization"] = [soil.at[i, "desc"].split("|")[j - 1] for i, j in r.index]
    r["slope_pct"] = hill.loc[r.topaz, "slope_scalar"].values * 100
    r["catalog_hill_m2"] = hill.loc[r.topaz, "area"].values
    assert (r.groupby("topaz").mapped_m2.sum() - hill.area).abs().max() == 1
    old = np.loadtxt(record(H / "regolith/results/cedar.map"), dtype=int)
    grid = np.repeat(old[1:, 0], old[1:, 1]).reshape(tuple(old[0]))
    np.testing.assert_array_equal(
        grid[y - y.min(), x - x.min()],
        r.index.get_indexer(pd.MultiIndex.from_frame(p[keys])) + 1,
    )
    assert (
        np.count_nonzero(grid) == len(p)
        and r.groupby(level=0).mean_d8_m.diff().dropna().lt(0).all()
    )
    save("pixels", p[["row", "col", "hill", "ofe", "mukey", "nlcd", "distance_m"]])
    counts = p.groupby(keys + ["mukey"]).size().rename("pixels")
    save("footprints", counts.reset_index())
    units = survey(sorted(p.mukey.unique()))
    f = counts.unstack(fill_value=0).div(r.pixels, axis=0)
    r["forest_pixels_fraction"] = (
        p.nlcd.isin([41, 42, 43]).groupby([p.hill, p.ofe]).mean()
    )
    r["mapped_rock"] = f.dot(units.rock)
    r["mode"] = f.idxmax(axis=1)
    r["tied"] = f.eq(f.max(axis=1), axis=0).sum(axis=1) > 1
    r["share"] = f.max(axis=1)
    r["leading_keys"] = f.apply(
        lambda x: "|".join(map(str, x.index[x == x.max()])), axis=1
    )
    for k in [61829, 61859]:
        r["share_" + str(k)] = f[k]
    units["pixels"] = p.mukey.value_counts()
    units["forest_pixels"] = p.nlcd.isin([41, 42, 43]).groupby(p.mukey).sum()
    assert not p.nlcd.eq(31).any()
    units["mapped_rock_ha"] = units.pixels * units.rock / 100
    return r, units


def transitions(r):
    t = r.reset_index()
    fields = [
        "forest_pixels_fraction",
        "ofe",
        "mode",
        "share",
        "tied",
        "leading_keys",
        "mapped_rock",
        "specialization",
        "share_61829",
        "share_61859",
    ]
    z = (
        t[["hill", "topaz", "landuse"] + fields]
        .join(t.groupby("hill")[fields].shift().add_prefix("from_"))
        .dropna(subset=["from_ofe"])
        .copy()
    )
    for k in ["ofe", "mode"]:
        z["from_" + k] = z["from_" + k].astype(int)
    z["enter"] = (
        z["mode"].isin([61829, 61859])
        & ~z.tied
        & ~z.from_tied
        & z["mode"].ne(z.from_mode)
    )
    z["majority"] = z.enter & z.share.gt(0.5)
    z["both_majorities"] = z.majority & z.from_share.gt(0.5)
    z["all_forest_origin"] = z.majority & z.from_forest_pixels_fraction.eq(1)
    assert z[z.all_forest_origin].groupby("mode").hill.nunique().to_dict() == {
        61829: 7,
        61859: 54,
    }
    assert (
        z[z.all_forest_origin].hill.nunique() == 60
        and z[z.majority].hill.nunique() == 64
        and z[z.enter].hill.nunique() == 68
    )
    z["reported_61829"] = [
        refs.get(i) == (a, b) for i, a, b in zip(z.hill, z.topaz, z.ofe)
    ]
    assert (
        z.reported_61829 == (z.majority & z["mode"].eq(61829))
    ).all() and z.reported_61829.sum() == 7
    z["both_exposed"] = z.from_mapped_rock.gt(0) & z.mapped_rock.gt(0)
    save("adjacency", z)
    save("transitions", z[z.enter])
    save(
        "exceptions",
        z[
            (
                z.tied
                | z.from_tied
                | z.share.eq(0.5)
                | z.from_share.eq(0.5)
                | (z.enter & ~z.both_majorities)
                | (z.majority & ~z.all_forest_origin)
            )
        ],
    )
    for k in ["majority", "enter", "both_majorities"]:
        v = z[z[k]]
        print(k, v.groupby("mode").hill.agg(["size", "nunique"]), v.hill.nunique())
    print(
        z[z.majority & z["mode"].eq(61859)]
        .groupby(["specialization", "from_specialization", "both_majorities"])
        .size()
    )


def controls(r, units):
    for line in record(H / "regolith/inputs.sha256").read_text().splitlines():
        digest, path = line.split()
        if path.startswith("cedar/"):
            assert sha(record(C / path[6:])) == digest
    for bin, digest in [
        (
            "full/candidate",
            "b15192bc41e39b5aedcfd06ed190077672a088950f0af90c62fb845fa94ffbfd",
        ),
        (
            "final/pair/wepp_forest_rs_261228",
            "e9b8887ee134091758bef93e820b3978f49e2913491e18277f8ecb23d016f565",
        ),
    ]:
        assert sha(record(I / bin)) == digest
    ctl = pd.read_csv(record(M / "inputs.csv")).set_index("deck").loc["Map"]
    for path, digest in [
        ("verified.csv", ctl.verified_sha256),
        ("output/H.recharge.json", ctl.receipt_sha256),
    ]:
        assert sha(record(W / path)) == digest
    v = pd.read_csv(W / "verified.csv").set_index("hill")
    assert len(v) == 864 and v.days.eq(8766).all()
    np.testing.assert_allclose(
        [v.area_m2.sum(), v.recharge_m3.sum()], [ctl.area_m2, ctl.bottom_m3], rtol=1e-12
    )
    for p in (W / "runs").iterdir():
        if not p.name.startswith(("local0", "local50")):
            record(p)
    for p in (W / "hills").iterdir():
        record(p)
    deck = tomllib.loads((W / "runs/pw0.run.toml").read_text())
    assert deck["years"] == 24 and len(deck["inputs"]["hillslopes_block"]) == 864
    details = []
    layers = []
    for h, row in v.iterrows():
        a = W / "hills"
        record(W / f"output/H{h}.hbp")
        assert files[f"gw8/full/Map/output/H{h}.hbp"] == row.new_sha256
        run = tomllib.loads((a / f"p{h}.run.toml").read_text())
        assert (
            run["hillslope_id"] == h
            and run["years"] == 24
            and run["distributed_hydrology"]
            and run["water_balance"] == "hourly"
        )
        inp = run["inputs"]
        assert inp["snow"] == deck["inputs"]["snow"] and inp["frost"] == "frost.txt"
        assert run["outputs"]["pass"] == f"H{h}.hbp"
        soil = (a / inp["soil"]).read_text()
        keys = re.findall(r"/soils/(\d+)-(.+)\.sol", soil)
        sl = (a / inp["slope"]).read_text().splitlines()
        assert int(sl[1]) == len(keys)
        rows = iter(soil.split("Any comments:\n")[1].splitlines()[1:])
        lengths = [float(sl[3 + 2 * i].split()[1]) for i in range(len(keys))]
        for j, (key, variant) in enumerate(keys, 1):
            record(C / f"soils/{key}-{variant}.sol")
            n = int(next(rows).split("'")[-1].split()[0])
            for k in range(n):
                values = list(map(float, next(rows).split()))
                layers.append([h, j, k + 1] + values)
            lower = float(next(rows).split()[2])
            details.append(
                {
                    "hill": h,
                    "ofe": j,
                    "assigned": int(key),
                    "variant": variant,
                    "slope_file": inp["slope"],
                    "management": inp["management"],
                    "length_m": lengths[j - 1],
                    "toe_to_channel_m": sum(lengths[j:]),
                    "bottom_k_mm_h": lower,
                    "input_depth_mm": values[0],
                }
            )
        assert not "".join(rows).strip()
    save(
        "layers",
        pd.DataFrame(
            layers,
            columns=[
                "hill",
                "ofe",
                "layer",
                "bottom_mm",
                "bulk_density",
                "k_mm_h",
                "anisotropy",
                "fc",
                "wp",
                "sand",
                "clay",
                "om",
                "cec",
                "rock_pct",
            ],
        ),
    )
    d = pd.DataFrame(details).set_index(["hill", "ofe"])
    assert r.index.equals(d.index) and d.groupby(level=0).assigned.nunique().max() == 1
    wat = record(W / "output/interchange/H.wat.parquet")
    df = (
        duckdb.sql(f"""select wepp_id hill,OFE ofe,count(*) n,min(sim_day_index) lo,max(sim_day_index) hi, count(distinct sim_day_index) unique_days,
 min(Area) area_m2,max(Area) max_area,min(ProfileDepth) depth_mm,min(ProfilePorosityCap) sat_mm,min(ProfileFCStore) fc_mm,min(ProfileWPStore) wp_mm,sum(Dp*cast(Area as double))/1000 recharge_m3
 from '{wat}' group by wepp_id,OFE""")
        .df()
        .set_index(["hill", "ofe"])
        .sort_index()
    )
    assert (
        df.index.equals(r.index)
        and df.n.eq(8766).all()
        and df.unique_days.eq(8766).all()
        and df.lo.eq(1).all()
        and df.hi.eq(8766).all()
        and df.max_area.eq(df.area_m2).all()
    )
    r = r.join(d).join(df.drop(columns=["unique_days", "n", "lo", "hi", "max_area"]))
    r["area_m2"] = r.area_m2.astype(float)
    r["drainable_mm"] = r.sat_mm - r.fc_mm
    r["available_mm"] = r.fc_mm - r.wp_mm
    r["assigned_rock"] = r.assigned.map(units.rock)
    r["area_delta_m2"] = r.area_m2 - r.mapped_m2
    r["terminal"] = r.toe_to_channel_m.eq(0)
    np.testing.assert_allclose(r.groupby(level=0).area_m2.sum(), v.area_m2, rtol=1e-6)
    np.testing.assert_allclose(r.recharge_m3.sum(), ctl.bottom_m3, rtol=1e-7)
    print(
        "control",
        r.area_m2.sum(),
        r.recharge_m3.sum(),
        (r.groupby(level=0).area_m2.sum() - v.area_m2).abs().max(),
        r.area_delta_m2.abs().max(),
    )
    np.testing.assert_allclose(r.depth_mm, r.input_depth_mm, atol=0.001)
    frozen = (
        pd.read_csv(record(H / "regolith/results/terrain.csv"))
        .query("basin=='cedar'")
        .set_index(["hill", "ofe"])
    )
    assert frozen.index.equals(r.index)
    for col, old in [
        ("pixels", "pixels"),
        ("assigned", "mukey"),
        ("input_depth_mm", "ssurgo_mm"),
        ("area_m2", "area_m2"),
    ]:
        np.testing.assert_allclose(r[col], frozen[old], rtol=1e-6)
    for row in pd.read_csv(record(H / "sources.csv")).itertuples():
        path = record(C / f"soils/{row.key}.sol")
        record(C / f"soils/{row.key}.log")
        assert sha(path) == row.sha256 and r.assigned.eq(row.key).sum() == row.ofes
        txt = path.read_text()
        units.loc[row.key, "selected_cache_cokey"] = int(
            re.search(r"Major Component: (\d+)", txt)[1]
        )
        units.loc[row.key, "producer_bottom_mm"] = float(
            txt.splitlines()[-2].split()[0]
        )
        units.loc[row.key, "rosetta_K"] = "ksat_r estimated from rosetta" in txt
        units.loc[row.key, "restored_mm"] = row.depth_mm
    units["assigned_m2"] = (
        r.groupby("assigned").area_m2.sum().reindex(units.index, fill_value=0)
    )
    units["assigned_ofes"] = r.assigned.value_counts().reindex(
        units.index, fill_value=0
    )
    units["assigned_hills"] = (
        r.reset_index()
        .groupby("assigned")
        .hill.nunique()
        .reindex(units.index, fill_value=0)
    )
    save("units", units.reset_index())
    save("ofes", r.reset_index())
    save(
        "hill_areas",
        r.reset_index()
        .groupby("hill")
        .agg(
            topaz=("topaz", "first"),
            ofes=("ofe", "size"),
            catalog_m2=("catalog_hill_m2", "first"),
            mapped_m2=("mapped_m2", "sum"),
            water_m2=("area_m2", "sum"),
        )
        .join(v.area_m2.rename("pass_m2"))
        .reset_index(),
    )
    storage = []
    for mode, area, f in [
        ("assigned", r.area_m2, r.assigned_rock),
        ("overlay", r.area_m2, r.mapped_rock),
        ("pixels", r.mapped_m2, r.mapped_rock),
    ]:
        for k in ["sat_mm", "fc_mm", "wp_mm", "available_mm", "drainable_mm"]:
            original = np.average(r[k], weights=area)
            removed = np.average(r[k] * f, weights=area)
            storage.append(
                {
                    "method": mode,
                    "measure": k,
                    "area_m2": area.sum(),
                    "rock_ha": area.dot(f) / 10000,
                    "rock_pct": np.average(f, weights=area) * 100,
                    "original_mm": original,
                    "removed_mm": removed,
                    "remaining_mm": original - removed,
                    "removed_m3": removed * area.sum() / 1000,
                }
            )
    save("storage", pd.DataFrame(storage))
    return r


def floods(r):
    idx = pd.date_range("1980-01-01", "2003-12-31")
    path = W / "f100/output/interchange/gauge_groundwater.parquet"
    gauge = pd.read_parquet(record(path)).set_index("date")
    gauge.index = pd.to_datetime(gauge.index)
    assert gauge.index.equals(idx) and gauge.deep_seepage_m3.eq(0).all()

    print("basin residual", gauge.basin_residual_m3.abs().max())
    save(
        "balance",
        pd.DataFrame(
            [
                {
                    "hills": 864,
                    "days": len(idx),
                    "recharge_pass_m3": pd.read_csv(
                        W / "verified.csv"
                    ).recharge_m3.sum(),
                    "recharge_wat_m3": r.recharge_m3.sum(),
                    "gauge_m3": gauge.gauge_m3.sum(),
                    "seepage_m3": gauge.deep_seepage_m3.sum(),
                    "max_abs_residual_m3": gauge.basin_residual_m3.abs().max(),
                    "signed_residual_m3": gauge.basin_residual_m3.sum(),
                }
            ]
        ),
    )
    q = pd.read_csv(
        record(H / "factorial/results/daily.csv"),
        index_col="date",
        parse_dates=["date"],
    )[["obs", "estimated", "map"]].rename(columns={"map": "D7b_A"})
    assert q.index.equals(idx)
    q["GW8"] = gauge.gauge_m3 / 86400
    for name, key in [("legacy", "prior"), ("f100", "GW8")]:
        prior = pd.read_csv(
            record(I / f"science/Map-{name}.csv.gz"),
            index_col="date",
            parse_dates=["date"],
        )
        assert prior.index.equals(idx)
        if name == "legacy":
            q[key] = prior.q
        else:
            np.testing.assert_allclose(q.GW8, prior.q, rtol=1e-10)
    assert "wepp_260430" in record(C / "wepp.nodb").read_text()
    native = pd.read_parquet(record(C / "wepp/output/interchange/ebe_pw0.parquet"))
    assert (
        len(native) == len(idx)
        and np.array_equal(native.year, idx.year)
        and np.array_equal(native.julian, idx.day_of_year)
    )
    q["wepp_260430"] = native.runoff_volume.values / 86400
    q["use"] = q.obs.notna() & (idx >= "1982-01-01") & (idx <= "2003-09-29")
    gauge0 = pd.read_csv(
        record(PACKAGES / "20261214_cedar_calibration/daily.csv"),
        index_col="date",
        parse_dates=["date"],
    ).dropna(subset=["Observed"])
    np.testing.assert_allclose(q.loc[gauge0.index, "obs"], gauge0.Observed, rtol=1e-8)
    np.testing.assert_array_equal(q.loc[gauge0.index, "estimated"], gauge0.estimated)
    assert q.D7b_A.equals(q.prior)
    valid = q[q.use]
    masks = pd.read_csv(record(N5 / "masks.csv")).query("basin=='cedar'")
    for m in masks.itertuples():
        sample = valid.loc[:"1994"] if m.period == "fit" else valid.loc["1995":]
        if m.selection != "all":
            sample = sample.loc[sample.estimated == 0]
        expected = pd.DatetimeIndex(
            np.concatenate(
                [pd.date_range(*pair.split("..")) for pair in m.dates.split()]
            )
        )
        assert expected.equals(sample.index)

    assert len(valid) == 7942 and valid.estimated.sum() == 304
    save("daily", q.reset_index())
    flow = pd.read_csv(record(M / "flow.csv")).set_index("run")
    scores = []
    for name in ["GW8", "prior", "D7b_A", "wepp_260430"]:
        y = valid[name]
        x = valid.obs
        scores.append(
            {
                "model": name,
                "nse": 1 - ((x - y) ** 2).sum() / ((x - x.mean()) ** 2).sum(),
                "kge": 1
                - np.linalg.norm(
                    [x.corr(y) - 1, y.std() / x.std() - 1, y.sum() / x.sum() - 1]
                ),
                "bias_pct": (y.sum() / x.sum() - 1) * 100,
                "q_sim": y.mean(),
                "q_obs": x.mean(),
            }
        )
        if name in ["GW8", "prior"]:
            check = flow.loc["Map-f100" if name == "GW8" else "Map-legacy"]
            for k in ["nse", "kge", "bias_pct", "q_sim", "q_obs"]:
                np.testing.assert_allclose(scores[-1][k], check[k], rtol=1e-9)
    save("scores", pd.DataFrame(scores))
    events = (
        pd.read_csv(record(N5 / "centers.csv"), parse_dates=["date"])
        .query("basin=='cedar'")
        .set_index("date")
        .sort_index()
    )
    frozen = (
        pd.read_csv(record(H / "factorial/results/events.csv"), parse_dates=["date"])
        .query("model=='map'")
        .set_index("date")
        .sort_index()
    )
    assert (
        events.index.equals(frozen.index)
        and events.index.to_series().diff().min().days >= 7
    )
    assert events.pool.value_counts().to_dict() == {"fit": 50, "validation": 50}
    windows = []
    comp = []
    area = r.area_m2.sum()
    for day, event in events.iterrows():
        start = day - pd.Timedelta(days=3)
        end = day + pd.Timedelta(days=3)
        w = valid.loc[start:end]
        assert len(w) == 7
        np.testing.assert_allclose(w.obs.iloc[3], event.obs)
        for k in ["GW8", "prior", "D7b_A", "wepp_260430"]:
            sim = w[k]
            obs = w.obs
            lag = min(range(-1, 2), key=lambda j: (-sim.iloc[j + 3], abs(j)))
            best = sim.iloc[lag + 3]
            row = {
                "model": k,
                "date": day,
                "obs": event.obs,
                "same": sim.iloc[3],
                "best": best,
                "lag": lag,
                "miss": best < event.obs / 2,
                "obs7": obs.sum() * 86400,
                "sim7": sim.sum() * 86400,
                "obs3": obs.iloc[4:].sum() * 86400,
                "sim3": sim.iloc[4:].sum() * 86400,
                "mae": (obs - sim).abs().mean(),
                "obs_days": sum(obs >= event.obs / 2),
                "sim_days": sum(sim >= event.obs / 2),
            }
            comp.append(row)
            if k == "D7b_A":
                for key in ["lag", "best", "same", "obs7", "sim7", "obs3", "sim3"]:
                    np.testing.assert_allclose(
                        row[key], frozen.loc[day, key], rtol=1e-8
                    )
        windows.append(
            {
                "date": day,
                "pool": event.pool,
                "rank": event["rank"],
                "first": start,
                "last": end,
                "estimated": int(w.estimated.sum()),
                "autumn": day.month in [10, 11],
                "obs_mm": w.obs.sum() * 86400000 / area,
                "gw8_mm": w.GW8.sum() * 86400000 / area,
                "first_index": idx.get_loc(start) + 1,
            }
        )
    save("event_fit", pd.DataFrame(comp))
    win = pd.DataFrame(windows).set_index("date")
    assert win.autumn.sum() == 23
    win["deficit_mm"] = win.obs_mm - win.gw8_mm
    dates = win.reset_index().loc[:, ["date", "first_index"]]
    duckdb.register("dates", dates)
    wat = W / "output/interchange/H.wat.parquet"
    flux = (
        duckdb.sql(
            f"""select dates.date,a.wepp_id hill,a.OFE ofe,count(*) n,sum(a.RM) liquid_mm,sum(a.Q) surface_mm,sum(a.latqcc) lateral_mm,sum(a.SubRIn) arriving_mm from '{wat}' a join dates on a.sim_day_index>=dates.first_index and a.sim_day_index<dates.first_index+7 group by 1,2,3"""
        )
        .df()
        .sort_values(["date", "hill", "ofe"])
    )
    assert len(flux) == 190400 and flux.n.eq(7).all()
    flux = flux.join(
        r[["area_m2", "terminal", "assigned_rock", "mapped_rock"]], on=["hill", "ofe"]
    )
    rx = pd.read_csv(out / "transitions.csv")
    save(
        "arrivals",
        flux.merge(rx[["hill", "ofe"]], on=["hill", "ofe"])[
            ["date", "hill", "ofe", "liquid_mm", "arriving_mm"]
        ],
    )
    # Terminal Q spans the whole hill. Terminal lateral depth spans only the last OFE.
    # Weight each existing export once by the estimated exposed fraction of the hill.
    for key, f in [("assigned", "assigned_rock"), ("overlay", "mapped_rock")]:
        total = flux.groupby("hill").area_m2.transform("sum") / len(win)
        weighted = (flux.area_m2 * flux[f]).groupby(flux.hill).transform("sum") / len(
            win
        )
        gross = flux.liquid_mm * flux.area_m2 * flux[f]
        surface = flux.surface_mm * weighted * flux.terminal
        lateral = flux.lateral_mm * flux.area_m2 * weighted / total * flux.terminal
        for measure, values in [
            ("gross", gross),
            ("surface", surface),
            ("lateral", lateral),
            ("net", gross - surface - lateral),
        ]:
            win[key + "_" + measure + "_mm"] = values.groupby(flux.date).sum() / area
    save("events", win.reset_index())
    a = win[win.autumn]
    assert (a.overlay_gross_mm < a.deficit_mm).sum() == 22
    print(a.filter(regex="mm$").sum(), sum(a.overlay_gross_mm < a.deficit_mm))
    print(
        a.loc[a.index.year.isin([1994, 1999])].filter(regex="mm$").round(2).to_string()
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("cedar", "gw8", "survey", "destination"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    duckdb.execute("SET threads=1")
    C, I, out = args.cedar, args.gw8, args.destination
    W = I / "full/Map"
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    roots = {"project": C, "gw8": I, "packages": PACKAGES}
    r, units = raster()
    transitions(r)
    r = controls(r, units)
    floods(r)

    (out / "inputs.sha256").write_text(
        "".join(f"{digest}  {key}\n" for key, digest in sorted(files.items()))
    )
    (out / "outputs.sha256").write_text(
        "".join(
            f"{sha(path)}  {path.name}\n"
            for path in sorted(out.iterdir())
            if path.name != "outputs.sha256"
        )
    )
