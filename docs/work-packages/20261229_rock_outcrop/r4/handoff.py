"""Independent PS02 v3 terminal projection. The pinned router validates interval and state schemas."""

import concurrent.futures as cf
import hashlib
import json
import struct
import sys
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from stage import PKG, sha

sys.path.insert(0, str(PKG / "r2"))
from columns_r4 import LOC, TOE
from reduce import raw

SLOT = "<IiHBIHIII"
MISSING = np.array(
    [
        (j == 366 and not pd.Timestamp(y, 1, 1).is_leap_year)
        for y in range(1980, 2004)
        for j in range(1, 367)
    ]
)


def projection(data, hill, classes=None):
    get = struct.unpack_from
    assert get("<HH", data, 8) == (3, 0)
    end = get("<I", data, 13)[0]
    assert get("<IIi", data, end) == (hill, 24, 1980)
    n = 24 * 366
    start = data.index(struct.pack("<IIiH", n, 1, 1980, 1), end)
    table = start + 4 + 29 * n
    assert get("<I", data, table)[0] == 24
    out = np.zeros((n, 5))
    for i in range(24):
        pos, size = get("<QI", data, table + 4 + 37 * i + 12)
        buf = zlib.decompress(data[pos : pos + size])
        cursor = 0
        for j in range(366):
            k = i * 366 + j
            row = get(SLOT, data, start + 4 + 29 * k)
            kind = row[3]
            at, length = row[-3:-1]
            assert at == cursor and row[:4] == (i + 1, 1980 + i, 1 + j, kind)
            assert get("<IiHBHH", buf, at) == (*row[:4], 0, 25)
            b = at + 15
            assert 0 <= kind <= 2
            if kind == 2:
                out[k, 0] = get("<q", buf, b + 32)[0] * 1e-9
                assert get("<I", buf, b + 380)[0] == 24
                out[k, 4] = sum(get("<24d", buf, b + 384))
                assert get("<I", buf, b + 576)[0] == 864
                if classes is not None:
                    bins = np.frombuffer(
                        buf, dtype="<f8", count=864, offset=b + 580
                    ).reshape(144, 6)
                    classes[k] = bins[:, 1:].cumsum(axis=0)[-1]
            if kind:
                q = b + (40 if kind == 2 else 0)
                lat, tile = get("<q8xq", buf, q + 8)
                out[k, 1:3] = lat * 1e-9, tile * 1e-9
            out[k, 3] = get("<d", buf, b + (0, 32, 7492)[kind])[0]
            cursor += length
        assert cursor == len(buf)
    assert not out[MISSING].any() and not out[:, 2].any()
    return out[~MISSING]


def measure(task):
    root, r, control, digest = task
    p = root / r.arm / str(r.hill)
    assert (p / "ok").read_text() == digest and sha(p / "fractions") == r.fraction_sha
    info = {
        "hill": r.hill,
        "arm": r.arm,
        "water_sha": sha(p / "water"),
        "terminal_sha": sha(p / "terminal"),
    }
    data = (p / "pass.hbp").read_bytes()
    info["hbp"] = hashlib.sha256(data).hexdigest()
    if r.arm == "A":
        assert info["hbp"] == control, (r.hill, "archived pass mismatch")
    for line in (p / "log").read_text().splitlines():
        if line.startswith("balance="):
            name, days, drift, peak, bound = line.split()[:5]
            key = name.split("=")[1]
            assert days == "days=8766"
            v = abs(float(peak.split("=")[1]))
            assert v <= float(bound.split("=")[1])
            info[key + "_residual_m3"] = v
            info[key + "_drift_m3"] = float(drift.split("=")[1])
        if line.startswith("cost,"):
            wall, user, sys_s, rss = map(float, line.split(",")[1:])
            info.update(wall_s=wall, cpu_s=user + sys_s, rss_kib=int(rss))
    assert (
        all(
            k + "_residual_m3" in info
            for k in ["link", "soil", "hill", "surface", "lateral"]
        )
        and "wall_s" in info
    )
    w, t = raw(p, r.ofes)
    a = w["area"][0]
    assert (
        np.all(w["area"] == a)
        and np.all(w["f"] == w["f"][0])
        and np.all((w["f"][0] > 0) & (w["f"][0] <= 1))
    )
    np.testing.assert_allclose(a.sum(), r.area, rtol=4 * np.finfo(np.float32).eps)
    wire = projection(data, r.hill)
    assert np.isfinite(wire).all() and wire.min() >= 0
    for k, j in [("surface", 0), ("lateral", 1)]:
        v = t[k]
        assert np.all(np.abs(wire[:, j] - v) <= 0.5e-9 + 2 * np.spacing(v)), (r.hill, k)
        info[k + "_round_m3"] = float(np.max(abs(wire[:, j] - v)))
    np.testing.assert_array_equal(wire[:, 3], t["recharge"])
    info["mass_delta_kg"] = float(np.max(abs(t["sediment"] - wire[:, 4])))
    np.testing.assert_allclose(wire[:, 4], t["sediment"], rtol=1e-12, atol=1e-10)
    info["basal_delta_m3"] = float(np.max(abs(t["recharge"] - w["deep"] @ a)))
    info["max_day_sed_residual_kg"] = float(
        np.max(abs(t["completed"] - t["deposition"] - t["sediment"]))
    )
    info["closing_pending_kg"] = float(
        (t["detachment"] - t["deposition"] - t["sediment"]).sum()
    )
    info["area_m2"] = float(a.sum())
    values = np.column_stack(
        [*(w[k] @ a for k in LOC), *(t[k] for k in TOE), wire[:, [0, 1, 4]]]
    )
    assert np.isfinite(values).all() and np.min(values) >= 0, (
        r.arm,
        r.hill,
        values.min(),
    )
    np.save(p / "flux.npy", values)
    (p / "checked.json").write_text(json.dumps(info, allow_nan=False))
    return r.arm, r.hill


def follow(root, base, arms):
    digest = sha(root / "solver")
    keys = pd.read_csv(base / "verified.csv").set_index("hill").new_sha256
    c = pd.read_csv(root / "results/cases.csv")
    waiting = list(c[(c.arm == c.source) & c.arm.isin(arms)].itertuples())
    with cf.ProcessPoolExecutor(3) as pool:
        while waiting:
            todo = []
            for r in waiting.copy():
                p = root / r.arm / str(r.hill)
                if (p / "ok").exists():
                    waiting.remove(r)
                    todo.append(
                        (root, SimpleNamespace(**r._asdict()), keys.at[r.hill], digest)
                    )
                elif (p / "log").exists() and (p / "log").read_text()[-150:].find(
                    "cost,"
                ) >= 0:
                    time.sleep(1)
                    assert (p / "ok").exists(), p
            for a, h in pool.map(measure, todo):
                print(a, h, flush=True)
            if waiting and not todo:
                time.sleep(8)


if __name__ == "__main__":
    follow(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:])
