"""Cross the two finer liquid histories before December 16, then restore full coupling."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5"))
from inspect_planes import audit, load
from sync_build import replace
from sync_histories import launch

SIZES = (80, 160)


def build(root):
    folder = root / "midmonth"
    folder.mkdir()
    model = folder / "model"
    shutil.copytree(root / "model", model)
    driver = model / "src/continuous/scheduled.rs"

    def marker(d):
        return f'day_index=={(d - date(1980, 1, 1)).days} && std::path::Path::new("stocks").exists()'

    driver.write_text(
        replace(
            driver.read_text(), marker(date(1997, 1, 1)), marker(date(1996, 12, 16))
        )
    )
    with (folder / "build.log").open("w") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--release", "-j", "6"],
            cwd=model,
            check=True,
            stdout=log,
            stderr=log,
        )
        print(
            hashlib.sha256(
                (model / "target/release/wepp-forest-rs").read_bytes()
            ).hexdigest(),
            file=log,
        )


def prior(source, n):
    with (source / f"D-room-{n}/1.err").open("rb") as f:
        rows = []
        for x in f:
            if x.startswith(b"ROOT,1996,350,"):
                rows.append(np.fromstring(x[5:], sep=","))
                if len(rows) == n:
                    break
    a = np.array(rows)
    assert (a[:, 2] == np.arange(1, n + 1)).all()
    layers = a[:, 12:].reshape(n, 6, 7)
    assert not layers[:, :, 3].any()
    return layers[:, :, 2]


def run(root):
    build(root)
    source = root / "integrated/0.5-8/blackwood"
    original = {n: prior(source, n) for n in SIZES}

    def replay(pair):
        n, h = pair
        old = original[h]
        mapped = np.repeat(old, max(1, n // h), axis=0).reshape(n, -1, 6).mean(axis=1)
        np.testing.assert_allclose(
            mapped.mean(axis=0),
            old.mean(axis=0),
            rtol=4 * n * np.finfo(float).eps,
            atol=0,
        )
        case = root / "midmonth" / f"{n}-{h}"
        case.mkdir()
        np.savetxt(
            case / "stocks", np.c_[original[n].ravel(), mapped.ravel()], fmt="%.17g"
        )
        launch(root / "midmonth", case, "0.5 8 integrated", source / f"D-room-{n}")

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(replay, [(n, h) for n in reversed(SIZES) for h in SIZES]))


def inspect_case(root, n, h, label):
    base = root / "integrated/0.5-8/blackwood" / f"D-room-{n}"
    ref = pd.read_parquet(base / "summary.parquet")
    case = root / "midmonth" / label
    x, events, _, meta = load(
        case,
        {"hill": 1, "soil_cells": n, "mode": "D", "basin": "blackwood"},
        root / "midmonth",
    )
    pd.testing.assert_frame_equal(
        x.loc[:"1996-12-15"],
        ref.loc[:"1996-12-15"],
        check_exact=True,
        check_freq=False,
    )
    if n == h:
        pd.testing.assert_frame_equal(ref, x, check_exact=True, check_freq=False)
        assert (base / "hills/1/H1.hbp").read_bytes() == (
            case / "hills/1/H1.hbp"
        ).read_bytes()
    with (case / "1.err").open("rb") as f:
        applied = np.array(
            [float(line.split(b",")[1]) for line in f if line.startswith(b"SWAP,")]
        )
    stock = np.loadtxt(case / "stocks").reshape(n, 6, 2)
    np.testing.assert_allclose(
        (stock[:, :, 1] - stock[:, :, 0]).sum(axis=1),
        applied,
        atol=6 * np.finfo(float).eps,
        rtol=0,
    )
    dec = x.loc["1996-12-16":"1996-12-31"]
    storm = events["1997-01-01"].sum(axis=0)
    np.testing.assert_allclose(
        storm,
        x.loc["1997-01-01", ["surface", "lateral"]],
        rtol=5 * np.finfo(np.float32).eps,
        atol=24e-6 / 12800,
    )
    return {
        "grid_m": 80 / n,
        "prior_grid_m": 80 / h,
        "opening_mm": stock[:, :, 1].sum(axis=1).mean() * 1000,
        "applied_mm": applied.mean() * 1000,
        "layer_l1_mm": abs(stock[:, :, 1] - stock[:, :, 0]).sum(axis=1).mean() * 1000,
        "dec_lateral": dec.lateral.sum(),
        "dec_surface": dec.surface.sum(),
        "dec_et": dec.et.sum(),
        "dec_basal": dec.basal.sum(),
        "closing_mm": dec.soil.iloc[-1],
        "jan_surface": storm[0],
        "jan_lateral": storm[1],
        "stocks_sha256": hashlib.sha256((case / "stocks").read_bytes()).hexdigest(),
        **meta,
        **audit(case, n, 8, 0.5, "D"),
    }


def summarize(root):
    rows = [inspect_case(root, n, h, f"{n}-{h}") for n in SIZES for h in SIZES]
    pd.DataFrame(rows).to_csv(root / "midmonth.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    (summarize if len(sys.argv) > 2 else run)(Path(sys.argv[1]).resolve())
