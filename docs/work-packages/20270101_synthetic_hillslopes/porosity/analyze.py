"""Audit both treatments and compute paired week totals and full-year differences."""

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

study = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(study / "i0"))
from pilot import tables

root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
dates = [date(1980, 1, 1) + timedelta(days=i) for i in range(366)]
stages = {}
for j in range(1, 5):
    for r in csv.DictReader((study / f"i{j}/totals.csv").open()):
        if r["schedule"] == "production":
            stages.setdefault(r["case"], []).append(f"I{j}")
geometry = {}
for r in csv.DictReader((study / "i0/profiles.csv").open()):
    geometry.setdefault(r["profile"], []).append(r)
worked = {
    "straight-equal-BBB-C2",
    "straight-inward-BBB-C2",
    "straight-equal-FFF-C3",
    "straight-equal-shallow-C3",
    "straight-single-F-C3",
    "straight-equal-deep-C3",
    "straight-equal-RBB-C4",
    "straight-equal-RBF-C4",
    "straight-equal-RBF-C6",
    "straight-equal-RBB-C6",
}
worked.update(
    f"convex-{k}-C{m}"
    for k in (
        "map-map-F",
        "map-distance-F",
        "map-area-F",
        "map-map-B",
        "common-BBFF",
        "common-FFFF",
        "head",
        "spread",
        "one",
        "omit",
    )
    for m in [4, 6]
)


def check(a, b):
    np.testing.assert_allclose(a, b, atol=1e-8, rtol=1e-9)


