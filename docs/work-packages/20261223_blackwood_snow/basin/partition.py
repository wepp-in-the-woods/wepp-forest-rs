"""Extract rain and snowfall before retention using the original hourly snow solver."""

import argparse
import json
import shutil
import subprocess
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from hills import AREA_M2, DATES, HERE, MODES, SITES

KEYS = ["D", "HD", "S", "HS"]


def build(tmp):
    source = Path("src/continuous")
    tmp.mkdir(exist_ok=True)
    (tmp / "standard").mkdir(exist_ok=True)
    for module in ("phase", "solar", "portable"):
        shutil.copy(source / f"{module}.rs", tmp)
    shutil.copy(HERE / "probe.rs", tmp)
    text = (source / "winter.rs").read_text()
    for anchor, extra in [
        (
            "pub(super) struct WinterRelease {",
            "pub snow_mm:f64, pub rain_mm:f64, pub next_rst:f32,",
        ),
        (
            "let mut out = [0.; 24];",
            "let (mut snow_mm,mut rain_mm)=(0.,0.); let mut next_rst=f32::INFINITY;",
        ),
        ("            if snow > 0. {\n                // WINTER", None),
        ("Ok(WinterRelease {", "snow_mm, rain_mm, next_rst,"),
    ]:
        assert text.count(anchor) == 1, anchor
        if extra is None:
            extra = """if water > 0. && temp > params.rst as f32 {
                         next_rst = next_rst.min(temp);
                     }
                     snow_mm += (f64::from(water)-f64::from(rain))*1000.;
                     rain_mm += f64::from(rain)*1000.;"""
            text = text.replace(anchor, extra + anchor)
        else:
            text = text.replace(anchor, anchor + extra)
    (tmp / "winter.rs").write_text(text.replace("pub(super)", "pub(crate)"))
    artifacts = subprocess.check_output(
        ["cargo", "build", "--release", "--locked", "--message-format=json"], text=True
    )
    args = [
        "rustc",
        "--edition=2024",
        "-O",
        str(tmp / "probe.rs"),
        "-o",
        str(tmp / "probe"),
    ]
    for item in map(json.loads, artifacts.splitlines()):
        if item["reason"] != "compiler-artifact":
            continue
        name = {
            "wepp_forest_input_contract": "openwepp_input_contract",
            "wepp_forest_climate": "openwepp_climate_runtime_adapter",
        }.get(item["target"]["name"])
        if name in ("openwepp_input_contract", "openwepp_climate_runtime_adapter"):
            lib = Path(item["filenames"][0])
            args.extend(["-L", f"dependency={lib.parent}", "--extern", f"{name}={lib}"])
    subprocess.run(args, check=True)


