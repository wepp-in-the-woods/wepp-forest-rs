"""I0 checks on the production outputs and scratch observer records."""

import csv
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from cases import GRADES, MODEL, deck, matrix, weather
from pilot import manifest, sha, tables

root = Path(sys.argv[1])
out = root / "results"
out.mkdir(exist_ok=True)
spec = json.loads((root / "manifest.json").read_text())
assert spec["model"] == MODEL
profiles = dict(matrix())
files = {r.pop("case"): r for r in csv.DictReader((root / "hashes.csv").open())}
assert set(files) == set(spec["cases"])
dates = [date(1980, 1, 1) + timedelta(days=i) for i in range(366)]
climate = {}
for key, reference in spec["weather"].items():
    body = (root / "weather" / key).read_text()
    assert sha(body.encode()) == reference and body == weather(key)
    lines = iter(body.splitlines()[15:])
    rain = np.zeros((366, 24))
    for j, dt in enumerate(dates):
        day, month, year, count, *met = map(int, next(lines).split())
        assert dt == date(year, month, day) and met == [20, 10, 180, 2, 170, 7]
        pts = [list(map(int, next(lines).split())) for _ in range(count)]
        if pts:
            assert pts[0] == [6, 0]
            for (a, va), (b, vb) in zip(pts, pts[1:]):
                assert 0 <= a < b <= 24 and vb > va
                rain[j, a:b] = (vb - va) / (b - a)
    assert next(lines, None) is None
    expected = np.zeros_like(rain)
    if key not in ("C1", "C2"):
        expected[1:5, 6:18] = 50 / 12
    if key in ("C1", "C3"):
        expected[6, 6:18] = 5
    if key in ("C2", "C4"):
        expected[6, 6] = 60
    if key == "C6":
        expected[6, 6:12] = [5, 10, 20, 50, 10, 5]
    assert np.array_equal(expected, rain)
    climate[key] = rain

