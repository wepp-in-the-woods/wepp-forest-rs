"""Route the full network twice per soil, using the D7a1 reservoir replay at 0.04."""

import fcntl
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from campaign import CONTROL, HASH, SOILS, simulate

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import reduce as ledger
from run_case import command

DATES = ledger.calendar("cedar")
SAMPLE = [157, 854, 15, 477, 429, 395]  # K extremes and 2 through 5 OFEs
N = 864


def slower(base, home):
    runs = home / "runs"
    runs.mkdir(parents=True)
    (home / "output").mkdir()
    for src in (base / "runs").iterdir():
        target = runs / src.name
        if src.name == "gwcoeff.txt":
            data = src.read_text()
            assert data.count("0.12\t") == 1
            target.write_text(data.replace("0.12\t", "0.04\t"))
        else:
            target.symlink_to(src)


def direct(root, label, model):
    check = root / "direct" / label
    slower(root / label, check)
    simulate.model = model
    with ThreadPoolExecutor(3) as pool:
        assert not any(pool.map(simulate.simulate, [(check, i) for i in SAMPLE]))


def release(home, slow, folder, target):
    # The production pass contains rounded discharge. Reconstruct from
    # daily recharge independently, using the driver's pre-reporting area.
    recharge = np.empty((len(DATES), N))
    actual = np.empty_like(recharge)
    audit = pd.read_csv(folder / "audit.csv")
    for i in range(1, N + 1):
        f = home / f"hills/{i}/interchange"
        dp = ledger.table(f / "H.wat.parquet", ["Dp"], DATES)["Dp"]
        recharge[:, i - 1] = (dp * ledger.gw.driver_area(home, i)).sum(axis=1) / 1000
        actual[:, i - 1] = ledger.table(f / "H.pass.parquet", ["gwbfv"], DATES)[
            "gwbfv"
        ][:, 0]
        (slow / f"output/H{i}.hbp").symlink_to(home / f"output/H{i}.hbp")
    assert np.isfinite(recharge).all() and recharge.min() >= 0
    predicted = ledger.gw.release(recharge, 0.12)
    np.testing.assert_allclose(
        predicted, actual, rtol=4 * np.finfo("f4").eps, atol=np.finfo("f4").tiny
    )
    values = ledger.gw.release(recharge, 0.04)
    rounded = np.floor(values.astype("f4").astype(float) / 1e-9 + 0.5) * 1e-9
    rounded.astype("<f8").tofile(slow / "release.f64")
    # Reconcile both ledgers, separately from the 0.12 HBP stock metadata.
    stock = values * (1 / 0.04 - 1)
    residual = recharge - rounded - np.diff(stock, axis=0, prepend=0)
    audit["gw_err_m3"] = np.abs(residual).max(axis=0)
    audit.to_csv(target / "audit.csv", index=False)
    land = pd.read_parquet(folder / "land.parquet")
    scale = 1000 / audit.area.sum()
    np.testing.assert_allclose(recharge.sum(axis=1) * scale, land.deep, atol=1e-12)
    land["base"] = rounded.sum(axis=1) * scale
    land["gw"] = stock.sum(axis=1) * scale
    land["delivery"] = land.surface + land.lateral + land.base
    land.to_parquet(target / "land.parquet")
    print(home.name, "all 0.12 checks", np.abs(predicted - actual).max(), flush=True)
    return values


def verify(root, label, values):
    checks = []
    for i in SAMPLE:

        def path(home, i=i):
            return home / f"hills/{i}/interchange"

        src = path(root / label)
        check = path(root / "direct" / label)
        cols = ["runvol", "sbrunv", "gwbfv"]
        a, b = [ledger.table(f / "H.pass.parquet", cols, DATES) for f in (src, check)]
        for key in cols[:2]:
            np.testing.assert_array_equal(a[key], b[key])
        for key in ["Dp", "SoilWaterTotal", "Snow-Water"]:
            x, y = [
                ledger.table(f / "H.wat.parquet", [key], DATES)[key]
                for f in (src, check)
            ]
            np.testing.assert_array_equal(x, y)
        z = b["gwbfv"][:, 0]
        v = values[:, i - 1]
        np.testing.assert_allclose(
            z, v, rtol=4 * np.finfo("f4").eps, atol=np.finfo("f4").tiny
        )
        checks.append(
            {"soil": label, "hill": i, "days": len(z), "max_m3": abs(z - v).max()}
        )
    pd.DataFrame(checks).to_csv(root / f"{label}-checks.csv", index=False)


def network(model, home, workers):
    rc = command(
        home,
        "route",
        [
            model,
            "watershed",
            "runs/pw0.run.toml",
            "out",
            "--threads",
            str(workers),
            "--pass-memory-mib",
            "4096",
        ],
    )
    assert rc == 0


def pair(root, label, work, replay, workers):
    model = work / "d6"
    assert hashlib.sha256(model.read_bytes()).hexdigest() == HASH["binaries"]["d6"]
    base, slow = root / label, root / (label + "04")
    folder, target = [root / "checks" / h.name for h in (base, slow)]
    for d in (folder, target):
        d.mkdir(parents=True)
    slower(base, slow)
    with ThreadPoolExecutor(2) as pool:
        tests = pool.submit(direct, root, label, model)
        ordinary = (
            None if label == "map" else pool.submit(network, model, base, workers)
        )
        ledger.land(base, "cedar", label, folder, map_multiplier=SOILS[label][0])
        values = release(base, slow, folder, target)
        tests.result()
        verify(root, label, values)
        slower_route = pool.submit(network, replay, slow, workers)
        if ordinary:
            ordinary.result()
        ledger.route(base, "cedar", folder)
        if not ordinary:
            meta = json.loads((folder / "summary.json").read_text())
            for key in ("inputs", "passes", "outlet"):
                assert meta[key] == CONTROL[key]
        slower_route.result()
    ledger.route(slow, "cedar", target)


if __name__ == "__main__":
    raw, driver, diagnostic, threads, *labels = sys.argv[1:]
    root = Path(raw).resolve()
    for key in labels:
        # Land and routing queues can overlap. Only a completed pair is reusable.
        with (root / f"{key}.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if all(
                (root / "checks" / k / "all.parquet").exists()
                for k in (key, key + "04")
            ):
                print(key, "already routed")
                continue
            pair(
                root,
                key,
                Path(driver).resolve(),
                Path(diagnostic).resolve(),
                int(threads),
            )
