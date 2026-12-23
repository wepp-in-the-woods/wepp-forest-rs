import csv
import itertools
import math
from collections import defaultdict
from pathlib import Path

home = Path(__file__).resolve().parent


def data(file):
    with (home / file).open() as stream:
        for line in csv.DictReader(stream):
            yield {k: float(v) if k != "case" else v for k, v in line.items()}


def manning_wave(row, q):
    # Solve normal depth by bracketing, then differentiate the rating curve by area.
    slope, rough, focal = row["slope"], row["roughness"], row["focal"]

    def rating(depth):
        area = 8 / 3 * math.sqrt(focal) * depth**1.5
        perimeter = 2 * (
            math.sqrt(depth * (focal + depth))
            + focal * math.asinh(math.sqrt(depth / focal))
        )
        return area, area * math.sqrt(slope) / rough * (area / perimeter) ** (2 / 3)

    lo = 0.0
    hi = 1.0
    while rating(hi)[1] < q:
        hi *= 2
    for _ in range(64):
        y = (hi + lo) / 2
        if rating(y)[1] > q:
            hi = y
        else:
            lo = y
    d = math.ulp(1.0) ** (1 / 3)
    a0, q0 = rating(y * (1 - d))
    a1, q1 = rating(y * (1 + d))
    return (q1 - q0) / (a1 - a0)


def save(file, rows):
    with (home / file).open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


rows = list(data("trace.csv"))
split = list(data("split.csv"))
assert len(rows) == 6 * 2 * 3 * 2 * (1 + 1 + 1 + 6 + 58)
assert len(split) == 6 * 2 * (1 + 2 + 5 + 10 + 20)
by = defaultdict(list)
for r in rows + split:
    by[
        tuple(r[k] for k in ("case", "amplitude", "rise_s", "roughness", "step_s"))
    ].append(r)
res = []
for (case, peak, rise, n, dt), g in by.items():
    first, last = g[0], g[-1]
    assert [s["order"] for s in g] == list(range(1, len(g) + 1))
    assert all(s["out_m3"] == t["in_m3"] for s, t in itertools.pairwise(g))
    assert (
        abs(last["pulse_m3"] - peak * rise) <= (2.0**-24) * peak * rise
    )  # binary32 unit roundoff on the sampled triangle
    fixed = [s["length"] / manning_wave(s, peak / 2) for s in g]
    local = [s["length"] / manning_wave(s, s["qref"]) for s in g]
    rel = max(abs(s["length"] / s["celerity"] / t - 1) for s, t in zip(g, local))
    res.append(
        {
            "case": case,
            "peak_input": peak,
            "rise_s": int(rise),
            "n": n,
            "dt_s": int(dt),
            "count": len(g),
            "length_m": last["path_m"],
            "fixed_ref_s": sum(fixed),
            "local_ref_s": sum(local),
            "min_lag_if_drained_s": len(g) * dt / 2,
            "centroid_s": last["total_lag_s"],
            "peak_delay_s": last["peak_offset_s"],
            "peak_out": last["peak_out"],
            "input_m3": last["pulse_m3"],
            "out_m3": last["out_m3"],
            "stock_m3": last["storage_m3"],
            "closure_m3": last["residual_m3"],
            "links_ref_shorter_than_half_dt": sum(t < dt / 2 for t in local),
            "neg_c3": sum(s["c3"] < 0 for s in g),
            "manning_rel_diff": rel,
        }
    )
save("summary.csv", res)
print(
    "runs",
    len(res),
    "max fractional celerity deviation",
    max(r["manning_rel_diff"] for r in res),
)
print(
    "largest absolute volume error, m³",
    max(abs(r["closure_m3"]) for r in res),
    "largest closing stock / input",
    max(r["stock_m3"] / r["input_m3"] for r in res),
)
print(
    "case peak rise n dt reaches length fixed_L/c local_L/c half_dt_per_link lag peak_delay peak_out V_in V_out stock closure fast_links neg_c3"
)
for r in res:
    if (
        r["case"] in ("short", "long", "outlet", "split10", "split20")
        and r["peak_input"] == 1.0
        and r["rise_s"] == 600
        and r["dt_s"] in (5, 10, 600)
    ) or (r["case"] == "path" and r["peak_input"] == 10.0 and r["rise_s"] == 3600):
        print(*(round(v, 5) if type(v) == float else v for v in list(r.values())[:-1]))