checks = []
sections = []
opening = []
# Observer columns after day, section and (for H) hour:
# H: local mineral rain, intake, direct, rock, return, arriving surface water,
#    incoming/outgoing lateral water (m³), exchanges.
# S and T: mineral share, soil water, room, capacity (m³), depth (m),
#    ice (m³), negative layer minimum (m). T is the 06:00 pre-storm state.
# D: area, net input, intake, runon, opening/closing surface and transit,
#    runoff, return, lateral in/out, basal, tile, soil ET, opening/closing soil.
# M: summed load increases, decreases and delivery in kg.
timings = []
pairs = []
seen = {}
drywet = {}
logs = []
for id in spec["cases"]:
    name, key = id.rsplit("-", 1)
    p = root / id
    opts = profiles[name]
    widths = opts.get("widths", [100] * 6)
    n = len(widths)
    lengths = opts.get("lengths", [300 // n] * n)
    grade = opts.get("grade", "straight")
    a, b = GRADES[grade]
    covers = opts.get("cover", "FFFFFF")
    rocks = opts.get("rocks", [int(c == "R") for c in covers])
    depths = opts.get("depths", [600] * n)
    print(id, flush=True)
    expected = spec["profiles"][name]
    assert manifest(deck(**opts)) == expected
    assert all(sha((p / f).read_bytes()) == digest for f, digest in expected.items())
    assert sha((p / "p.cli").read_bytes()) == spec["weather"][key]
    wall, user, sys_s, rss = map(float, (p / "stock.time").read_text().split())
    timings.append(
        dict(
            case=id,
            wall_s=wall,
            user_s=user,
            system_s=sys_s,
            cpu_s=round(user + sys_s, 2),
            rss_KiB=int(rss),
        )
    )
    for build in ["stock", "probe"]:
        assert {
            str(f.relative_to(p / build)): sha(f.read_bytes())
            for f in (p / build).rglob("*")
            if f.is_file()
        } == files[id]
    log = (p / "stock.log").read_text()
    balances = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        log,
    )
    assert {v[0] for v in balances} == {"surface", "soil", "link", "lateral", "hill"}
    for label, days, drift, peak, bound in balances:
        assert int(days) == 366 and abs(float(peak)) <= float(bound)
        logs.append(
            dict(
                case=id,
                ledger=label,
                drift_m3=drift,
                max_signed_m3=peak,
                bound_m3=bound,
            )
        )
    trace = (p / "probe.log").read_text().splitlines()
    H = np.full((14, n, 24, 9), np.nan)
    S = np.full((14, n, 7), np.nan)
    T = np.full((n, 7), np.nan)
    D = np.full((14, n, 17), np.nan)
    M = np.full((14, 3), np.nan)
    G = {}
    for line in trace:
        if line[:2] not in ("G,", "S,", "H,", "D,", "M,"):
            continue
        v = line.split(",")
        if v[0] == "G":
            G[int(v[1])] = v[2:]
            continue
        d = int(v[1]) - 1
        if v[0] == "M":
            M[d] = v[2:]
            continue
        i = int(v[2])
        if v[0] == "H":
            H[d, i, int(v[3])] = v[4:]
        if v[0] == "D":
            D[d, i] = v[3:]
        if v[0] == "S":
            if v[3] == "0":
                S[d, i] = v[4:]
            else:
                assert d == 6 and v[3] == "6"
                T[i] = v[4:]
    assert all(np.isfinite(x).all() for x in (H, S, T, D, M))
    x = drop = 0
    for i in range(n):
        width, length, aspect, z, lo, hi = G[i]
        w, l, g0, g1 = map(float, [width, length, lo, hi])
        assert w == widths[i] and l == lengths[i] and aspect == "180"
        if opts.get("shared"):
            assert z == "None"
        else:
            assert abs(float(z[5:-1]) - (1000 - drop)) < 1e-9
        assert abs(g0 - (a + (b - a) * x / 300) / 100) < 1e-12
        assert abs(g1 - (a + (b - a) * (x + l) / 300) / 100) < 1e-12
        assert abs(T[i, 0] - (1 - rocks[i])) < 1e-12
        depth = 0 if rocks[i] == 1 else depths[i]
        assert abs(T[i, 4] * 1000 - depth) < 0.001, (depth, T[i, 4])
        if key == "C1":
            sections.append(
                dict(
                    profile=name,
                    section=i + 1,
                    start_m=x,
                    end_m=x + l,
                    width_m=w,
                    top_m=1000 - drop,
                    grade_start=g0,
                    grade_end=g1,
                    area_m2=l * w,
                    management=covers[i],
                    rock_fraction=rocks[i],
                    depth_mm=depth,
                    prepared_mm=T[i, 4] * 1000,
                    capacity_m3=T[i, 3],
                    initial_m3=S[0, i, 1],
                    initial_room_m3=S[0, i, 2],
                )
            )
        x += l
        drop += l * (g0 + g1) / 2
    assert x == 300 and abs(drop - 90) < 1e-9
    area = np.array(widths) * np.array(lengths)
    assert area.sum() == 30000 and (D[:, :, 0] == area).all()
    assert (S >= 0).all() and (T >= 0).all() and (M >= 0).all()
    assert (S[:, :, 5:] == 0).all() and (T[:, 5:] == 0).all()
    assert (H >= 0).all() and (D[:, :, :14] >= 0).all()
    assert np.allclose(D[:, :, 15], S[:, :, 1], rtol=4 * np.finfo(float).eps, atol=0)
    # Check local liquid supply against the dated storm before routing.
    local = H[:, :, :, 0] + H[:, :, :, 3]
    gross = climate[key][:14, None, :] * area[None, :, None] / 1000
    assert (local <= gross * (1 + 1e-6) + 1e-7).all(), np.max(local - gross)
    assert np.allclose(local.sum(axis=2), D[:, :, 1], rtol=1e-6, atol=1e-7)
    assert np.array_equal(H[:, :, :, 8], np.broadcast_to(H[:, :1, :, 8], (14, n, 24)))
    if len(set(widths)) == 1:
        assert (H[:, :, :, 8] == 1).all()
    else:
        assert np.isin(H[:, :, :, 8], [1, 6]).all()
        if key != "C5":
            assert (H[6, :, 6:8, 8] == 6).all()
    for i in range(n):
        opening.append(
            dict(
                case=id,
                section=i + 1,
                midnight_m3=S[6, i, 1],
                water_0600_m3=T[i, 1],
                room_0600_m3=T[i, 2],
                closing_soil_m3=S[13, i, 1],
                closing_surface_m3=D[12, i, 5],
                closing_transit_m3=D[12, i, 7],
            )
        )
    state = (
        S[:7].tobytes(),
        D[:6].tobytes(),
        M[:6].tobytes(),
        H[:6].tobytes(),
        H[6, :, :6].tobytes(),
        T.tobytes(),
    )
    assert drywet.setdefault((name, key in ("C1", "C2")), state) == state
    if "shared" in name:
        other = f"{grade}-equal-{covers[:3]}-{key}"
        assert files[id] == files[other]
        assert all(
            np.array_equal(r, l) for r, l in zip((H, S, T, D, M), seen.pop(other))
        )
        pairs.append(dict(shared=id, explicit=other, matching_files=len(files[id])))
    if name in [grade + "-equal-FFF", grade + "-equal-BBB"]:
        seen[id] = (H, S, T, D, M)
    # Use the emitted rain, snow and irrigation records over the whole year.
    base = p / "stock/interchange"
    cols = ["julian", "OFE", "P", "RM", "frozwt", "Snow-Water", "Irr", "Area"]
    wat = pq.read_table(base / "H.wat.parquet", columns=cols, use_threads=False)
    assert len(wat) == 366 * n

    def field(k, table=wat, count=n):
        return table[k].to_numpy().reshape(366, count)

    assert np.array_equal(field("julian")[:, 0], np.arange(1, 367))
    assert (field("OFE") == np.arange(1, n + 1)).all()
    assert (field("Area") == area).all()
    assert all((field(k) == 0).all() for k in ["frozwt", "Snow-Water", "Irr"])
    assert np.allclose(
        field("P"), climate[key].sum(axis=1)[:, None], rtol=1e-6, atol=1e-6
    )
    assert np.allclose(field("P"), field("RM"), rtol=1e-6, atol=1e-6)
    toe = pq.read_table(base / "H1.recharge.parquet", use_threads=False)
    assert toe["date"].to_pylist() == dates
    classes = np.stack(toe["class_kg"].to_numpy())
    delivery = toe["sediment_kg"].to_numpy()
    assert classes.shape == (366, 5) and (classes >= 0).all() and (delivery >= 0).all()
    assert np.allclose(classes.sum(axis=1), delivery, rtol=1e-9, atol=1e-8)
    assert np.allclose(M[:, 2], delivery[:14], rtol=1e-9, atol=1e-8)
    station = np.abs(M[:, 0] - M[:, 1] - M[:, 2])
    assert np.allclose(M[:, 0], M[:, 1] + M[:, 2], rtol=1e-9, atol=1e-8), M
    # Compare direct and rock arrivals now, plus completed return one hour later.
    direct = H[:, :, :, 2] + H[:, :, :, 3]
    lag = H[:, :, :, 4].transpose(1, 0, 2).reshape(n, -1)
    lag = (
        np.column_stack([np.zeros(n), lag[:, :-1]])
        .reshape(n, 14, 24)
        .transpose(1, 0, 2)
    )
    link = np.abs(direct[:, :-1] + lag[:, :-1] - H[:, 1:, :, 5])
    assert np.allclose(
        direct[:, :-1] + lag[:, :-1], H[:, 1:, :, 5], rtol=1e-9, atol=1e-8
    ), link.max()
    assert np.allclose(H[:, :-1, :, 7], H[:, 1:, :, 6], rtol=1e-9, atol=1e-8)
    assert np.allclose(
        D[:, :, 8], (direct + H[:, :, :, 4]).sum(axis=2), rtol=1e-6, atol=1e-7
    )
    assert np.allclose(
        toe["surface_m3"].to_numpy()[:14], D[:, -1, 8], rtol=1e-6, atol=1e-7
    )
    checks.append(
        dict(
            case=id,
            storm_m3=field("P")[6] @ area / 1000,
            opening_m3=T[:, 1].sum(),
            room_m3=T[:, 2].sum(),
            return_m3=D[6:13, :, 9].sum(),
            outlet_m3=D[6:13, -1, 8].sum(),
            closing_soil_m3=S[13, :, 1].sum(),
            closing_surface_m3=D[12, :, 5].sum(),
            transit_m3=D[12, :, 7].sum(),
            gain_kg=M[6:13, 0].sum(),
            loss_kg=M[6:13, 1].sum(),
            outlet_kg=M[6:13, 2].sum(),
            link_error_m3=link.max(initial=0),
            class_error_kg=np.abs(classes.sum(axis=1) - delivery).max(),
            station_error_kg=station.max(),
        )
    )
assert not seen and len(pairs) == 36
# Same mineral, rounded single-precision prepared depths.
capacity = {
    k: sum(r["capacity_m3"] for r in sections if r["profile"] == k) for k in profiles
}
for name in profiles:
    if name.endswith("-mean"):
        assert np.isclose(capacity[name], capacity[name[:-5]], rtol=1e-6)
for grade in ("convex", "concave"):
    for suffix in ("map-area-F", "common-BBFF", "common-FFFF", "head", "spread", "one"):
        assert np.isclose(
            capacity[grade + "-map-map-F"], capacity[grade + "-" + suffix], rtol=1e-6
        )
for name, items in dict(
    opening=opening,
    profiles=sections,
    checks=checks,
    timing=timings,
    parity=pairs,
    ledgers=logs,
).items():
    tables(out / (name + ".csv"), items)
