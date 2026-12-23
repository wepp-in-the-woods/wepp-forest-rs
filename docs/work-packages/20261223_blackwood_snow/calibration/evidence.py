"""Audit production station histories and collect the observations for the report."""

import hashlib
import json
import re
import sys
import zlib
from base64 import b64decode
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from check import flow
from run import HERE, MODES, name
from station import DATES, END, SITES, START

# isort: split
from balance.extract import snow_fields
from partition import one


def evidence(root):
    archive = (HERE.parent / "blackwood.html").read_bytes()
    packed = re.search(
        rb'<script id="data" type="application/octet-stream">([^<]+)', archive
    )[1]
    old = json.loads(zlib.decompress(b64decode(packed)))
    data = {"pairs": old["pairs"], "date": old["flow"]["date"]}
    assert (
        data["date"]
        == DATES[DATES.get_loc("1982-01-01") :].strftime("%Y-%m-%d").tolist()
    )
    take = slice(DATES.get_loc("1982-01-01"), None)
    chosen = pd.read_csv(root / "optima.csv", converters={"value_c": float})
    runs = {r.rule: root / name(r.rule, r.value_c) for r in chosen.itertuples()}
    audit = []
    for hill in sorted(SITES):
        values, total, fixed = one((hill, runs["RST"], runs["HP"], root / "station"))
        tag = f"hill{hill}"
        data[tag] = {"F_swe": old[tag]["F_swe"]}
        for i, model in enumerate(["RD", "HD", "RS", "HS"]):
            rule = "HP" if model[0] == "H" else "RST"
            case = runs[rule] / "full" / MODES[model[1]]
            folder = case / f"hills/{hill}"
            raw = (folder / f"H{hill}.hbp").read_bytes()
            t = pq.ParquetFile(folder / "interchange/H.wat.parquet").read(
                columns=["OFE", "year", "julian", "Area", "Snow-Water", "P", "RM"]
            )
            n = len(t) // len(DATES)
            assert n == fixed
            ofe, yr, day, area, swe, p, rm = [
                c.to_numpy().astype(float).reshape(-1, n) for c in t.columns
            ]
            assert (
                (ofe == np.arange(1, n + 1)).all()
                and (yr.T == DATES.year.to_numpy()).all()
                and (day.T == DATES.day_of_year.to_numpy()).all()
            )
            assert (area == area[0]).all() and area[0].sum() == total
            depth, rho = snow_fields(raw, n).reshape(-1, n, 2).transpose(2, 0, 1)
            u = np.finfo(np.float32).eps.item() / 2
            assert (
                abs(depth * rho - swe) <= (1 / (1 - u) ** 3 - 1) * swe + 0.5e-9 * rho
            ).all()
            diff = p - rm - np.diff(swe, axis=0, prepend=0.0)
            j, k = np.unravel_index(abs(diff).argmax(), diff.shape)
            series = {
                q: np.average(t, axis=1, weights=area[0])
                for q, t in [("swe", swe), ("depth", depth), ("p", p), ("release", rm)]
            }
            series["snow"] = values[i, :, 3] / total
            series["rain"] = values[i, :, 4] / total
            for field, v in series.items():
                data[tag][model + "_" + field] = v[take].tolist()
            audit.append(
                {
                    "model": model,
                    "hill": hill,
                    "ofes": n,
                    "max_abs_residual_mm": abs(diff[j, k]),
                    "date": DATES[j].date(),
                    "ofe": k + 1,
                    "phase_max_abs_mm": abs(
                        series["p"] - series["snow"] - series["rain"]
                    ).max(),
                    "p_mm": series["p"].sum(),
                    "snow_mm": series["snow"].sum(),
                    "rain_mm": series["rain"].sum(),
                    "liquid_mm": series["release"].sum(),
                    "end_swe_mm": series["swe"][-1],
                    "pass_sha256": hashlib.sha256(raw).hexdigest(),
                }
            )
    pd.DataFrame(audit).to_csv(root / "balances.csv", index=False)
    rows = []
    for pair in data["pairs"]:
        site, hill = pair["site"], pair["hill"]
        tag = "site" + str(site)
        data[tag] = {k: old[tag][k] for k in ["obs_swe", "obs_depth", "WTEQ", "SNWD"]}
        frame = pd.DataFrame(
            dict(data[tag], **data["hill" + str(hill)]),
            index=pd.to_datetime(data["date"]),
        )
        start, end = (1984, 2024) if site == 428 else (1983, 2025)
        x = frame.loc[f"{start - 1}-10-01" : f"{end}-09-30"]
        assert x.obs_swe.notna().all()
        if site != 428:
            assert len(x) == END - START
        wy = x.index.year + (x.index.month >= 10)
        for m in ["RD", "HD", "RS", "HS", "F"]:
            obs = x.obs_swe
            v = x[m + "_swe"]
            peaks = obs.groupby(wy)
            sim = v.groupby(wy)
            error = v - obs
            row = {
                "site": site,
                "hill": hill,
                "model": m,
                "years": end - start + 1,
                "days": len(x),
                "obs_peak_mm": peaks.max().mean(),
                "peak_mm": sim.max().mean(),
                "peak_mae_mm": (sim.max() - peaks.max()).abs().mean(),
                "timing_days": (sim.idxmax() - peaks.idxmax()).dt.days.mean(),
                "bias_mm": error.mean(),
                "rmse_mm": np.sqrt((error**2).mean()),
            }
            row.update(
                {
                    k: val
                    for k, val in flow(v, obs).items()
                    if k in ["nse", "kge", "joint"]
                }
            )
            if m != "F":
                de = (x[m + "_depth"] - x.obs_depth).dropna()
                row.update(depth_n=len(de), depth_rmse_m=np.sqrt((de**2).mean()))
            for label, months in [("winter", [11, 12, 1, 2, 3]), ("spring", [4, 5, 6])]:
                ix = x.index.month.isin(months)
                row[label + "_bias_mm"] = error[ix].mean()
                row[label + "_mae_mm"] = error[ix].abs().mean()
                valid = x[ix].index.to_series().diff(7).dt.days.eq(7)
                row[label + "_weekly_r"] = (
                    v[ix].diff(7)[valid].corr(obs[ix].diff(7)[valid])
                )
            rows.append(row)
    pd.DataFrame(rows).to_csv(root / "stations.csv", index=False)
    return data


if __name__ == "__main__":
    evidence(Path(sys.argv[1]))
