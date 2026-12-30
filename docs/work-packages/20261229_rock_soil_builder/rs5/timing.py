"""Compare dates only. Sampled hillslope exports supply neither the whole basin nor its channels."""

import json
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import duckdb
import pandas as pd

GW8 = Path(__file__).resolve().parents[2] / "20261228_groundwater/gw8/results"


def deliveries(root, hills, arm):
    series = []
    for hill in hills:
        hbp = root / f"trials/BL{hill}/{arm}/output/H{hill}.hbp"
        body = subprocess.check_output([root / "flux", str(hill), hbp])
        values = pd.read_csv(BytesIO(body), header=None, usecols=[0, 1, 2, 6])
        values.index = pd.to_datetime(
            (values[0] * 1000 + values[1]).astype(str), format="%Y%j"
        )
        assert len(values) == 16802 and values.index.is_unique
        series.append(values[[2, 6]])
    return sum(series)


def check_screen(root, archive):
    # Reproduce the rank screen with the archived unit-width EBE field.
    ranked = duckdb.sql(
        """
        SELECT a.hill, SUM(h."Sed.Del") AS weight
        FROM read_csv_auto(?) a JOIN read_parquet(?) h ON h.wepp_id = a.hill
        WHERE a.site = 'BL' AND a.depth <= 400 AND a.length < 200
        GROUP BY 1 ORDER BY 2 DESC LIMIT 6
    """,
        params=[
            str(root / "all.csv"),
            str(archive / "Rule/output/interchange/H.ebe.parquet"),
        ],
    ).df()
    selected = pd.read_csv(root / "sites.csv").query("group=='enriched'")
    assert sorted(ranked.hill) == sorted(selected.hill)
    return list(ranked.hill)


def summary(frame, column, x):
    # Same date masks for all simulations, and retain ties at the 95th percentile.
    mask = frame[column] >= frame[column].quantile(0.95)
    other = x.loc[frame.index]
    total = other.sum()
    largest = frame[column].idxmax()
    return {
        "days": int(mask.sum()),
        "threshold": float(frame.loc[mask, column].min()),
        "total": float(total),
        "share": float(other[mask].sum() / total) if total else None,
        "observed_peak_date": str(largest.date()),
        "value_on_observed_peak": float(other[largest]),
        "peak_date": str(other.idxmax().date()) if total else None,
        "peak": float(other.max()),
    }


if __name__ == "__main__":
    root, archive, out = map(Path, sys.argv[1:])
    hills = check_screen(root, archive)
    frame = pd.read_csv(GW8 / "loads.csv", index_col="date", parse_dates=True).join(
        pd.read_csv(GW8 / "daily.csv", index_col="date", parse_dates=True)[
            ["obs", "estimated"]
        ],
        validate="1:1",
    )
    assert len(frame) == 3925 and frame.obs.notna().all()
    result = {
        "observed": {
            "water_m3_s": summary(frame, "obs", frame.obs),
            "load_t": summary(frame, "observed", frame.observed),
        },
        "hills": hills,
        "estimated_q_days": int(frame.estimated.sum()),
    }
    for folder in (root, root / "ratio25"):
        for arm in ("mineral", "candidate", "water"):
            series = deliveries(folder, hills, arm)
            label = ("10" if folder == root else "25") + "_" + arm
            result[label] = {
                "hill_water_m3_s": summary(frame, "obs", series[2] / 86400),
                "hill_load_t": summary(frame, "observed", series[6] / 1000),
            }
    (out / "timing.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )
