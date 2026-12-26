"""Extend the archived bulk weather to bare days without changing the host trajectory."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "enthalpy"))

# isort: split
from build_heat import kernel, prior, replace
from measure_heat import CODES, KEYS, SITES, ledger
from run_heat import compare


def build(work):
    src = prior.build.source(work / "build")
    path = src / "src/continuous/winter.rs"
    s = kernel(path.read_text(), "zero", True)
    s = replace(
        s,
        "heatlog(hour,start_c,met,phase,frozen);",
        "heatlog(hour,start_c,met,phase,frozen,sky.cloud_fraction);",
    )
    s = replace(s, "p:Phase, fresh:Depth)", "p:Phase, fresh:Depth, cloud:f32)")
    s = replace(s, "p.cold_h,fresh as f64]", "p.cold_h,fresh as f64,cloud as f64]")
    path.write_text(s)
    driver = path.with_name("driver.rs")
    line = "pack.depth = ini.thaw_line[0] as Depth;"
    s = replace(driver.read_text(), line, line + " pack.initialize_ice();")
    # This separate snow object has no arrivals and never touches the host
    # pack, soil, pending tail, previous temperature or RNG.
    s = replace(
        s,
        "                pack.end_winter();",
        """
                let mut sample = winter::Input::default();
                sample.air=air;
                winter::Snow::default().step(
                    d,julian,sky,geo.radlat,plant.cover,snow_params,sample,
                    false,year==1 && julian==1,|_,_,_,_,_| {}
                )?;
                pack.end_winter();""",
    )
    driver.write_text(s)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--jobs", "14"], cwd=src, check=True
    )
    shutil.copy2(src / "target/release/wepp-forest-rs", work / "weather")


def jobs():
    return [(s, m, k) for k in KEYS for s in SITES.index for m in "DS"]


def capture(item):
    work, archive, site, mode, case = item
    tag = mode + "-" + case
    base = archive / "thermal" / str(site) / tag
    path = work / str(site) / tag
    path.mkdir(parents=True)
    for f in (base / "zero").iterdir():
        if f.is_file() and f.suffix != ".log":
            shutil.copy2(f, path / f.name)
    with (path / "log").open("w") as log:
        subprocess.run(
            [work / "weather", "hillslopes", "out", tag + ".toml", "--threads", "1"],
            cwd=path,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    compare(path / "out", base / "zero/out")
    stats = {"site": site, "mode": mode, "case": case}
    h = ledger(path, "hours", 16, stats)
    t = ledger(path, "temperature", 12, stats)
    assert len(h) == len(t) == len(CODES)
    assert np.array_equal(h[:, 0, 0], CODES)
    assert (h[:, :, 1] == np.arange(1, 25)).all()
    old = {}
    a = ledger(base / "zero-audit", "hours", 16, old)
    b = ledger(base / "zero-audit", "temperature", 11, old)
    idx = CODES.get_indexer(a[:, 0, 0])
    assert (
        min(idx) >= 0
        and np.array_equal(a, h[idx])
        and np.array_equal(b, t[idx, :, :11])
    )
    active = np.zeros(len(h), dtype=bool)
    active[idx] = True
    assert not h[~active, :, 2:].any()
    stats["hours_matched"] = 24 * len(idx)
    stats["hours_added"] = 24 * (len(h) - len(idx))
    stats["wat_sha256"] = hashlib.sha256(
        (path / "out/interchange/H.wat.parquet").read_bytes()
    ).hexdigest()
    print(site, tag, "matched", flush=True)
    return stats


if __name__ == "__main__":
    work, archive = [Path(p).resolve() for p in sys.argv[1:]]
    work.mkdir(exist_ok=True)
    build(work)
    # Check the prepared station climates via their pinned digests.
    for s in SITES.index:
        for case in KEYS:
            for m in "DS":
                label = case.split("-")[1]
                digest = hashlib.sha256(
                    (
                        archive
                        / "thermal"
                        / str(s)
                        / (m + "-" + case)
                        / "zero"
                        / (label + ".cli.parquet")
                    ).read_bytes()
                ).hexdigest()
                assert (
                    f"{s} {label} {digest}"
                    in (HERE.parent / "air/climate.txt").read_text().splitlines()
                )
    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(capture, [(work, archive, *j) for j in jobs()]))
    pd.DataFrame(rows).to_csv(HERE / "weather.csv", index=False)
