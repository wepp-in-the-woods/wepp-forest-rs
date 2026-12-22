"""Reconstruct P11 local and hill budgets, transfers and reported area means."""

import sys
from collections import defaultdict
from datetime import date
from math import fsum
from pathlib import Path

import numpy as np
from consumers import REFERENCE, gamma, read, save, table

IN = ["applied", "wet", "dry", "fixation", "residue_added"]
OUT = [
    "residue_removed",
    "tile",
    "bottom",
    "denitrification",
    "volatilization",
    "decay",
    "harvest",
    "grazed",
]
LINKS = [
    ("surface_in", "runoff", "pending_dissolved_kg"),
    ("sediment_in", "sediment", "pending_attached_kg"),
    ("lateral_in", "lateral_out", None),
]


def audit(root, idx):
    folder = root / "clean/check" / str(idx)
    prior = {
        int(r["species"]): r
        for r in read(REFERENCE / "chemistry.csv")
        if int(r["id"]) == idx and r["divisor"] == "1"
    }
    daily = table(folder, "wq.daily").to_pylist()
    ledger = read(folder / "budget.csv")
    assert len(ledger) == len(daily) * 9 and set(prior) == {1, 2, 3}
    for k in sorted(prior):
        rows = [r for r in ledger if int(r["species"]) == k]
        start, end, pending = {}, {}, {}
        external = []
        exits = defaultdict(list)
        local = link = mean_error = 0.0
        for j, day in enumerate(daily):
            mean = defaultdict(float)
            areas = []
            last = {}
            for i, r in enumerate(rows[3 * j : 3 * j + 3], 1):
                assert int(r["ofe"]) == i and bool(int(r["outlet"])) == (i == 3)
                assert (
                    date(*[int(r[x]) for x in ("year", "month", "day")]) == day["date"]
                )
                area = float(r["area_ha"])
                areas.append(area)
                if idx == 1660:
                    r.setdefault("tile", "0")
                m = {
                    x: area * float(r[x])
                    for x in IN
                    + OUT
                    + ["opening", "closing", "bottom"]
                    + [name for a, b, _ in LINKS for name in (a, b)]
                }
                if i in end:
                    assert end[i] == m["opening"]
                start.setdefault(i, m["opening"])
                end[i] = m["closing"]
                gains = [m[x] for x in IN]
                losses = [m[x] for x in OUT]
                external.extend(gains + [-v for v in losses])
                sources = [m["opening"], *gains, *(m[x] for x, _, _ in LINKS)]
                sinks = [m["closing"], *losses, *(m[x] for _, x, _ in LINKS)]
                error = abs(fsum(sources + [-v for v in sinks]))
                assert error <= 1e-12 * max(area, fsum(sources))
                local = max(local, error)
                for enter, leave, carry in LINKS:
                    if i > 1:
                        opening = pending.get((i, enter), 0.0)
                        closing = float(r[carry]) if carry else 0.0
                        dx = abs(fsum([last[leave], opening, -m[enter], -closing]))
                        assert dx <= 1e-12 * max(area, last[leave] + opening)
                        link = max(link, dx)
                        pending[i, enter] = closing
                    if i == 3:
                        exits[leave].append(m[leave])
                last = m
                for name in ("runoff", "sediment", "bottom"):
                    mean[name] += m[name]
            if k <= 2:
                assert sum(areas) == day["area_ha"]
                for name, value in mean.items():
                    field = (
                        ("vertical" if name == "bottom" else name)
                        + "_"
                        + ("n" if k == 1 else "p")
                    )
                    gap = abs(value / sum(areas) - day[field])
                    assert gap <= gamma(3 * len(areas), 2**-53) * abs(day[field])
                    mean_error = max(mean_error, gap)
        a, b, c = map(fsum, (start.values(), end.values(), pending.values()))
        d, s, l = [fsum(exits[x]) for _, x, _ in LINKS]
        residual = fsum([a, *external, -b, -c, -d, -s, -l])
        assert np.isfinite(residual) and abs(residual) <= 1e-12 * (
            a + fsum(abs(v) for v in external)
        )
        yield {
            "id": idx,
            "species": k,
            "days": len(daily),
            "opening_kg": a,
            "net_external_kg": fsum(external),
            "dissolved_kg": d,
            "prior_attached_kg": prior[k]["attached_kg"],
            "attached_kg": s,
            "lateral_kg": l,
            "closing_kg": b,
            "pending_kg": c,
            "residual_kg": residual,
            "max_local_kg": local,
            "max_link_kg": link,
            "max_report_kg_ha": mean_error if k <= 2 else "",
        }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1])
    save(root / "chemistry.csv", [r for i in (1617, 1660) for r in audit(root, i)])
