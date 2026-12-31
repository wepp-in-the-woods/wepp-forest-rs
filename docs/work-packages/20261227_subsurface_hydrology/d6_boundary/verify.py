"""Compare the original and repaired two-year daily and interval outputs at Blackwood 61."""

import math
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))
from panel import digest
from replay import ARC, DIA, HERE
from results import ARCHIVE, load


def production(w):
    import io
    import re

    from extract import read

    err = (w / "before.log").read_text()
    assert (
        "Wave-1 mass imbalance at minute 310" in err
        and "on OFE 318, 1981 day 318" in err
    )
    assert [float(x) for x in re.findall(r"0\.0{40,}\d+", err)] == [
        2.2358301574495e-310,
        2.23583015744783e-310,
    ]
    log = (w / "production.log").read_text()
    balances = re.findall(
        r" balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        " " + log.replace("\n", " "),
    )
    assert {b[0] for b in balances} == {"hill", "surface", "link", "lateral", "soil"}
    for _, n, _, worst, bound in balances:
        assert n == "731" and abs(float(worst)) <= float(bound)
    p = w / "production/61"
    days = pd.date_range("1980-01-01", "1981-12-31")
    x = read(p / "interchange/H.pass.parquet", ["runvol"], days)
    rows = pd.read_csv(
        io.BytesIO(subprocess.check_output([ARCHIVE / "hours", p / "H61.hbp"]))
    )
    v = rows.pivot(index=["year", "julian"], columns="hour", values="surface_m3")
    idx = pd.MultiIndex.from_arrays([days.year, days.day_of_year])
    assert list(v.columns) == list(range(1, 25)) and v.index.isin(idx).all()
    np.testing.assert_allclose(
        v.reindex(idx, fill_value=0).sum(axis=1),
        x["runvol"][:, 0],
        rtol=5 * np.finfo("f").eps,
        atol=24e-9,
    )
    print("production", len(rows), digest(p / "H61.hbp"))


def payloads(path):
    b = path.read_bytes()
    d = b.index(struct.pack("<IIiH", 732, 1, 1980, 1))
    t = d + 4 + 732 * 29
    for block in range(2):
        off, n, size = struct.unpack_from("<QII", b, t + 4 + block * 37 + 12)
        raw = zlib.decompress(b[off : off + n])
        assert len(raw) == size
        for j in range(366):
            idx = d + 4 + 29 * (366 * block + j)
            _, year, day, kind, _, _, pos, count, _ = struct.unpack_from(
                "<IiHBIHIII", b, idx
            )
            yield (year, day, kind), raw[pos : pos + count]


def compare(old, new):
    events = changed = 0
    max_diff = 0.0
    fixes = 0
    for (key, a), (other, b) in zip(payloads(old), payloads(new), strict=True):
        assert key == other
        if key[-1] != 2:
            assert a == b
            continue
        events += 1
        assert a[:595] == b[:595] and a[595 + 864 * 8 :] == b[595 + 864 * 8 :]
        x, y = [
            np.frombuffer(buf, dtype="<f8", count=864, offset=595).reshape(24, 6, 6)
            for buf in [a, b]
        ]
        assert np.array_equal(x[:, :, 0], y[:, :, 0])
        diff = np.abs(x - y)
        changed += np.count_nonzero(diff)
        max_diff = max(max_diff, diff.max())
        if key[:2] == (1981, 355):
            total = struct.unpack_from("<d", a, 399 + 8)[0]
            prior, after = [math.fsum(arr[1, :, 1:].flat) for arr in (x, y)]
            print(total, prior, after, sum(y[1, :, 0]))
            if total != prior:
                assert (total - prior) == 81 * math.ulp(0.0) and total == after
                fixes += 1
    assert max_diff < sys.float_info.min
    return {
        "events": events,
        "changed": changed,
        "largest_change_kg": max_diff,
        "fixes": fixes,
    }


def verify(w, g):
    rel = Path(g) / "blackwood/61/D/candidate"
    old = ARC / "two_year" / rel
    base = w / rel
    assert (base / "exit").read_text().strip() == "0"
    stats = load(base, "1981-12-31")
    guard = pd.read_csv(HERE.parent / "d6_coupled/guard.csv").set_index("grid").loc[g]
    assert all(stats[k] == guard[k] for k in ["wat", "pass"])
    prior = pd.read_parquet(old / "daily.parquet")
    pd.testing.assert_frame_equal(
        pd.read_parquet(base / "daily.parquet")[prior.columns], prior, check_exact=True
    )
    name = "hills/61/H61.hbp"
    assert digest(old / name) == guard.hbp
    audit = compare(old / name, base / name)
    assert audit["fixes"] == int(g == "flux")
    return dict(
        grid=g, **audit, **{k: stats[k] for k in ["wat", "pass", "hbp", "hill_worst"]}
    )


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    production(w)
    for name in ["zero", "adjacent"]:
        result = subprocess.run(
            [ARCHIVE / "hours", DIA / f"{name}.hbp"], check=False, capture_output=True
        )
        assert result.returncode and b"HbpE015" in result.stderr
    df = pd.DataFrame(verify(w, g) for g in ["equal", "flux"])
    print(df.to_string())
    df.to_csv(HERE / "writer.csv", index=False)
