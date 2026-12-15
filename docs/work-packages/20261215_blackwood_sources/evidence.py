"""Summarize only completed source trials and the original failure, without rerouting."""

import sys
from pathlib import Path

import pandas as pd
import rasterio
from replay import BARE, CASES, FOREST, PHASE

w = Path(sys.argv[1])
report = w / "report"
report.mkdir(exist_ok=True)
project = Path("/wc1/runs/th/throbbing-sylvan")
hills = pd.read_parquet(project / "watershed/hillslopes.parquet").set_index("wepp_id")
land = pd.read_parquet(project / "landuse/landuse.parquet").set_index("wepp_id")
layers = []
ref = None
for path in ["dem/wbt/subwta.tif", "landuse/nlcd.tif", "soils/ssurgo.tif"]:
    with rasterio.open(project / path) as f:
        grid = (f.shape, f.transform, f.crs)
        if layers:
            assert grid == ref
        ref = grid
        layers.append(f.read(1))
sub, cover, soil = layers
dates = pd.date_range("1980-01-01", "1992-12-31")
rows = []
for case, sites in CASES.items():
    if case in PHASE:
        continue
    for h in BARE + FOREST if case == "control" else sites:
        d = w / case / str(h) / "interchange"

        def read(name, d=d, h=h):
            df = pd.read_parquet(d / f"H.{name}.parquet")
            assert (df.wepp_id == h).all()
            if "ofe_id" in df:
                assert (df.ofe_id == 1).all()
            df.index = pd.to_datetime(
                df.year.astype(str) + df.julian.astype(str).str.zfill(3), format="%Y%j"
            )
            assert not df.index.has_duplicates
            return df

        flow = read("wat")
        delivery = read("pass")
        assert dates.equals(flow.index) and dates.equals(delivery.index)
        mass = delivery.tdet - delivery.tdep
        assert (mass >= 0).all()
        p = read("element").reindex(dates)
        q = read("soil")
        base = w / "control" / str(h) / "interchange/H.pass.parquet"
        refmass = pd.read_parquet(base)
        change = mass - (refmass.tdet - refmass.tdep).values
        i = change.abs().idxmax()
        ix = sub == hills.loc[h, "topaz_id"]
        day = pd.Timestamp("1991-10-25")
        f = flow.loc[day]
        e = p.loc[day]
        n = w / "native" / case / str(h)
        result = "not run"
        if (n / "log").exists():
            log = (n / "log").read_text()
            result = (
                "complete" if "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log else "stopped"
            )
        rows.append(
            {
                "case": case,
                "hill": h,
                "native": result,
                "mapped_landuse": land.loc[h, "key"],
                "cells": ix.sum(),
                "nlcd31": (ix & (cover == 31)).sum(),
                "rock_and_31": (ix & (cover == 31) & (soil == 1652136)).sum(),
                "oct24_soil_mm": flow.loc[day - pd.Timedelta(days=1), "SoilWaterTotal"],
                "oct24_swe_mm": flow.loc[day - pd.Timedelta(days=1), "Snow-Water"],
                "oct25_p_mm": f.P,
                "oct25_liquid_mm": f.RM,
                "oct25_swe_mm": f["Snow-Water"],
                "oct25_q_mm": f.Q,
                "oct25_keff_mm_h": q.loc[day, "Keff"],
                "oct25_peak_mm_h": e.PeakRO,
                "oct25_interrill_cover_pct": e.IntCov,
                "oct25_rill_cover_pct": e.RilCov,
                "oct25_kr_s_m": e.Kr / 1000,
                "oct25_critical_pa": e.Tcrit,
                "oct25_kg": mass[day],
                "oct26_kg": mass["1991-10-26"],
                "full_kg": mass.sum(),
                "full_surface_m3": delivery.runvol.sum(),
                "max_change_date": i.date() if case != "control" else None,
                "max_day_reference_kg": mass[i] - change[i] if case != "control" else None,
                "max_day_trial_kg": mass[i] if case != "control" else None,
            }
        )
pd.DataFrame(rows).to_csv(report / "hills.csv", index=False, float_format="%.12g")