def one(job):
    h, legacy, work, tmp = job
    roots = [
        (work if k.startswith("H") else legacy) / "full" / MODES[k[-1]] for k in KEYS
    ]
    inputs = roots[0] / "runs" / f"p{h}"
    config = tomllib.loads(inputs.with_suffix(".run.toml").read_text())
    params = config["inputs"]["snow"]
    rst = params.get("rain_snow_threshold_c", params.get("rst"))
    assert params.get("precipitation_phase", "legacy_rst") == "legacy_rst"
    other = tomllib.loads((roots[1] / "runs" / f"p{h}.run.toml").read_text())["inputs"][
        "snow"
    ]
    assert other["precipitation_phase"] == "harder_pomeroy_hourly"
    offset = other.get("hp_phase_temperature_offset_c", 0.0)
    for settings in (params, other):
        assert (settings["newsnw"], settings["ssd"]) == (100.0, 250.0)

    def table(run, kind, cols):
        p = run / f"hills/{h}/interchange/H.{kind}.parquet"
        return pq.ParquetFile(p).read(columns=cols, use_threads=False)

    area = (
        table(roots[0], "wat", ["Area"])["Area"]
        .to_numpy()
        .reshape(len(DATES), -1)[0]
        .astype(float)
    )
    n = len(area)
    cover = table(roots[0], "element", ["Cancov"])["Cancov"].to_numpy().reshape(-1, n)
    # Only use constant canopies as independent whole-pack controls.
    fixed = (cover == cover[0]).all(axis=0)
    refs = np.stack(
        [
            np.stack(
                [
                    col.to_numpy().reshape(-1, n).T
                    for col in table(root, "wat", ["P", "Snow-Water", "RM"]).columns
                ],
                axis=-1,
            )
            for root in roots
        ],
        axis=1,
    )
    opening = np.zeros(refs.shape[:-1], dtype="u1")
    opening[:, :, 1:] = refs[:, :, :-1, 1] > 0
    raw = subprocess.check_output(
        [tmp / "probe", inputs, str(rst), str(offset), *map(str, cover[0] / 100)],
        input=opening.tobytes(),
    )
    values = np.frombuffer(raw, "<f8").reshape(n, 4, len(DATES), 6)
    for index in range(4):
        for j in range(3):
            ref = refs[:, index, :, j]
            diff = values[:, index, :, j] - ref
            if j:
                diff[~fixed] = 0
            if np.any(diff):
                i, t = np.unravel_index(np.argmax(abs(diff)), diff.shape)
                raise ValueError(
                    (
                        h,
                        KEYS[index],
                        i + 1,
                        DATES[t],
                        j,
                        ref[i, t],
                        values[i, index, t, j],
                        np.count_nonzero(diff),
                    )
                )
    assert np.isfinite(values[..., 3:]).all() and (values[..., 3:] >= 0).all()
    assert not values[..., 5].any(), "trace precipitation requires separate reporting"
    weighted = (values * area[:, None, None, None]).sum(axis=0)
    return weighted, area.sum(), fixed.sum()


def main(archive, work, workers, legacy=None):
    original = legacy is None
    if original:
        legacy = archive / "P25"
    tmp = work / "probe"
    build(tmp)
    total = np.zeros((4, len(DATES), 6))
    cols = {}

    def collect(prefix, values):
        for m, rows in zip(KEYS, values, strict=True):
            for name, col in zip(
                ["snow", "rain", "omitted"], rows[:, 3:].T, strict=True
            ):
                cols[prefix + m + "_" + name] = col

    checked = 0
    with ProcessPoolExecutor(workers) as pool:
        for h, (results, area, fixed) in enumerate(
            pool.map(one, [(h, legacy, work, tmp) for h in range(1, 602)]), 1
        ):
            checked += fixed
            total += results
            if h in SITES:
                collect(f"H{h}_", results / area)
    print(checked, "fixed-cover OFEs matched all snow stocks and releases")
    total /= AREA_M2
    collect("", total)
    for m, rows in zip(KEYS, total, strict=True):
        folder = work / "analysis" if m.startswith("H") else (
            archive if original else legacy / "analysis"
        )
        path = folder / f"{m[-1]}.csv"
        ref = pd.read_csv(path, index_col="date", parse_dates=True)
        assert ref.index.equals(DATES)
        np.testing.assert_allclose(rows[:, 0], ref.precip, rtol=1e-11)
        print(
            m,
            "max absolute daily P - rain - snow - omitted (mm)",
            abs(rows[:, 0] - rows[:, 3:].sum(axis=1)).max(),
        )
        cols[m + "_swe"] = ref.swe.to_numpy()
        cols[m + "_p"] = ref.precip.to_numpy()
        cols[m + "_liquid"] = ref.liquid.to_numpy()
    f = pd.read_csv(archive / "F.csv", index_col="date", parse_dates=True)
    assert f.index.equals(DATES)
    cols["F_swe"] = f.swe.to_numpy()
    df = pd.DataFrame(cols, index=DATES).loc["1982":]
    df.to_csv(work / "analysis/partition.csv", index_label="date", float_format="%.10g")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--workers", type=int, default=12)
    a = p.parse_args()
    main(a.archive, a.work, a.workers)