def read(case, mode):
    p = root / "cases" / mode / case
    meta = geometry[case.rsplit("-", 1)[0]]
    n = len(meta)
    text = (p / "trace.log").read_text()
    ledgers = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        text,
    )
    assert {l[0] for l in ledgers} == {"surface", "soil", "link", "lateral", "hill"}
    assert all(int(d) == 366 and abs(float(m)) <= float(b) for _, d, _, m, b in ledgers)
    H = np.full((336, n, 9), np.nan)
    S = np.full((n, 7), np.nan)
    O = S.copy()
    M = np.full((14, 3), np.nan)
    E = np.zeros((336, n, 14))
    for line in text.splitlines():
        if line[:2] not in ("H,", "S,", "M,", "E,"):
            continue
        tag, d, *v = line.split(",")
        d = int(d) - 1
        if tag == "M":
            M[d] = v
            continue
        i, t = int(v[0]), int(v[1])
        if tag == "S":
            if d == 6 and t == 6:
                S[i] = v[2:]
            if d == 0 and t == 0:
                O[i] = v[2:]
            assert min(float(v[j]) for j in [3, 4, 8]) >= 0 and float(v[7]) == 0
        if tag == "H":
            H[d * 24 + t, i] = v[2:]
        if tag == "E":
            E[d * 24 + t, i - 1] += np.array(v[4:], float)
    assert all(np.isfinite(x).all() and x.min() >= 0 for x in [H, E, M, S, O])
    # The pilot has one mineral material with 70.76% fragments by dry mass.
    fine = 1 - 0.7076 * 1600 / (0.7076 * 1600 + 2650 * (1 - 0.7076))
    np.testing.assert_allclose(
        S[:, 3],
        [float(r["capacity_m3"]) * (fine if mode == "corrected" else 1) for r in meta],
        rtol=1e-6,
        atol=1e-7,
    )
    check(O[:, 1], [float(r["initial_m3"]) for r in meta])
    check(E[:, :, 0] + E[:, :, 1], E[:, :, 2] + E[:, :, 3])
    check(E[:, :, 4:9].sum(2), E[:, :, 0])
    check(E[:, :, 9:].sum(2), E[:, :, 3])
    check(E[:, :-1, 9:], E[:, 1:, 4:9])
    check(E[:, :, 1:3].reshape(14, 24 * n, 2).sum(1), M[:, :2])
    check(M[:, 0], M[:, 1] + M[:, 2])
    check(E[:, -1, 3].reshape(14, 24).sum(1), M[:, 2])
    check(H[:, :-1, 7], H[:, 1:, 6])
    direct = H[:, :, 2] + H[:, :, 3]
    received = direct.copy()
    received[1:] += H[:-1, :, 4]
    check(received[:, :-1], H[:, 1:, 5])
    toe = pq.read_table(p / "model/interchange/H1.recharge.parquet", use_threads=False)
    assert toe["date"].to_pylist() == dates
    cols = {
        k: toe[k].to_numpy()
        for k in ("surface_m3", "lateral_m3", "bottom_drainage_m3", "sediment_kg")
    }
    classes = np.stack(toe["class_kg"].to_numpy())
    assert classes.shape == (366, 5) and classes.min() >= 0
    check(classes.sum(1), cols["sediment_kg"])
    check(classes[:14], E[:, -1, 9:].reshape(14, 24, 5).sum(1))
    np.testing.assert_allclose(
        (direct[:, -1] + H[:, -1, 4]).reshape(14, 24).sum(1),
        cols["surface_m3"][:14],
        atol=1e-7,
        rtol=1e-6,
    )
    h = H[144:312]
    e = E[144:312]
    v = h[:, -1, 2:5].sum(1)
    first = np.flatnonzero(h[:, :, 4].sum(1))
    key = {"case": case, "mode": mode}
    total = dict(
        **key,
        stages=" ".join(stages.get(case, [])),
        capacity_m3=S[:, 3].sum(),
        initial_m3=O[:, 1].sum(),
        water_0600_m3=S[:, 1].sum(),
        room_0600_m3=S[:, 2].sum(),
        infiltration_m3=h[:, :, 1].sum(),
        internal_return_m3=h[:, :-1, 4].sum() if n > 1 else None,
        toe_return_m3=h[:, -1, 4].sum(),
        first_return_hour=first[0] if len(first) else None,
        direct_m3=h[:, -1, 2:4].sum(),
        outlet_m3=v.sum(),
        peak_l_s=v.max() / 3.6,
        peak_hour=v.argmax() if v.max() else None,
        lateral_m3=h[:, -1, 7].sum(),
        bottom_m3=cols["bottom_drainage_m3"][6:13].sum(),
        gain_kg=e[:, :, 1].sum(),
        loss_kg=e[:, :, 2].sum(),
        outlet_kg=e[:, -1, 3].sum(),
        lower_in_kg=e[:, 4, 0].sum() if n == 6 else None,
    )
    sections = []
    hourly = []
    for i, r in enumerate(meta):
        sk = dict(
            **key,
            section=i + 1,
            start_m=r["start_m"],
            end_m=r["end_m"],
            width_m=r["width_m"],
        )
        sections.append(
            dict(
                **sk,
                capacity_m3=S[i, 3],
                water_0600_m3=S[i, 1],
                room_0600_m3=S[i, 2],
                infiltration_m3=h[:, i, 1].sum(),
                arrival_m3=h[:, i, 5].sum(),
                return_m3=h[:, i, 4].sum(),
                load_in_kg=e[:, i, 0].sum(),
                gain_kg=e[:, i, 1].sum(),
                loss_kg=e[:, i, 2].sum(),
                load_out_kg=e[:, i, 3].sum(),
            )
        )
        if case in worked:
            for j, (w, m) in enumerate(zip(h[:, i], e[:, i], strict=True)):
                hourly.append(
                    dict(
                        **sk,
                        day=7 + j // 24,
                        hour=j % 24,
                        arrival_m3=w[5],
                        ground_m3=w[0] + w[3],
                        infiltration_m3=w[1],
                        direct_m3=w[2] + w[3],
                        return_m3=w[4],
                        lateral_in_m3=w[6],
                        lateral_out_m3=w[7],
                        load_in_kg=m[0],
                        gain_kg=m[1],
                        loss_kg=m[2],
                        load_out_kg=m[3],
                    )
                )
    audit = dict(
        **key,
        **{l[0] + "_m3": l[3] for l in ledgers},
        class_error_kg=np.max(abs(E[:, :-1, 9:] - E[:, 1:, 4:9]), initial=0),
        sediment_error_kg=np.max(abs(M[:, 0] - M[:, 1] - M[:, 2])),
    )
    return total, sections, hourly, audit, cols


def pair(case):
    old, new = [read(case, m) for m in ("legacy", "corrected")]
    days = []
    for k, a in old[-1].items():
        b = new[-1][k]
        j = abs(b - a).argmax()
        days.append(
            {
                "case": case,
                "quantity": k,
                "legacy_year": a.sum(),
                "corrected_year": b.sum(),
                "date": dates[j],
                "julian": j + 1,
                "legacy_day": a[j],
                "corrected_day": b[j],
            }
        )
    return [old[0], new[0]], old[1] + new[1], old[2] + new[2], [old[3], new[3]], days


if __name__ == "__main__":
    cases = sorted({r["case"] for r in csv.DictReader((root / "hashes.csv").open())})
    assert len(cases) == 768 and set(stages) <= set(cases)
    with ProcessPoolExecutor(10) as pool:
        records = list(pool.map(pair, cases))
    for k, rows in zip(
        ["totals", "sections", "hourly", "balances", "annual"],
        zip(*records),
        strict=True,
    ):
        tables(out / (k + ".csv"), [r for group in rows for r in group])
