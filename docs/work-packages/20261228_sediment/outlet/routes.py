"""Generate complete MC4 and interval R3 histories under common GW7 passes."""

import csv
import json
import shutil
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from hills import GW, HERE, sha

sys.path.insert(0, str(HERE.parent / "calibration"))
from metrics import save, score

WATER = {"local0": 0.0, "local50": 0.5, "local100": 1.0}
GAUGE = "out/interchange/gauge_groundwater.parquet"
DATES = pd.date_range("1980-01-01", "1992-12-31")


def recession():
    area = pd.read_csv(
        HERE.parents[1] / "20261227_subsurface_hydrology/d7b/blackwood/hills.csv"
    ).area.sum()
    obs = score.observations()[0].mean_m3_s * 86400000 / area
    slopes = []
    for year in range(1982, 1993):
        series = obs.loc[f"{year}-07-01" : f"{year}-09-29"]
        assert len(series) == 91 and (series > 0).all()
        slopes.append(np.polyfit(np.arange(len(series)), series**-0.5, 1)[0])
    assert np.median(slopes) > 0
    return float(np.median(slopes) ** 2)


def readgrid():
    with (HERE / "grid.csv").open() as f:
        return {
            row["run"]: {k: float(v) for k, v in row.items() if k != "run"}
            for row in csv.DictReader(f)
        }


def stage(src, path, frac, params):
    runs = path / "runs"
    runs.mkdir(parents=True)
    control = src / "runs/width.toml"
    with (GW / "gw01/inputs.csv").open() as f:
        assert sha(control) == next(
            r["deck_sha256"] for r in csv.DictReader(f) if r["case"] == "Rule"
        )
    cfg = control.read_text()
    for key, file in tomllib.loads(cfg)["inputs"].items():
        if isinstance(file, str) and key != "gwcoeff":
            shutil.copyfile(control.parent / file, runs / file)
    cfg = (
        cfg.replace("runfile-v1", "runfile-v2")
        .replace("years = 46", "years = 13")
        .replace('gwcoeff = "gwcoeff.txt"\n', "")
        .replace('channel = "pw0.chn"', 'channel = "gw.channel.toml"')
        .replace("../output/", "../../output/")
    )
    cfg += f"\n[inputs.aquifer]\ninitial_storage_mm = 0.0\nrecession_per_mm_day = {recession()}\n"
    k = float("%.12g" % (params["k"] * 1e-6))
    c = params["critical_pa"]
    channel = runs / "pw0.chn"
    soil = runs / "pw0.sol"
    for p, old, new in [
        (soil, b"1 10000 0.0001", b"0 0 0"),
        (soil, b"1e-06 19.0", f"{k} {c}".encode()),
        (channel, b"0.04 1e-06 19.0 ", f"0.04 {k} {c} ".encode()),
    ]:
        b = p.read_bytes()
        assert b.count(old) == 315
        p.write_bytes(b.replace(old, new))
    cfg += f"""
[inputs.channel_sediment]
settling_factor = {params["settling"]}
remobilization_share = {params["share"]}
[inputs.r3_response]
onset_ratio = {params["onset_pa"] / c}
settling_exponent = {params["power"]}
"""
    (runs / "width.toml").write_text(cfg)
    text = 'schema = "wepp-forest-channel-groundwater-v1"\nhydraulics = "pw0.chn"\n'
    for i in range(1, 316):
        text += f"""
[[reaches]]
reach_id = {i}
drainable_depth_m = 0.6
shallow_turnover_days = 10.0
local_return_fraction = {frac}
initial_shallow_fraction = 0.0
"""
    (runs / "gw.channel.toml").write_text(text)


def gauge(folder):
    d = pd.read_parquet(folder / GAUGE)
    d.index = pd.DatetimeIndex(d.date)
    assert d.index.equals(DATES)
    np.testing.assert_allclose(
        d.gauge_m3, d.routed_m3 + d.regional_gain_m3, atol=1e-9, rtol=1e-12
    )
    return d


def water(root):
    obs, load, event, _ = score.observations()
    q = obs.mean_m3_s.loc[load.index]
    rows = []
    for name, frac in WATER.items():
        g = gauge(root / name)
        d = g.loc[q.index]
        m = d.gauge_m3 / 86400
        stats = score.flow(m, q)
        rows.append(
            dict(
                run=name,
                f=frac,
                **stats,
                observed_low7=q.rolling(7).mean().min(),
                model_low7=m.rolling(7).mean().min(),
                obs_peak=q.max(),
                model_peak=m.max(),
                obs_event_Mm3=q[event > 0].sum() * 0.0864,
                event_Mm3=d.gauge_m3[event > 0].sum() / 1e6,
                gain_Mm3=d.regional_gain_m3.sum() / 1e6,
                routed_Mm3=d.routed_m3.sum() / 1e6,
                event_routed_Mm3=d.routed_m3[event > 0].sum() / 1e6,
                max_water_error_m3=g.basin_residual_m3.abs().max(),
            )
        )
    return pd.DataFrame(rows).sort_values("joint", ascending=False)


def main(src, exe, root, jobs, threads, names):
    assert sha(exe) == json.loads((GW / "gw7/evidence.json").read_text())["executable"]
    grid = readgrid()
    if all(n in WATER for n in names):
        selected = None
    else:
        assert not set(names).intersection(WATER)
        selected = water(root).iloc[0]["run"]
        print("Frozen water scenario", selected, flush=True)

    def run(name):
        path = root / name
        stage(src, path, WATER[selected or name], grid[name if selected else "control"])
        with (path / "route.log").open("w") as log:
            res = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    exe,
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    threads,
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=path,
                stdout=log,
                stderr=log,
                check=False,
            )
        print(name, res.returncode, flush=True)
        return res.returncode

    with ThreadPoolExecutor(max_workers=int(jobs)) as pool:
        failed = [name for name, status in zip(names, pool.map(run, names)) if status]
        if failed:
            raise RuntimeError(f"Check route.log for {failed}")
    if not selected and all((root / n / GAUGE).exists() for n in WATER):
        table = water(root)
        save(table, root / "water.csv")
        print(table.to_string(index=False))


if __name__ == "__main__":
    main(*[Path(p).resolve() for p in sys.argv[1:4]], *sys.argv[4:6], sys.argv[6:])
