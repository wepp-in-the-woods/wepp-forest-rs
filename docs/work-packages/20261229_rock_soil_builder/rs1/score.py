"""Test whole-profile replacement, single-field masks and joint missing fields."""

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

PROFILE = ["depth_mm", "pore_mm", "fc_mm", "wp_mm", "paw_mm", "k_mm_h", "top_kf"]
TOP = [
    "top_sand",
    "top_clay",
    "top_bd",
    "top_om",
    "top_vfs",
    "top_fc",
    "top_wp",
    "top_k",
    "top_frag",
]
OUTPUT = []


def summarize(test, method, group, metric, errors, mask):
    x = errors[mask]
    count = len(x)
    x = x[np.isfinite(x)]
    if len(x):
        a = np.abs(x)
        mean, mae, p90, p99 = x.mean(), a.mean(), *np.quantile(a, [0.9, 0.99])
    else:
        mean = mae = p90 = p99 = np.nan
    OUTPUT.append(
        (
            test,
            method,
            group,
            metric,
            count,
            len(x),
            count - len(x),
            mean,
            mae,
            p90,
            p99,
        )
    )


def ki(sand, clay, om, vfs):
    """API 1 interrill coefficient, independent arithmetic for the texture mask."""
    return np.where(
        (sand == 0) | (clay == 0) | (om == 0) | (vfs == 0),
        0.0,
        np.where(
            sand >= 30,
            2728000 + 192100 * np.minimum(vfs, 40),
            6054000 - 55130 * np.maximum(clay, 10),
        ),
    )


