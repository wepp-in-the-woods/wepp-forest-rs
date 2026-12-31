"""Independent hydraulic-property and flux checks in mm and hours."""

import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d1"))
from observe import FIELD, SNOW


def effective(parts):
    width = sum(t for t, k, a in parts)
    return width / sum(t / k for t, k, a in parts), sum(
        t * k * a for t, k, a in parts
    ) / width


def inventory():
    data = []
    for (b, h), g in pd.read_csv(SNOW / "contacts/prepared.csv").groupby(
        ["basin", "hill"]
    ):
        root = FIELD / b / "D-room"
        file = root / "runs" / f"p{h}.sol"
        raw = file.read_bytes()
        lines = iter(
            s for s in raw.decode().splitlines() if s.strip() and not s.startswith("#")
        )
        assert next(lines).strip() == "7778"
        next(lines)
        assert int(next(lines).split()[0]) == len(g)
        table = {}
        with (root / f"{h}.err").open() as f:
            next(f)
            for s in f:
                if not s.startswith("CELL,"):
                    break
                _, i, z, _dz, kv, kh, *_rest = s.split(",")
                table[int(i) + 1, int(z)] = float(kv) * 3.6e6, float(kh) * 3.6e6
        for i in sorted(g.ofe):
            n = int(next(lines).split("'")[-1].split()[0])
            rows = [list(map(float, next(lines).split()[:4])) for _ in range(n)]
            next(lines)
            bottom = min(1800, rows[-1][0])
            for j, top in enumerate(range(0, math.ceil(bottom), 200)):
                start = 0
                parts = []
                for end, _, k, a in rows:
                    t = min(bottom, top + 200, end) - max(start, top)
                    if t > 0:
                        parts.append((t, rows[0][2] if start < 200 else k, a))
                    start = end
                v, l = effective(parts)
                x, y = table.pop((i, j))
                data.append(
                    [
                        b,
                        h,
                        i,
                        j,
                        top,
                        min(bottom, top + 200),
                        ";".join(f"{t:g}*{k:g}*{a:g}" for t, k, a in parts),
                        v,
                        l,
                        x,
                        y,
                        hashlib.sha256(raw).hexdigest(),
                    ]
                )
        assert not table
    frame = pd.DataFrame(
        data,
        columns=[
            "basin",
            "hill",
            "ofe",
            "layer",
            "top",
            "bottom",
            "thickness_K_A",
            "kv",
            "kh",
            "cell_v",
            "cell_h",
            "sha256",
        ],
    )
    print(len(frame))
    for x, y in [("kv", "cell_v"), ("kh", "cell_h")]:
        rel = (frame[x] / frame[y] - 1).abs()
        print(frame.loc[rel.idxmax()].to_dict(), rel.max())
        # REAL boundary differences conditioned by the contributing length.
        assert (
            rel <= 32 * np.finfo("f").eps * frame.bottom / (frame.bottom - frame.top)
        ).all()
    return frame


def requests(s, ice, fc, u, v, l, dz, length, grade):
    mobile = max(0, s - max(0, fc - ice))
    wet = min(1, mobile / (u - fc))
    return mobile, v * wet, l * wet * dz * math.sin(math.atan(grade)) / length


def step(s, ice, fc, u, v, l, dz, length, grade, room, dt):
    w, a, b = requests(s, ice, fc, u, v, l, dz, length, grade)
    down = min(room, a * dt)
    side = b * dt
    scale = min(1, w / (down + side)) if down + side else 1
    q, r = down * scale, side * scale
    assert 0 <= q <= room and r >= 0 and q + r <= w + math.ulp(w)
    return q, r, s - q - r, a * dt - q, b * dt - r


def probes():
    assert effective([(100, 10, 1), (50, 1, 10)]) == (2.5, 10)
    data = []
    for title, k1, k2 in [
        ("flat", 10, 10),
        ("iso", 10, 10),
        ("upper", 14, 2),
        ("lower", 6, 18),
    ]:
        for s1, s2 in [(40, 20), (40, 5), (10, 20), (0, 0)]:
            total = 0
            for i, (s, t, k) in enumerate([(s1, 100, k1), (s2, 50, k2)]):
                q, r, end, dv, dh = step(
                    s,
                    0,
                    t / 10,
                    0.4 * t,
                    0,
                    k,
                    t,
                    1000,
                    0 if title == "flat" else 0.75,
                    0,
                    1,
                )
                assert math.isclose(
                    r, 0 if title == "flat" or s <= t / 10 else k * t * 0.6 / 1000
                )
                assert math.isclose(end + r, s)
                total += r
                data.append([title, s1, s2, i, q, r, end, dv, dh])
            if s1 == 40 and s2 == 20 and title != "flat":
                assert math.isclose(total, 0.9)
    for label, v, l in [
        ("joint", 30, 500),
        ("vertical", 60, 0),
        ("horizontal", 0, 1000),
        ("sealed", 0, 0),
    ]:
        q, r, end, dv, dh = step(25, 0, 10, 40, v, l, 100, 1000, 0.75, 100, 1)
        assert math.isclose(q, v / 4) and math.isclose(r, l * 0.015)
        assert end == (10 if v + l else 25)
        data.append([label, 25, 0, 0, q, r, end, dv, dh])
    for s in [10, 40]:
        for x in [math.nextafter(s, 0), s, math.nextafter(s, math.inf)]:
            _w, v, l = requests(x, 0, 10, 40, 30, 500, 100, 1000, 0.75)
            assert abs(v - (s - 10)) <= 2 * math.ulp(s) and math.isclose(
                l, v, abs_tol=math.ulp(s)
            )
    assert requests(0, 40, 10, 40, 30, 500, 100, 1000, 0.75) == (0, 0, 0)
    return pd.DataFrame(
        data,
        columns=[
            "case",
            "upper",
            "lower",
            "layer",
            "down",
            "side",
            "close",
            "unavailable_v",
            "unavailable_h",
        ],
    )


def pulse():
    rows = []
    for rain, k in [(8.0, 1.0), (8.0, 10.0), (10.0, 1.0), (10.0, 10.0)]:
        v = effective([(100, 10, 10), (50, k, 1)])[0]
        for n in [1, 4, 60, 120, 240, 480]:
            s, b = 30.0, 0.0
            side = over = 0.0
            for j in range(6 * n):
                s += rain / n if j < 3 * n else 0
                q, r, s, _, _ = step(
                    s, 0, 10, 40, v, 100, 100, 2000, 0.75, 20 - b, 1 / n
                )
                b += q
                side += r
                over += max(0, s - 40)
                s = min(s, 40)
                if (j + 1) % n == 0:
                    hour = (j + 1) // n
                    err = 30 + min(3, hour) * rain - s - b - side - over
                    assert abs(err) < (j + 1) * 8 * math.ulp(54.0)
                    rows.append([rain, k, n, hour, s, b, side, over, err])
                    if n >= 60 and hour == 3:
                        assert (s == 40) == (k == 1 and rain == 10)
                        if k == 1:
                            assert 0 < b < 20
                    if hour == 6:
                        assert s < 40
    return pd.DataFrame(
        rows,
        columns=[
            "rain",
            "lower_K",
            "steps",
            "hour",
            "upper",
            "lower",
            "side",
            "overflow",
            "error",
        ],
    )


if __name__ == "__main__":
    for test in (inventory, probes, pulse):
        test().to_csv(
            Path(sys.argv[1]) / (test.__name__ + ".csv"),
            index=False,
            float_format="%.12g",
        )
