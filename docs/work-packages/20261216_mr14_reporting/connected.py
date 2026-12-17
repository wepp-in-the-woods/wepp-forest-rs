"""Check the P11 link, terminal inventory and no-outlet physical dates."""

import os
import re
import subprocess
import sys
from math import fsum
from pathlib import Path

from reconcile import EPS, check, fields, rows, table, vector

extra, target, before = map(Path, sys.argv[1:])
runs = (extra / "runs").resolve()
after = Path("target/release/wepp-forest-rs").resolve()
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
target.mkdir()


def ledger(folder):
    records = rows(folder / "daily.csv.ledger")
    prev = {}
    net = {s: [] for s in "123"}
    largest = 0.0
    for n, r in enumerate(records):
        i, s = int(r["ofe"]), r["species"]
        assert i == n // 3 % 3 + 1 and int(s) == n % 3 + 1
        a = {k: float(v) for k, v in r.items()}
        prior = prev.get((i, s))
        if prior:
            assert a["opening"] == prior["closing"]
        local = "plant surface snow mobile ammonium fresh active_organic stable_organic sorbed fixed suspended routed_dissolved"
        check(a["closing"], fsum(a[k] for k in local.split()))
        area = a["area_ha"]
        terms = [a["opening"], -a["closing"]]
        terms.extend(a[k] for k in ["applied", "wet", "dry", "fixation", "residue_added"])
        terms.extend(-a[k] for k in ["residue_removed", "bottom", "gas", "decay", "harvest", "grazed"])
        net[s].extend(x * area for x in terms)
        for send, receive, link in [
            ("runoff", "surface_in", "pending_dissolved_kg"),
            ("sediment", "sediment_in", "pending_attached_kg"),
            ("lateral_out", "lateral_in", None),
        ]:
            old = prior[link] if prior and link else 0.0
            new = a[link] if link else 0.0
            source = prev.get((i - 1, s))
            sent = source[send] * source["area_ha"] if source else 0.0
            accepted = a[receive] * area
            check(old + sent, accepted + new, extra=1e-15)
            if i == 2 and (r["year"], r["julian_day"]) == ("2001", "1") and link:
                print("species", s, link, "opening + sent, accepted + pending", old, sent, accepted, new)
                assert old > 0 and new == 0
            net[s].extend([old, -new])
            if i == 3:
                net[s].append(-a[send] * area)
            terms.extend([a[receive], -a[send]])
        largest = max(largest, abs(fsum(terms)))
        assert abs(fsum(terms)) <= 1e-12 * max(1.0, a["opening"] + a["applied"])
        prev[i, s] = a
    for terms in net.values():
        assert abs(fsum(terms)) <= 1e-12 * fsum(map(abs, terms))
    print(folder.name, "max kg/ha", largest, "slope residuals kg", [fsum(x) for x in net.values()])


def snapshots(log):
    return [fields(l) for l in log if "event_clock_s=" in l]


def minerals(name, days):
    deck = runs / name
    for label, binary in [("old", before), ("new", after)]:
        path = target / (label + name)
        subprocess.run(
            [binary, "hillslopes", path, "--write-pass", "11", deck],
            env=env,
            check=True,
            stderr=(target / (label + name + ".log")).open("wb"),
        )
        if label == "old":
            parent = path
    assert (parent / "H11.hbp").read_bytes() == (path / "H11.hbp").read_bytes()
    for f in (parent / "interchange").glob("*.parquet"):
        if f.name != "H.pass.parquet":
            assert f.read_bytes() == (path / "interchange" / f.name).read_bytes()
    old, new = [table(root, "interchange/H.pass").to_pylist() for root in (parent, path)]
    for b, a in zip(old, new, strict=True):
        if b != a:
            assert not b["runvol"] and (b["year"], b["julian"]) in days
            assert {k for k in b if b[k] != a[k]} <= {"tdet", "tdep"}
    for field in ("tdet", "tdep"):
        print(
            name,
            field,
            "old/new kg",
            *(fsum(r[field] for r in report) for report in (old, new)),
            "largest",
            max((abs(b[field] - a[field]), a["year"], a["julian"]) for b, a in zip(old, new)),
        )
    previous = None
    for y, j in days:
        result = subprocess.run(
            [after, "run", deck, "--trace", str(y - 1999), str(j)], env=env, capture_output=True, check=True
        )
        (target / f"{name}-{y}-{j}.log").write_bytes(result.stderr)
        log = result.stderr.decode().splitlines()
        end = snapshots(log)
        assert len(end) == 3
        if name == "calendar.toml":
            assert result.stdout == (extra / "calendar/daily.csv").read_bytes()
            if y == 2000:
                assert end == snapshots((extra / "terminal/trace").read_text().splitlines())
        p = next(r for r in new if (r["year"], r["julian"]) == (y, j))
        records = [fields(l) for l in log if l.startswith("sediment ")]

        def mass(field, records=records):
            return fsum(sum(vector(t, field)) for t in records)

        check(p["tdet"], mass("interrill") + mass("rill"))
        check(p["tdep"], mass("deposited"))
        print(y, j, "detachment/deposition kg", p["tdet"], p["tdep"])
        upstream = []
        for i, snapshot in enumerate(end):
            assert int(snapshot["ofe"]) == i + 1
            packets = [t for t in records if int(t["ofe"]) == i + 1]
            prior = previous[i] if previous else None
            if prior:
                line = next(l for l in log if l.startswith(f"ofe={i + 1} opening_surface="))
                for key in ("mobile_m", "retained_m"):
                    assert float(re.search(key + r": ([^, }]+)", line)[1]) == float(prior[key])

            def transit(x):
                return sum(float(x[k]) for k in ("transit_direct_m3", "transit_return_m3")) if x else 0.0

            if transit(prior):
                assert packets[0]["first_in_s"] == "Some(0.0)"
            check(
                transit(prior) + fsum(float(t["outlet_m3"]) for t in upstream),
                transit(snapshot) + fsum(float(t["accepted_m3"]) for t in packets),
                8 * EPS,
            )
            for k in range(5):

                def total(items, key, k=k):
                    return fsum(vector(t, key)[k] for t in items)

                opening = vector(prior, "mobile")[k] if prior else 0.0
                link = vector(prior, "transit")[k] if prior else 0.0
                check(
                    link + total(upstream, "exported"),
                    total(packets, "accepted") + vector(snapshot, "transit")[k],
                )
                for t in packets:
                    check(opening, vector(t, "opening")[k])
                    opening = vector(t, "closing")[k]
                    check(
                        sum(vector(t, x)[k] for x in ("opening", "accepted", "rill", "interrill")),
                        sum(vector(t, x)[k] for x in ("exported", "closing", "deposited")),
                        32 * (1 + int(t["steps"])) * 2**-52,
                    )
                check(opening, vector(snapshot, "mobile")[k])
                check(
                    (vector(prior, "bed")[k] if prior else 0.0) + total(packets, "deposited"),
                    vector(snapshot, "bed")[k],
                )
            upstream = packets
        previous = end


for filename in ("daily.csv", "daily.csv.ledger"):
    assert (extra / "calendar" / filename).read_bytes().startswith((extra / "terminal" / filename).read_bytes())
for run in ("terminal", "calendar"):
    ledger(extra / run)
minerals("late.run.toml", [(2000, 180), (2000, 181)])
minerals("calendar.toml", [(2000, 366), (2001, 1)])
