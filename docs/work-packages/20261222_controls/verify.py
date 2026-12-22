"""Manual comparison of production H1 products with the old writer and the probe."""

import csv
import hashlib
import io
import runpy
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from functools import reduce
from math import fsum
from operator import add
from pathlib import Path

from controls import DECKS, TIME

clock = runpy.run_path(str(TIME / "reduce.py"))
study = clock["study"]
headers = {
    k: clock["HEADERS"][k]
    for k in ("steps", "budgets", "source", "chemistry", "totals")
}
headers.update(
    products="id,path,sha256,matched_prior",
    switches="id,quantity,date,slot,old,new",
    delivery="id,quantity,scale,active,changed,support_changes,date,slot,old,new,max_abs,sum_abs,old_total,new_total",
)


def products(folder):
    files = [p for p in (folder / "out").rglob("*") if p.is_file()]
    if (folder / "budget.csv").exists():
        files.append(folder / "budget.csv")
    return {
        str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(files)
    }


def compare(idx, prior, clean, probe, out):
    old = products(prior)
    current = products(clean)
    assert old.keys() == current.keys() and current == products(probe), idx
    for name, digest in current.items():
        same = digest == old[name]
        assert same or name == "out/H1.hbp", (idx, name)
        out.writerow([idx, name, digest, int(same)])


def chemistry(idx, prior, clean, days, out):
    # The product comparison includes every management operation and stock.
    with (clean / "budget.csv").open() as stream:
        ledger = csv.DictReader(stream)
        for date, flows, *_ in days:
            for ofe in range(1, len(flows) + 1):
                for species in (1, 2, 3):
                    r = next(ledger)
                    assert tuple(
                        int(r[k]) for k in ("year", "julian_day", "ofe", "species")
                    ) == (*date, ofe, species)
                    if date == days[-1][0]:
                        assert (
                            float(r["pending_attached_kg"])
                            == float(r["pending_dissolved_kg"])
                            == 0
                        )
        assert next(ledger, None) is None
    with tempfile.TemporaryDirectory() as tmp:
        evidence = clock["checks"].evidence
        evidence.work = Path(tmp)
        site = evidence.work / str(idx)
        site.mkdir()
        (site / "control.wq.csv").symlink_to(prior / "budget.csv")
        (site / "trial.wq.csv").symlink_to(clean / "budget.csv")
        buf = io.StringIO()
        evidence.chemistry(idx, csv.writer(buf))
        for row in csv.reader(buf.getvalue().splitlines()):
            if row[1] == "trial":
                assert float(row[9]) == 0
                out.writerow([idx, 1, *row[2:]])


def difference(idx, name, scale, series, out):
    gaps = [abs(b - a) for _, a, b in series]
    peak = max(gaps, default=0)
    at = ["", "", "", ""]
    if peak:
        (date, slot), a, b = series[gaps.index(peak)]
        at = [date, slot, a, b]
    out.writerow(
        [
            idx,
            name,
            scale,
            sum(bool(a or b) for _, a, b in series),
            sum(g > 0 for g in gaps),
            sum(bool(a) != bool(b) for _, a, b in series),
            *at,
            peak,
            fsum(gaps),
            fsum(a for _, a, _ in series),
            fsum(b for _, _, b in series),
        ]
    )


def delivery(idx, days, reader, prior, clean, out):
    result = subprocess.check_output(
        [reader, prior / "out/H1.hbp", clean / "out/H1.hbp"], text=True
    )
    rows = {}
    for line in result.splitlines():
        if "/" in line:
            date = line
            assert date not in rows
            rows[date] = []
        else:
            slot, *values = line.split()
            assert len(values) == 12
            rows[date].append((int(slot), list(map(float, values))))
    years = sorted({day[0][0] for day in days})
    assert list(rows) == [f"{year:04}/{d:03}" for year in years for d in range(1, 367)]
    dates = {study.audit.stamp(d) for d in days}
    assert all(
        key in dates or (key.endswith("/366") and not slots)
        for key, slots in rows.items()
    )
    for j, name in enumerate(
        ["water_m3", "c1_kg", "c2_kg", "c3_kg", "c4_kg", "c5_kg", "sediment_kg"]
    ):

        def amount(v, j=j):
            # Match the left-to-right addition in the Rust interval reader.
            return v[j] if j < 6 else reduce(add, v[1:])

        slots, daily = [], []
        for key, pairs in rows.items():
            points = [((key, slot), amount(v[:6]), amount(v[6:])) for slot, v in pairs]
            slots.extend(points)
            daily.append(
                (
                    (key, ""),
                    fsum(a for _, a, _ in points),
                    fsum(b for _, _, b in points),
                )
            )
        for (date, slot), a, b in slots:
            if bool(a) != bool(b):
                out["switches"].writerow([idx, name, date, slot, a, b])
        difference(idx, name, "600s", slots, out["delivery"])
        difference(idx, name, "day", daily, out["delivery"])


def verify(prior, root, dest):
    dest.mkdir()
    with ExitStack() as stack:
        out = {k: study.writer(stack, dest, k + ".csv", v) for k, v in headers.items()}
        discard = csv.writer(io.StringIO())
        for idx in sorted(DECKS):
            old, clean, probe = (
                p / str(idx) for p in (prior, root / "clean", root / "probe")
            )
            compare(idx, old, clean, probe, out["products"])
            for path in (clean, probe):
                assert len(list(study.signals(path, "balance="))) == 5
                assert (
                    len(list(study.signals(path, "distributed=upwind target_m=2 ")))
                    == 1
                )
            cells = study.geometry(probe, idx, "2", discard)
            rows = list(study.history(probe, idx, cells))
            days = [day for day, bound in rows]
            clock["clocks"](probe, idx, 1, cells, days, out["steps"])
            misses = io.StringIO()
            study.windows(idx, 1, rows, out["budgets"], csv.writer(misses))
            assert not misses.getvalue(), misses.getvalue()
            study.sources(probe, days, idx, 1, out["source"], discard)
            clock["summarize"](idx, 1, "all", days, None, out)
            delivery(
                idx,
                days,
                root / "1/target/release/examples/readback",
                old,
                clean,
                out,
            )
            if idx in (1617, 1660):
                chemistry(idx, old, clean, days, out["chemistry"])
            print(idx, "verified", flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run with Python assertions enabled")
    verify(*(Path(x).resolve() for x in sys.argv[1:]))
