"""Cross-check the archived controls, independently reconstruct strip 5 and combine results."""

import csv
import math
import shutil
import sys
from pathlib import Path

from run import J, check, read


def control(folder, dest):
    # The initial shock is on the plateau. Strip 5 holds the admitted
    # volume from strip 4 since its arrival, with no prior outgoing mass.
    origin = folder / "1641phase"
    for name in ("phase.csv", "onset.csv"):
        shutil.copy(origin / name, dest / name)
    t = next(
        r
        for r in read(origin / "onset.csv")
        if r["phase"] == "raw"
        and r["method"] == "parent"
        and r["n"] == "40"
        and r["strip"] == "5"
    )
    s = next(read(J / "inputs.csv"))
    assert s["id"] == "1641"
    dt = float(t["end_s"]) - float(t["start_s"])
    wet = float(t["end_s"]) - float(t["front_s"])
    assert math.nextafter(float(t["front_s"]), math.inf) == float(t["end_s"])
    assert float(t["capacity_mean_kg"]) == 0 and float(t["capacity_wet_kg"]) > float(
        t["stock_kg"]
    )
    q = 0.03596318587850541 / (29.30675417834724 / 8)
    area = float(s["area"]) / 40 * float(s["rill"]) / float(s["spacing"])
    volume = q * (float(t["start_s"]) - 4 * float(t["front_s"]) / 5)
    particles = list(map(float, s["particles"].split()))
    standalone = []
    for i, (fraction, speed) in enumerate(
        zip(particles[2::8], particles[3::8], strict=True), 1
    ):
        mass = float(t["stock_kg"]) * fraction

        def loss(time, speed=speed, mass=mass):
            return -mass * math.expm1(-speed * area * time / volume)

        standalone.append([i, mass, speed, area, volume, dt, wet, loss(dt), loss(wet)])
    observed = float(t["deposited_kg"])
    # Products, differences of timestamps, five exponentials and class sum.
    expected = math.fsum(x[-2] for x in standalone)
    print(
        "strip 5",
        observed,
        expected,
        "wet-duration upper bound",
        math.fsum(x[-1] for x in standalone),
    )
    assert abs(expected - observed) <= 1e-7 * observed
    with (dest / "settling.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "class",
                "stock_kg",
                "fall_m_s",
                "contact_m2",
                "volume_m3",
                "dt_s",
                "wet_s",
                "predicted_kg",
                "wet_zero_capacity_kg",
            ]
        )
        w.writerows(standalone)
    parent = list(read(folder / "1641exact/events.csv"))
    for r in read(origin / "phase.csv"):
        if r["phase"] == "raw":
            del r["phase"]
            assert r in parent


def reduce(folder, dest):
    runs = []
    control(folder, dest)
    for idx, route in [
        ("1641", "exact"),
        ("925", "exact"),
        ("1641", "muscl"),
        ("925", "muscl"),
    ]:
        path = folder / (idx + route)
        check(path, idx, route)
        runs.append(path)
    for name, expected in [
        ("events", 420),
        ("minerals", 420 * 18),
        ("sections", 420 * 20),
    ]:
        with (dest / (name + ".csv")).open("w") as f:
            totals = 0
            for path in runs:
                with (path / (name + ".csv")).open() as src:
                    header = next(src)
                    if not totals:
                        f.write(header)
                    for line in src:
                        f.write(line)
                        totals += 1
            assert totals == expected, (totals, expected)
    events = list(read(dest / "events.csv"))
    age = []
    for idx in ("1641", "925"):
        age.extend(read(folder / (idx + "age") / "age.csv"))
    assert len(age) == 160
    with (dest / "arrival.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(age[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(age)
    for item in events:
        if (
            item["method"] == "capacity"
            and item["panels"] == "1"
            and item["c"] == "0.375"
            and item["n"] != "20"
        ):
            group = [
                r
                for r in age
                if all(item[k] == r[k] for k in ("id", "n", "route", "loaded"))
            ]
            assert [r["age"] for r in group] == list("0123")
            for metric in ("dep_kg", "det_kg"):
                assert math.isclose(
                    math.fsum(float(r[metric]) for r in group),
                    float(item[metric]),
                    rel_tol=1e-7,
                )
    for k in ["water_error", "integral_error", "max_source_error"]:
        print(k, max(float(t[k]) for t in events))
    for t in events:
        assert float(t["det_kg"]) <= float(t["potential_kg"]) * (1 + 1e-7)
    sections = {}
    for r in read(dest / "sections.csv"):
        k = tuple(r[x] for x in ["id", "n", "c", "route", "method", "panels", "loaded"])
        sections.setdefault(k, []).append(r)

    def differences(a, b, metric):
        return math.fsum(
            abs(float(u[metric]) - float(v[metric])) for u, v in zip(a, b, strict=True)
        )

    with (dest / "differences.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "id",
                "n",
                "c",
                "route",
                "method",
                "panels",
                "loaded",
                "reference",
                "changed_det_sections",
                "changed_dep_sections",
                "abs_det_kg",
                "abs_dep_kg",
                "abs_suspended_kg",
            ]
        )
        for k, b in sections.items():
            idx, n, c, route, _method, panels, loaded = k
            for ref, target in [
                ("same_water_parent", (idx, n, c, route, "parent", "1", loaded)),
                ("exact_capacity", (idx, n, c, "exact", "capacity", panels, loaded)),
            ]:
                a = sections[target]
                switches = [
                    sum(
                        (float(x[m]) > 0) != (float(y[m]) > 0)
                        for x, y in zip(a, b, strict=True)
                    )
                    for m in ("det_kg", "dep_kg")
                ]
                w.writerow(
                    [
                        *k,
                        ref,
                        *switches,
                        *[
                            differences(a, b, m)
                            for m in ["det_kg", "dep_kg", "mobile_kg"]
                        ],
                    ]
                )


if __name__ == "__main__":
    reduce(*map(Path, sys.argv[1:]))
