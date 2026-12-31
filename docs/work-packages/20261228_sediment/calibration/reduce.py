"""Check the watershed reroutes and save the stock and source evidence."""

import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from metrics import HERE, save
from metrics import main as metrics
from route import read_grid

sys.path.insert(0, str(HERE.parent))
from baseline import audit, score, sha, summarize


def reduce(case, work, native, out):
    out.mkdir(exist_ok=True)
    gauge, obs, ids, _ = score.observations()
    assert (
        sha(native)
        == "229058a7d9748d276edd23296bb29e292abbc6085b0ba8eb7a5ebb8b9b3719e3"
    )
    f = pd.read_csv(native, parse_dates=["date"], index_col="date")
    daily = pd.DataFrame(
        {"observed": obs, "event": ids, "F": f.loc[obs.index, "export_kg"]}
    )
    grid = read_grid()
    base = work / "control/out"
    assert (
        (case / "out/sediment_budget.csv")
        .read_bytes()
        .startswith((base / "sediment_budget.csv").read_bytes())
    )
    water = sha(base / "interchange/chanwb.parquet")
    hydro = sha(base / "interchange/chan.out.parquet")
    for file in ["chan.out.parquet", "chanwb.parquet", "ebe_pw0.parquet"]:
        x = pd.read_parquet(base / "interchange" / file)
        pd.testing.assert_frame_equal(
            x,
            pd.read_parquet(case / "out/interchange" / file).iloc[: len(x)],
            check_exact=True,
        )
    checks = []
    balances = []
    sites = []
    for key, params in grid.items():
        path = work / key
        if not (path / "out/sediment_budget.csv").exists():
            raise ValueError(f"{key} incomplete")
        deck = path / "runs/width.toml"
        settings = tomllib.loads(deck.read_text())
        for name, default in [
            ("settling_factor", 1),
            ("remobilization_share", 1),
            ("loose_critical_ratio", 1),
            ("onset_ratio", 1),
            ("pickup_limit_ratio", 1),
            ("settling_exponent", 0),
        ]:
            table = (
                "channel_sediment"
                if name in ["settling_factor", "remobilization_share"]
                else "r3_response"
            )
            assert settings["inputs"].get(table, {}).get(name, default) == float(
                params[name]
            )
        data, check = audit(
            path,
            key,
            315,
            916,
            "1992-12-31",
            water,
            erodibility=float("%.12g" % (1e-6 * float(params["k_multiplier"]))),
            critical=float(params["critical_pa"]),
        )
        assert sha(path / "out/interchange/chan.out.parquet") == hydro
        if key == "control":
            reference = data
        np.testing.assert_array_equal(data.hills_kg, reference.hills_kg)
        check.update(peak_sha256=hydro, deck_sha256=sha(deck))
        checks.append(check)
        g = data.loc[obs.index]
        daily[key] = g.outlet_kg
        for period, mask in [
            ("all", ids >= 0),
            ("events", ids > 0),
            ("outside", ids == 0),
            ("floods", ids.isin([22, 23])),
        ]:
            block = g[mask]
            row = summarize(key, period, block, q=gauge.mean_m3_s, loads=obs)
            row["pickup_t"] = block.released_kg.sum() / 1000
            row["gross_deposit_t"] = block.deposited_kg.sum() / 1000
            row["residual_kg"] = 1000 * (
                row["hills_t"]
                + row["detached_t"]
                - row["outlet_t"]
                - row["bed_change_t"]
                - row["susp_change_t"]
            )
            balances.append(row)
        # Difference of independently read reach inventories, including warm-up.
        reaches = pd.read_parquet(
            path / "out/interchange/sediment.channel.daily.parquet",
            filters=[("wepp_id", "in", [739, 759, 812, 821, 826, 916])],
        )
        for element, chunk in reaches.groupby("wepp_id"):
            chunk.index = data.index
            x = chunk.loc[obs.index]
            sites.append(
                {
                    "run": key,
                    "element": element,
                    "opening_t": chunk.bed_storage_end_kg.shift().loc[obs.index[0]]
                    / 1000,
                    "closing_t": x.bed_storage_end_kg.iloc[-1] / 1000,
                    "deposited_t": x.bed_deposition_kg.sum() / 1000,
                    "released_t": x.bed_remobilization_kg.sum() / 1000,
                    "export_t": x.sediment_export_kg.sum() / 1000,
                    "flood_export_t": x.sediment_export_kg[ids.isin([22, 23])].sum()
                    / 1000,
                }
            )
    daily.to_csv(out / "daily.csv", index_label="date")
    for records, file in [(checks, "audit"), (balances, "budgets"), (sites, "reaches")]:
        save(pd.DataFrame(records), out / (file + ".csv"))
    metrics(out, out)
    scores = pd.read_csv(out / "scores.csv", index_col="run")
    for key, prior in [
        (
            "control",
            pd.read_csv(HERE.parent / "results/scores.csv", index_col="run").loc["D10"],
        ),
        (
            "F",
            pd.read_csv(
                HERE.parents[1]
                / "20261223_blackwood_diagnosis/calibrated/sediment.csv",
                index_col="model",
            ).loc["F"],
        ),
    ]:
        np.testing.assert_allclose(scores.loc[key, prior.index], prior, rtol=1e-9)


if __name__ == "__main__":
    reduce(*map(Path, sys.argv[1:]))
