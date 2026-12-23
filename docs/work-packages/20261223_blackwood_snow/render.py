"""Build the standalone Blackwood explorer from verified study tables. No model calls."""

import argparse
import hashlib
import json
import zlib
from base64 import b64encode
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
S12 = HERE.parent / "20261223_blackwood_diagnosis/calibrated"
THEME = HERE.parents[2] / "tools/pages/theme.css"


def phase_tables(basin, flow):
    tables = {}
    for name in [
        "scores",
        "means",
        "stations",
        "grids",
        "floods",
        "water",
        "sediment",
        "audit",
        "conditions",
    ]:
        df = pd.read_csv(basin / f"{name}.csv")
        tables[name] = df.astype(object).where(df.notna(), None).to_dict("records")
    daily = pd.read_csv(basin / "daily.csv")
    assert daily.pop("date").equals(flow.date)
    tables["daily"] = daily.to_dict("list")
    for entry in (basin / "stations.sha256").read_text().splitlines():
        digest, name = entry.split()
        path = basin / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Station history differs from the basin replay: {path}")
        days = pd.read_csv(path).query("date >= '1982-01-01'").reset_index(drop=True)
        assert days.date.equals(flow.date)
        tables[path.stem] = days[["swe", "depth"]].to_dict("list")
    return tables


def payload(scratch, basin):
    forest = scratch.parent / "forest"
    # Keep the published CSV precision. Reuse station and hill columns across pairs.
    snow = pd.read_csv(scratch / "daily.csv")
    flow = pd.read_csv(S12 / "daily.csv")
    assert (
        flow.date.tolist()
        == pd.date_range("1982-01-01", "2025-12-31").strftime("%Y-%m-%d").tolist()
    )
    station = [
        "obs_swe",
        "obs_depth",
        "obs_density",
        "obs_p",
        "obs_change",
        "obs_low",
        "obs_high",
        "PREC",
        "WTEQ",
        "SNWD",
        "TMIN",
        "TMAX",
        "strict",
        "gain_gt_p",
        "p_down",
    ]
    hill = ["low", "high", "source"] + [
        f"{mode}_{k}"
        for mode in "DS"
        for k in ["p", "change", "swe", "depth", "density", "rm"]
    ]
    tables = {"flow": flow, "scores": pd.read_csv(S12 / "scores.csv")}
    for (site, h), rows in snow.groupby(["site", "hill"]):
        assert rows.date.tolist() == flow.date.tolist()
        for name, fields in [(f"site{site}", station), (f"hill{h}", hill)]:
            series = rows[fields].reset_index(drop=True)
            if name in tables:
                assert tables[name].equals(series)
            tables[name] = series
    for h in snow.hill.unique():
        name = f"hill{h}"
        native = pd.read_csv(forest / f"{name}.csv")
        assert native.pop("date").equals(flow.date)
        tables[name] = tables[name].join(native)
    keys = {
        "years": ["lag", "wy", "obs_peak_date", "dry_days"],
        "samples": ["lag", "period", "kind", "sample", "days", "years", "strict"],
        "spells": ["kind", "temp", "days", "spells"],
        "storm": ["lag", "start", "end"],
    }
    for key, source in {
        "gaps": "forest/gaps",
        "pairs": "snow/inventory",
        "years": "snow/years",
        "samples": "snow/samples",
        "spells": "snow/spell_summary",
        "events": "outlet/events",
        "soil": "soil/events",
        "seasons": "outlet/years",
        "means": "outlet/means",
        "storm": "snow/events",
        "ward": "soil/ward",
        "daily": "outlet/daily",
        "trace": "outlet/infiltration",
        "grids": "spatial/comparison",
        "water": "spatial/balance",
        "coverage": "spatial/coverage",
        "peaks": "spatial/peaks",
    }.items():
        t = pd.read_csv(HERE / f"{source}.csv")
        if key in ("years", "storm"):
            t = t[t.lag == 0]
        if key in keys:
            f = pd.read_csv(forest / f"{key}.csv")
            on = ["site", "hill"] + keys[key]
            t = t.merge(
                f[on + [c for c in f if c.startswith("F_")]],
                on=on,
                how="left",
                validate="1:1",
            )
            assert len(t) == len(f) and t.filter(regex="^F_").notna().any(axis=1).all()
        elif key in ("events", "soil", "seasons", "means"):
            f = pd.read_csv(forest / f"{key}.csv")
            assert len(f) == len(t[t["mode"] == "D"])
            t = pd.concat([t, f], ignore_index=True)
        tables[key] = t
    # Avoid fixed decimal truncation of small scientific values.
    raw = {"phase": phase_tables(basin, flow)}
    for name, df in tables.items():
        if name.startswith(("site", "hill")) or name == "flow":
            raw[name] = {
                k: [None if pd.isna(v) else v for v in seq.tolist()]
                for k, seq in df.items()
            }
        else:
            raw[name] = df.astype(object).where(df.notna(), None).to_dict("records")
    blob = json.dumps(raw, allow_nan=False, separators=(",", ":")).encode()
    return b64encode(zlib.compress(blob, level=9)).decode()


def render(scratch, basin, dest):
    for f in [*(HERE / "basin").glob("*.csv"), HERE / "basin/stations.sha256"]:
        if f.read_bytes() != (basin / f.name).read_bytes():
            raise ValueError(
                f"Reproduce the basin comparison before rendering. Mismatch in {f.name}"
            )
    for study in ["snow", "forest"]:
        for path in (HERE / study).glob("*.csv"):
            if path.read_bytes() != (scratch.parent / study / path.name).read_bytes():
                raise ValueError(
                    f"Reproduce S13 before rendering. Mismatch in {path.name}"
                )
    page = (HERE / "viewer.html").read_text()
    page = page.replace(
        "/*SCRIPT*/",
        (HERE / "report.js").read_text() + "\n" + (HERE / "basin/phase.js").read_text(),
    )
    page = page.replace("/*THEME*/", THEME.read_text()).replace(
        "__PAYLOAD__", payload(scratch, basin)
    )
    dest.write_text(page)
    print(f"{dest} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snow", type=Path, help="snow directory created by verify.sh")
    parser.add_argument("basin", type=Path, help="verified basin analysis directory")
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    render(args.snow, args.basin, args.html)
