"""Compare the uncoupled water replay to the full consumer run and audit the hill."""

import csv
import hashlib
import sys
from datetime import date, timedelta
from itertools import zip_longest
from math import fsum, isfinite
from pathlib import Path

import pyarrow.parquet as pq
from replay import IDS, products, timing

# isort: split
from audit import FOCUS, GOAL, gamma
from scores import REFERENCE, read


def events(log):
    with log.open() as f:
        for line in f:
            if line.startswith(
                ("STORE ", "WATER ", "EXIT ", "DAY ", "MGMT ", "HOURS ", "balance=")
            ):
                yield line


def counters(log):
    with log.open() as f:
        (line,) = (line for line in f if line.startswith("TRACE "))
    return list(map(int, line.translate(str.maketrans("[],", "   ")).split()[1:]))


def reports(i, ref, probe, clean):
    expected = {
        r["path"]: r["sha256"]
        for r in read(REFERENCE / "products.csv")
        if int(r["id"]) == i
    }
    for path, sha in expected.items():
        if not path.endswith(".hbp"):
            assert timing.digest(ref / path) == sha, (i, path)
    assert products(clean) == products(probe), i
    assert timing.digest(ref / "out/H1.s0") == timing.digest(probe / "out/H1.s0"), i
    a, b = [d / "out/interchange" for d in (ref, probe)]
    files = {p.name for p in b.glob("*.parquet")}
    assert files == {p.name for p in a.glob("*.parquet")} - {
        "H.loss.parquet",
        "H.wq.daily.parquet",
    }
    for name in files:
        x, y = pq.read_table(a / name), pq.read_table(b / name)
        assert x.select(y.column_names).equals(y), (i, name)
        assert all(k in y.column_names for k in x.column_names if k not in DROPPED), (
            i,
            name,
            set(x.column_names) - set(y.column_names),
        )


DROPPED = {
    "Ki",
    "Kr",
    "Tcrit",
    "Tauc",
    "Enrich",
    "SedLeave",
    "IR-det",
    "Av-det",
    "Mx-det",
    "Det-point",
    "Av-dep",
    "Max-dep",
    "Dep-point",
    "Sed.Del",
    "ER",
    "Det-Len",
    "Dep-Len",
    "tdet",
    "tdep",
    "sedcon_1",
    "sedcon_2",
    "sedcon_3",
    "sedcon_4",
    "sedcon_5",
    "clot",
    "slot",
    "saot",
    "laot",
    "sdot",
}


def verify(root, i, out, win, local):
    ref, p, w = [root / k / "check" / str(i) for k in ("ref", "probe", "water")]
    reports(i, ref, p, w)
    a, b = counters(ref / "log"), counters(p / "log")
    assert a[0] == b[0] and a[4:] == b[4:] and b[1:4] == [0] * 3, (i, a, b)
    assert a[1] > 0 and a[3] > 0 and (a[2] > 0) == (i in (1617, 1660))
    case = timing.CASES[i]
    first, years, n = (int(case[k]) for k in ("first_year", "years", "ofes"))
    start = date(first, 1, 1)
    hist = []
    prev = {}
    ofes = []
    digest = hashlib.sha256()
    for num, (x, y) in enumerate(zip_longest(events(ref / "log"), events(p / "log"))):
        assert x == y, (i, num, x, y)
        digest.update(x.encode())
        if x.startswith("balance="):
            local.write(f"{i} {x}")
        elif x.startswith("STORE "):
            fields = list(
                map(float, x.translate(str.maketrans("[],", "   ")).split()[1:])
            )
            assert all(map(isfinite, fields)) and min(fields[:9]) >= 0, (
                i,
                num,
                fields[:9],
            )
            layers = fields[9:]
            for st, ice, wp in zip(
                layers[::3], layers[1::3], layers[2::3], strict=True
            ):
                assert ice >= 0 and st + wp >= 0, (i, num, st, ice, wp)
        elif x.startswith("WATER "):
            _, year, jd, ofe, *vals = x.split()
            a0, b0, r, l = map(float, vals)
            assert min(a0, b0, r, l) >= 0 and all(map(isfinite, (a0, b0, r, l))), (
                i,
                num,
                a0,
                b0,
                r,
                l,
            )
            assert int(ofe) == len(ofes) + 1 and prev.get(ofe, a0) == a0
            prev[ofe] = b0
            ofes.append((a0, b0, r, l))
        elif x.startswith("EXIT "):
            _, year, jd, q, lat = x.split()
            d = start + timedelta(days=len(hist))
            assert len(ofes) == n and (int(year), int(jd)) == (
                d.year,
                d.timetuple().tm_yday,
            )
            opening, closing, r, l = map(fsum, zip(*ofes))
            assert min(float(q), float(lat)) >= 0
            bound = gamma(24 * (8 + 12) + 12, 2**-24) * (
                opening + closing + abs(r) + abs(l)
            )
            hist.append(
                (
                    (int(year), int(jd)),
                    opening,
                    closing,
                    r,
                    l + fsum([float(q), float(lat)]),
                    bound,
                )
            )
            ofes = []
    assert len(hist) == (date(first + years, 1, 1) - start).days
    assert a[1] == len(hist) * n
    assert b[4] == 366 * years
    dates = [x[0] for x in hist]

    def budget(label, rows):
        opening, closing = rows[0][1], rows[-1][2]
        supply, loss, bound = [fsum(r[k] for r in rows) for k in (3, 4, 5)]
        residual = fsum([supply, -loss, opening, -closing])
        scale = max(supply, loss, abs(closing - opening))
        assert abs(residual) <= bound and (
            not scale or abs(residual) / scale <= GOAL
        ), (i, label, rows[0], residual, scale)
        win.writerow(
            [
                i,
                label,
                *rows[0][0],
                *rows[-1][0],
                opening,
                closing,
                supply,
                loss,
                residual,
                scale,
                abs(residual) / scale if scale else "",
                bound,
            ]
        )
        return residual

    drift = fsum(budget("week", hist[j : j + 7]) for j in range(0, len(hist), 7))
    for day in FOCUS[i]:
        j = dates.index(day)
        budget("event", hist[j - 1 : j + 7])
    budget("history", hist)
    out.writerow(
        [
            i,
            len(hist),
            drift,
            digest.hexdigest(),
            *a,
            *b[1:4],
            timing.digest(p / "out/H1.s0"),
        ]
    )
    print(i, "verified", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with (
        (root / "verified.csv").open("w") as f,
        (root / "budgets.csv").open("w") as g,
        (root / "local.txt").open("w") as l,
    ):
        out = csv.writer(f, lineterminator="\n")
        win = csv.writer(g, lineterminator="\n")
        out.writerow(
            [
                "id",
                "days",
                "weekly_drift_m3",
                "daily_sha256",
                "wave_digest",
                "full_erosion",
                "full_wq",
                "full_records",
                "pass_days",
                "steps",
                "visits",
                "packet_records",
                "water_erosion",
                "water_wq",
                "water_records",
                "projection_sha256",
            ]
        )
        win.writerow(
            [
                "id",
                "window",
                "year",
                "jd",
                "end_year",
                "end_jd",
                "opening_m3",
                "closing_m3",
                "supply_m3",
                "losses_m3",
                "residual_m3",
                "scale_m3",
                "relative",
                "bound_m3",
            ]
        )
        for i in IDS:
            verify(root, i, out, win, l)
