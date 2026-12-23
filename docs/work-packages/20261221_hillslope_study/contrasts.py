"""Contrasts with physical units for the field and soil experiments."""

import sys
from pathlib import Path
from statistics import median

from field import key, rows, save


def observations(source, folder):
    large = {
        key(r): r for r in rows(source / "large_plots.csv") if r["Site"] != "Castlehead"
    }
    plots = {
        key(r): r for r in rows(source / "rill_plots.csv") if r["Site"] != "Castlehead"
    }
    releases = []
    for r in rows(folder / "paired.csv"):
        k = r["site"], r["year"], r["plot"]
        p = plots[k]
        rain = large.get((*k[:2], k[2].replace("RI_", "LP_", 1)))
        if rain:
            assert rain["Field_Plot_Num"] == p["Field_Plot_Num"]
        if r["bordered"] == "No":
            assert not rain
        for rate in ("15", "30", "45"):

            def valid(column, p=p):
                x = float(p[column])
                return x if x >= 0 else None

            v = valid(f"AvgVel_{rate}Lmin_ms")
            h = valid(f"AvgDepth{rate}Lmin_2m_cm")
            b = valid(f"AvgWidth{rate}Lmin_2m_cm")
            count = valid(f"NumRills_{rate}Lmin_2m")
            width = b * count if b is not None and count is not None else None
            releases.append(
                [
                    *k,
                    r["bordered"],
                    rain["Plot_ID"] if rain else "",
                    rate,
                    valid("slope_percent"),
                    valid("grd_bare_soil"),
                    valid("soil_moisture_gperg"),
                    v,
                    h,
                    b,
                    count,
                    width,
                ]
            )
    save(
        folder,
        "observations.csv",
        "site year plot bordered large_plot rate_L_min slope_pct bare_pct initial_moisture_g_g velocity_m_s depth_cm width_cm count wetted_cm",
        releases,
    )
    for site in ("Marking Corral", "Onaqui"):
        group = [r for r in releases if r[0] == site]
        print(site, "rain plots", sum(bool(x[4]) for x in group) // 3)
        for i in (9, 10, 13):
            triples = [
                [r[i] for r in group[j : j + 3]] for j in range(0, len(group), 3)
            ]
            valid = [t for t in triples if all(t)]
            print(
                i,
                len(valid),
                list(map(median, zip(*valid))),
                sum(t[0] < t[1] < t[2] for t in valid),
            )
        # Within-plot change of v/sqrt(h) as a diagnostic only.
        for rates in [(0, 2), (1, 2)]:
            ratio = []
            for j in range(0, len(group), 3):
                (v, h), (w, k) = [group[j + i][9:11] for i in rates]
                if v and h and w and k:
                    ratio.append(w / v * (h / k) ** 0.5)
            print(rates, len(ratio), median(ratio), sum(r > 1 for r in ratio))


def contrast(folder):
    patch = {
        (r["grade"], r["profile"], r["order"], r["soil"], r["supply"], r["n"]): r
        for r in rows(folder / "patches.csv")
    }
    assert len(patch) == 1800

    def delta(r, l, key):
        if not r[key] or not l[key]:
            return None
        return float(r[key]) - float(l[key])

    out = []
    for (*k, n), r in patch.items():
        if n != "16":
            continue
        prev = patch[*k, "8"]
        wet, peak = [int(r[t]) != int(prev[t]) for t in ("first_min", "peak_min")]
        order = None
        if k[2] == "BRV":
            order = patch[*k[:2], "VRB", *k[3:], n]
        contrasts = [
            delta(r, s, key) if s else None
            for s in [prev, order]
            for key in ["out_m3", "peak_L_min", "centroid_min"]
        ]
        out.append([*k, int(wet), int(peak), *contrasts])
    save(
        folder,
        "contrasts.csv",
        "grade profile order soil supply first_change peak_change volume_diff_m3 peak_diff_L_min centroid_diff_min order_volume_m3 order_peak_L_min order_centroid_min",
        out,
    )
    print(
        "wet switches",
        sum(
            (float(patch[*k, "8"]["out_m3"]) > 0) != (float(patch[*k, n]["out_m3"]) > 0)
            for *k, n in patch
            if n == "16"
        ),
    )
    print("first/peak changes", sum(x[5] for x in out), sum(x[6] for x in out))
    for i in range(7, 13):
        print(i, max((r for r in out if r[i] is not None), key=lambda r: abs(r[i])))
    for metric in ["SL_h", "SL_hFr2"]:
        a = [float(r[metric]) for r in patch.values() if r[metric]]
        print(
            metric, len(a), min(a), sum(x < (5 if metric == "SL_h" else 20) for x in a)
        )
    print("max error", max(float(r["error"]) for r in patch.values()))


if __name__ == "__main__":
    source, folder = map(Path, sys.argv[1:])
    observations(source, folder)
    contrast(folder)
