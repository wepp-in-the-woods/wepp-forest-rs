"""Independent N budget and profile checks for the Wilke treatment."""

import csv
import itertools
import math
import re
import sys
from datetime import date
from pathlib import Path

from fields import day, rows


def check(panel, path):
    events = []
    lower, upper = date(2023, 4, 19), date(2024, 4, 15)
    for version in ["beta", "rust"]:
        beta = version == "beta"
        home = panel / "wq/wilke-season" / version
        data = {
            day(r): {k: float(v) for k, v in r.items()}
            for r in rows(home / "ledger.csv")
            if r["species"] == "1"
        }
        assert len(data) == 731
        positive = ["applied", "wet", "dry", "fixation", "lateral_in"] + (
            ["burial"] if beta else ["residue_added", "surface_in", "sediment_in"]
        )
        negative = [
            "runoff",
            "sediment",
            "lateral_out",
            "bottom",
            "gas",
            "decay",
            "harvest",
        ] + (["tile"] if beta else ["residue_removed", "grazed"])
        sample = [r for t, r in data.items() if lower < t <= upper]
        assert len(sample) == (upper - lower).days
        assert all(v["closing"] == w["opening"] for v, w in itertools.pairwise(sample))

        def record(k, val, version=version):
            events.append((version, k, f"{val:.12g}"))

        def net(r, positive=positive, negative=negative):
            return math.fsum([r[k] for k in positive] + [-r[k] for k in negative])

        opening = data[lower]["closing"]
        closing = data[upper]["closing"]
        record("opening", opening)
        for k in positive + negative:
            record(k, math.fsum(r[k] for r in sample))
        record("closing", closing)
        record("residual_kg_N_ha", opening + math.fsum(map(net, sample)) - closing)
        record(
            "max_daily_abs_residual_kg_N_ha",
            max(abs(r["opening"] + net(r) - r["closing"]) for r in sample),
        )
        for t in [lower, date(2023, 8, 15), upper]:
            if beta:
                file = home / "runs/p2.wq.dailyChemicals.txt"
                with file.open() as f:
                    cols = next(f).split()
                    next(f)
                    blocks = []
                    for i, line in enumerate(f):
                        if i == 0:
                            ends = dict(
                                zip(
                                    cols,
                                    [m.end() for m in re.finditer(r"\S+", line)],
                                    strict=True,
                                )
                            )
                        if date(*map(int, line[:22].split()[:3])) != t:
                            continue

                        def value(k, ends=ends, line=line):
                            j = ends[k]
                            return float(line[j - 8 : j])

                        blocks.append(
                            [
                                value(k)
                                for k in [
                                    "BOTTOM-DEPTH",
                                    "NITRATE-N",
                                    "AMMONIUM-N",
                                    "FRESH-N",
                                    "ACTIVE-N",
                                    "STABLE-N",
                                ]
                            ]
                        )
                assert len(blocks) == 10
                assert abs(blocks[-1][0] - 1800) < 0.1
                values = [sum(z) for z in list(zip(*blocks))[1:]]
                no3 = (
                    sum(b[1] for b in blocks if b[0] <= 1200)
                    + next(b[1] for b in blocks if b[0] == 1400) * 19.2 / 200
                )
            else:
                row = data[t]
                values = [
                    row[k]
                    for k in [
                        "mobile",
                        "ammonium",
                        "fresh",
                        "active_organic",
                        "stable_organic",
                    ]
                ]
                record(str(t) + "_surface", row["surface"])
                record(str(t) + "_snow", row["snow"])
                record(str(t) + "_plant", row["plant"])
                assert (
                    abs(
                        sum(values)
                        + row["plant"]
                        + row["surface"]
                        + row["snow"]
                        - row["closing"]
                    )
                    < 1e-8
                )
            for k, v in zip(
                ("nitrate", "ammonium", "fresh", "active", "stable"),
                values,
                strict=True,
            ):
                record(str(t) + "_profile_" + k, v)
            if t in [lower, upper]:
                if beta:
                    assert abs(sum(values) - data[t]["closing"]) < 0.05
                    record(str(t) + "_nitrate_4ft", no3)
                else:
                    record(
                        str(t) + "_nitrate_4ft",
                        next(
                            float(r["value"])
                            for r in rows(path / "fields.csv")
                            if r["site"] == "wilke-season"
                            and r["version"] == "rust"
                            and r["period"] == str(t)
                            and r["quantity"] == "nitrate_to_1219.2mm"
                        ),
                    )
    with (path / "wilke.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(("version", "quantity", "kg_N_ha"))
        out.writerows(events)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
