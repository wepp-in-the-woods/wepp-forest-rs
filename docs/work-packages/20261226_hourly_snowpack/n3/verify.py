"""Manual N3 replay. Run from the repository root with a clean scratch directory."""

import hashlib
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = Path("examples/run-files")
REAL = Path("tests/fixtures/blackwood_snow/runs")
HP = "precipitation_phase='harder_pomeroy_hourly'"
MODEL = "snowpack_model='single_layer_hourly'"
INHERITED = {
    "WEPP_SNOWPACK_MODEL": "legacy_forest",
    "WEPP_COMPACTION_RATE_MULTIPLIER": "0",
    "WEPP_PRECIPITATION_PHASE": "bad",
    "WEPP_HP_PHASE_TEMPERATURE_OFFSET_C": "-20",
}


def files(output):
    return {
        str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(output.rglob("*"))
        if p.is_file()
    }


def compare(a, b):
    x = files(a / "output")
    y = files(b / "output")
    assert x == y and x, (a, b, [k for k in x if x[k] != y.get(k)])


def invoke(exe, root, role, threads=1):
    cmd = (
        ["hillslopes", "output", "h.toml"]
        if role == "h"
        else ["watershed", "w.toml", "output"]
    )
    env = {**os.environ, **INHERITED} if threads > 1 else None
    with (root / (role + ".log")).open("wb") as log:
        subprocess.run(
            [exe, *cmd, "--threads", str(threads)],
            cwd=root,
            check=True,
            stderr=log,
            env=env,
        )


def real(task):
    folder, parent, current, mode, case = task
    root = folder / ("p14-" + mode + "-" + case)
    root.mkdir()
    for name in [
        "p14.man",
        "p14.slp",
        "p14.sol",
        "p14.cli",
        "gwcoeff.txt",
        "pmetpara.txt",
    ]:
        shutil.copy(REAL / name, root)
    base = "p14" + (".standard" if mode == "S" else "") + ".run.toml"
    text = (REAL / base).read_text()
    if case == "explicit":
        text += "\nsnowpack_model='legacy_forest'\n"
    if case in ("hourly", "hp"):
        text = text.replace("ssd = 250.0", MODEL)
        if case == "hp":
            text += "\n" + HP + "\n"
    (root / "h.toml").write_text(text)
    start = time.monotonic()
    invoke(parent if case == "parent" else current, root, "h")
    print(root.name, round(time.monotonic() - start, 2), flush=True)


def blackwood(folder, parent, current):
    tasks = [
        (folder, parent, current, m, k)
        for k in ["parent", "omitted", "explicit", "hourly", "hp"]
        for m in "DS"
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(real, tasks))
    rows = []
    histories = {}
    for m in "DS":

        def location(case, m=m):
            return folder / ("p14-" + m + "-" + case)

        for key in ["omitted", "explicit"]:
            compare(location("parent"), location(key))
        for case in ["omitted", "hourly", "hp"]:
            frame = pd.read_parquet(location(case) / "output/interchange/H.wat.parquet")
            assert not frame.duplicated(["ofe_id", "year", "julian"]).any()
            histories[m, case] = frame.set_index(
                ["ofe_id", "year", "julian"]
            ).sort_index()
            for ofe, g in frame.groupby("ofe_id"):
                assert len(g) == 16802
                rows.append(
                    {
                        "precision": m,
                        "case": case,
                        "ofe": ofe,
                        **metrics(g, "P", "Snow-Water", "RM"),
                    }
                )
    save(folder, "blackwood", rows)
    differences = []
    for case in ["omitted", "hourly", "hp"]:
        primary = histories["D", case]
        for other in ["S"] if case == "omitted" else ["S", "legacy"]:
            reference = (
                histories["S", case] if other == "S" else histories["D", "omitted"]
            )
            assert primary.index.equals(reference.index)
            for field in ["P", "Snow-Water", "RM", "Q", "SoilWaterTotal"]:
                for ofe, a in primary[field].groupby(level=0):
                    b = reference.loc[a.index, field]
                    delta = a - b
                    i = delta.abs().idxmax()
                    differences.append(
                        {
                            "case": case,
                            "reference": other,
                            "ofe": ofe,
                            "field": field,
                            "year": i[1],
                            "julian": i[2],
                            "primary": a[i],
                            "other": b[i],
                            "signed_change": delta[i],
                            "primary_sum": a.sum(),
                            "other_sum": b.sum(),
                        }
                    )
    save(folder, "differences", differences)


def metrics(g, p, swe, rm):
    snow = g[swe]
    peak = g.loc[snow.idxmax()]
    return {
        "days": len(g),
        "p_mm": g[p].sum(),
        "peak_swe_mm": snow.max(),
        "peak_year": int(peak.year),
        "peak_day": int(peak.julian),
        "snow_days": snow.gt(0).sum(),
        "rm_mm": g[rm].sum(),
        "terminal_mm": snow.iloc[-1],
        "p_minus_rm_stock_mm": g[p].sum() - g[rm].sum() - snow.iloc[-1],
    }


def save(folder, name, rows):
    pd.DataFrame(rows).to_csv(
        folder / (name + ".csv"), index=False, float_format="%.11g"
    )


if __name__ == "__main__":
    folder, parent, current = sys.argv[1:]
    folder = Path(folder).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    blackwood(folder, Path(parent).resolve(), Path(current).resolve())