def run(work, dest):
    db = duckdb.connect(config={"threads": 4})
    for name in ("comparison", "assessed", "H2", "H3"):
        db.read_parquet(str(work / (name + ".parquet"))).create_view(name)
    base = db.sql("""select x.*,a.fingerprint,a.mukey,a.no_frag_rows,a.zero_layers,
        h2.fc as fc2,h2.wp as wp2,h2.k as k2,h3.fc as fc3,h3.wp as wp3,h3.k as k3
        from comparison x join assessed a on recipient=a.cokey
        left join H2 h2 on a.top_sand=h2.sand and a.top_clay=h2.clay
        left join H3 h3 on a.top_sand=h3.sand and a.top_clay=h3.clay and a.top_bd=h3.density
        order by recipient""").df()
    assert (
        base.recipient.is_unique
        and len(base) == db.sql("select count(*) from comparison").fetchone()[0]
    )
    values = (
        db.sql(
            "select cokey,areasymbol,fingerprint,series,"
            + ",".join(PROFILE + TOP)
            + " from assessed where complete and compkind='Series'"
        )
        .df()
        .set_index("cokey")
    )
    actual = values.loc[base.recipient].reset_index(drop=True)
    keys = base[
        [
            "recipient",
            "local_key",
            "external_key",
            "group_key",
            "survey_key",
            "universal_key",
        ]
    ].copy()
    keys["series_key"] = keys.local_key.fillna(keys.external_key)
    keys["cascade_key"] = keys.series_key.fillna(keys.survey_key).fillna(
        keys.universal_key
    )
    keys.to_parquet(work / "donors.parquet", index=False)
    # No global training profile may be a copy of any held-out template.
    train_keys = (
        set(keys.external_key.dropna())
        | set(keys.group_key.dropna())
        | set(keys.universal_key)
    )
    donors = values.loc[list(train_keys)]
    assert not set(donors.areasymbol) & set(base.areasymbol)
    assert not set(donors.fingerprint) & set(base.fingerprint)
    all_rows = np.ones(len(base), dtype=bool)
    groups = {
        "All": all_rows,
        "Matched local + external": (
            keys.local_key.notna() & keys.external_key.notna()
        ).to_numpy(),
        "No series, survey available": (
            keys.series_key.isna() & keys.survey_key.notna()
        ).to_numpy(),
        "No series donor": keys.series_key.isna().to_numpy(),
        "Reported zero K": base.zero_layers.to_numpy() > 0,
        "Fragment rows throughout": ~base.no_frag_rows.to_numpy(),
    }
    for col in ("stratum", "areasymbol"):
        series = base[col] if col == "stratum" else base[col].str[:2]
        for label in sorted(series.unique()):
            groups[label] = (series == label).to_numpy()

    def emit(mask, method, errors):
        for label, s in groups.items():
            for field, error in errors.items():
                summarize(mask, method, label, field, np.asarray(error, dtype=float), s)

    top = actual[TOP]
    ref = ki(top.top_sand, top.top_clay, top.top_om, top.top_vfs)
    for method in [
        "local",
        "external",
        "group",
        "survey",
        "universal",
        "series",
        "cascade",
    ]:
        ids = keys[method + "_key"]
        pred = values.reindex(ids.fillna(-1).to_numpy()).reset_index(drop=True)
        assert not (pred.fingerprint == base.fingerprint).any()
        if method in ("local", "survey"):
            assert (pred.areasymbol[ids.notna()] == base.areasymbol[ids.notna()]).all()
        if method in ("local", "external", "series"):
            assert (pred.series[ids.notna()] == actual.series[ids.notna()]).all()
        emit(
            "Whole profile",
            method,
            {field: pred[field] - actual[field] for field in PROFILE},
        )
        if method in ("series", "cascade"):
            continue
        # Keep recipient properties except those named in the mask. Reject
        # incompatible partial pairs rather than changing the observed endpoint.
        sand = pred.top_sand.where(pred.top_sand + top.top_clay <= 100)
        fc = pred.top_fc.where(pred.top_fc >= top.top_wp)
        wp = pred.top_wp.where(pred.top_wp <= top.top_fc)
        vfs = pred.top_vfs.where(pred.top_vfs <= top.top_sand)
        emit(
            "Single field",
            method,
            {
                "sand_pp": sand - top.top_sand,
                "density_g_cm3": pred.top_bd - top.top_bd,
                "fc_pp": fc - top.top_fc,
                "wp_pp": wp - top.top_wp,
                "K_mm_h": (pred.top_k - top.top_k) * 3.6,
                "Ki_kg_s_m4": np.where(
                    vfs.notna(),
                    ki(top.top_sand, top.top_clay, top.top_om, vfs) - ref,
                    np.nan,
                ),
                "top_kf": pred.top_kf - actual.top_kf,
            },
        )
        valid = sand.notna() & (pred.top_vfs <= sand)
        emit(
            "Cedar bundle",
            method,
            {
                "sand_pp": (sand - top.top_sand).where(valid),
                "fc_pp": (pred.top_fc - top.top_fc).where(valid),
                "wp_pp": (pred.top_wp - top.top_wp).where(valid),
                "Ki_kg_s_m4": np.where(
                    valid,
                    ki(sand, top.top_clay, top.top_om, pred.top_vfs) - ref,
                    np.nan,
                ),
            },
        )
        emit(
            "Hydraulic bundle",
            method,
            {
                "K_mm_h": (pred.top_k - top.top_k) * 3.6,
                "fc_pp": pred.top_fc - top.top_fc,
                "wp_pp": pred.top_wp - top.top_wp,
            },
        )
    for h in ("2", "3"):
        # Rosetta estimates for fine earth. Retention in the survey is whole-soil.
        fc = base["fc" + h] * (1 - top.top_frag / 100)
        wp = base["wp" + h] * (1 - top.top_frag / 100)
        k = base["k" + h] - top.top_k * 3.6
        emit(
            "Hydraulic bundle",
            "H" + h,
            {"K_mm_h": k, "fc_pp": fc - top.top_fc, "wp_pp": wp - top.top_wp},
        )
        emit(
            "Single field",
            "H" + h,
            {
                "K_mm_h": k,
                "fc_pp": fc.where(fc >= top.top_wp) - top.top_fc,
                "wp_pp": wp.where(wp <= top.top_fc) - top.top_wp,
            },
        )
    metrics = pd.DataFrame(
        OUTPUT,
        columns=[
            "mask",
            "method",
            "group",
            "metric",
            "targets",
            "predicted",
            "abstained",
            "bias",
            "mae",
            "p90_abs",
            "p99_abs",
        ],
    )
    metrics.to_csv(dest / "scores.csv", index=False, float_format="%.9g")
    default = values.loc[int(keys.universal_key.iloc[0])]
    print(
        "held", len(base), "surveys", base.areasymbol.nunique(), "typical", default.name
    )
    print(
        metrics.query(
            "mask=='Whole profile' and group=='All' and metric=='paw_mm'"
        ).to_string(index=False)
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
