"""Independent continuous integral and matched comparisons over physical sections."""

import csv
import sys
from itertools import groupby, pairwise
from math import fsum
from pathlib import Path

import numpy as np


def rows(file):
    with file.open() as f:
        yield from csv.DictReader(f)


def integral(site, T, end, order):
    # Split at slope breaks, fan/shock interaction and all activation limits.
    L, A, B, a, w, d, tc, kr = (
        float(site[k])
        for k in ["L", "area", "width", "alpha", "rill", "spacing", "tc", "kr"]
    )
    cover, height, top, live = (
        float(site[k]) for k in ["cover", "height", "maxheight", "live"]
    )
    fid = int(site["id"])
    q = {
        1641: 0.03596318587850541 * 8 / 29.30675417834724,
        925: 0.03005799226877129,
        1143: 13.387247454155581 / 60,
    }[fid]
    f = 1.11 + 4.5 * cover**1.5544 + live * height / top
    v = (a * a * q * L / A) ** (1 / 3)
    star = 3 * v * T
    xy = np.fromstring(site["slopes"], sep=" ").reshape(-1, 2)

    def scales(x):
        s = (
            np.where(x < 0.05 * L, 0.28, 0.5)
            if fid == 1641
            else np.interp(x / L, *xy.T)
        )
        stress = 9807 * np.sin(np.arctan(s)) * 1.11 / f
        flow = np.sqrt(8 * 9.807 * s / f) * B / d
        r = tc / stress
        return (
            stress,
            flow,
            np.where(2 * r >= w, np.inf, flow * w * w * r**1.5 / (w - 2 * r)),
        )

    def margin(x):
        peak = (
            q
            if T == 0
            else q * np.minimum(1, star / np.maximum(x, L * np.finfo(float).eps)) ** 1.5
        )
        return peak - scales(x)[2]

    def stress(q, sc, fc):
        # Invert rectangular hydraulic radius with a monotone bracket.
        lo, hi = np.zeros_like(q), np.full_like(q, w / 2)
        for _ in range(60):
            r = (lo + hi) / 2
            below = fc * w * w * r**1.5 < q * (w - 2 * r)
            lo, hi = np.where(below, r, lo), np.where(below, hi, r)
        return sc * lo

    z, weight = np.polynomial.legendre.leggauss(order)
    z, weight = (1 + z) / 2, weight / 2
    edges = sorted({*np.linspace(0, L, 21), *(xy[:, 0] * L), min(star, L)})
    roots = []
    for left, right in pairwise(edges):
        if fid == 1641 and right <= 0.05 * L:
            continue
        a1, b1 = left, np.nextafter(right, left)
        if (margin(a1) > 0) != (margin(b1) > 0):
            for _ in range(60):
                mid = (a1 + b1) / 2
                if (margin(mid) > 0) == (margin(a1) > 0):
                    a1 = mid
                else:
                    b1 = mid
            roots.append(b1)
    edges = sorted(set(edges + roots))
    out = np.zeros((20, 2))
    for left, right in pairwise(edges):
        x = left + z * (right - left)
        b = 2 * x / (3 * v)
        front = (
            np.zeros_like(x)
            if T == 0
            else np.where(x <= star, x / v, T + np.sqrt(b**3 / (2 * T)))
        )
        sc, fc, qc = scales(x)
        plateau = np.maximum(0, np.minimum(end, T + b) - front) * (q > qc)
        low = np.maximum(1, (front - T) / b)
        high = np.minimum((q / qc) ** (1 / 3), (end - T) / b)
        span = np.maximum(0, high - low)
        u = low[:, None] + span[:, None] * z
        tau = stress(q / u**3, sc[:, None], fc[:, None])
        excess = plateau * np.maximum(0, stress(np.full_like(x, q), sc, fc) - tc)
        excess += b * span * (np.maximum(tau - tc, 0) @ weight)
        factors = (right - left) * A / L * w / d
        out[min(19, int(10 * (right + left) / L))] += factors * np.array(
            [weight @ (plateau + b * span), kr * (weight @ excess)]
        )
    return out


def reduce(work, dest):
    first = work / "original"
    second = work / "rescue"
    for file in ["inputs.csv", "failures.csv"]:
        assert (first / file).read_bytes() == (second / file).read_bytes()
        (dest / file).write_bytes((first / file).read_bytes())
    for a, b in zip(
        rows(first / "sections.csv"), rows(second / "sections.csv"), strict=True
    ):
        assert all(a[k] == b[k] for k in a if a[k])
    (dest / "sections.csv").write_bytes((second / "sections.csv").read_bytes())
    assert not list(rows(second / "transport_failures.csv"))
    assert set((first / "classes.csv").read_text().splitlines()) <= set(
        (second / "classes.csv").read_text().splitlines()
    )
    (dest / "classes.csv").write_bytes((second / "classes.csv").read_bytes())
    (dest / "transport_failures.csv").write_bytes(
        (first / "transport_failures.csv").read_bytes()
    )
    sites = {r["id"]: r for r in rows(first / "inputs.csv")}
    refs = {}
    with (dest / "totals.csv").open("w") as f, (dest / "reference.csv").open("w") as g:
        w = csv.writer(f, lineterminator="\n")
        v = csv.writer(g, lineterminator="\n")
        w.writerow(
            [
                "id",
                "forcing",
                "n",
                "c",
                "aligned",
                "mode",
                "mean_L1",
                "pre_L1",
                "post_L1",
                "mean_early_m3",
                "reference_m2s",
                "exposure_m2s",
                "reference_kg",
                "sampled_kg",
                "potential_kg",
                "abs_section_error_kg",
                "outlet_peak_m3_s",
                "outlet_first_s",
                "outlet_rise_s",
                "outlet_fall_s",
                "pre_potential_kg",
                "switches",
                "wet_time_delta_s",
                "half_rise_changes",
                "peak_changes",
                "changed_clear_sections",
                "changed_loaded_sections",
                "abs_sampling_kg",
                "abs_propagation_kg",
            ]
        )
        v.writerow(
            [
                "id",
                "forcing",
                "section",
                "exposure_m2s",
                "potential_kg",
                "refinement_m2s",
                "refinement_kg",
            ]
        )
        for key, group in groupby(
            rows(second / "sections.csv"),
            lambda r: tuple(
                r[k] for k in ["id", "forcing", "n", "c", "aligned", "mode"]
            ),
        ):
            idx, kind, _n, _c, _aligned, mode = key
            data = list(group)
            assert len(data) == 20
            if (idx, kind) not in refs:
                bounds = [float(data[0][k]) for k in ["T_s", "end_s"]]
                lo, hi = [integral(sites[idx], *bounds, o) for o in [16, 32]]
                refs[idx, kind] = hi
                print(idx, kind, hi.sum(axis=0), abs(hi - lo).sum(axis=0))
                for i, row in enumerate(hi):
                    v.writerow([idx, kind, i + 1, *row, *(row - lo[i])])
            ref = refs[idx, kind]

            def col(k, data=data):
                return [float(r[k]) for r in data]

            def total(k):
                return fsum(col(k))

            if mode == "exact":
                exact = data
            assert all(
                tuple(b[k] for k in ["id", "forcing", "n", "c", "aligned", "section"])
                == tuple(
                    a[k] for k in ["id", "forcing", "n", "c", "aligned", "section"]
                )
                for a, b in zip(data, exact)
            )
            sampled = fsum(float(r["potential_kg"]) for r in exact)
            switches = sum(
                (x > 0) != (y > 0) for x, y in zip(col("exposure_m2s"), ref[:, 0])
            )
            wet = fsum(abs(float(r["wet_s"]) - x) for r, x in zip(exact, col("wet_s")))
            bins = sum(
                r["half_rise_end_s"] != s["half_rise_end_s"]
                for r, s in zip(exact, data)
            )
            peak = sum(r["peak_end_s"] != s["peak_end_s"] for r, s in zip(exact, data))
            losses = [
                sum((float(a[k]) > 0) != (float(b[k]) > 0) for a, b in zip(exact, data))
                if data[0][k]
                else ""
                for k in ["clear_det_kg", "loaded_det_kg"]
            ]
            sampled_areas = np.array([float(r["potential_kg"]) for r in exact])
            w.writerow(
                [
                    *key,
                    *(
                        total(k) / 20
                        for k in ["L1", "pre_meeting", "post_meeting", "early_m3"]
                    ),
                    sum(ref[:, 0]),
                    total("exposure_m2s"),
                    sum(ref[:, 1]),
                    sampled,
                    total("potential_kg"),
                    sum(abs(ref[:, 1] - col("potential_kg"))),
                    *(
                        data[-1][k]
                        for k in [
                            "peak_m3_s",
                            "first_positive_end_s",
                            "half_rise_end_s",
                            "half_fall_end_s",
                        ]
                    ),
                    total("pre_potential_kg"),
                    switches,
                    wet,
                    bins,
                    peak,
                    *losses,
                    sum(abs(ref[:, 1] - sampled_areas)),
                    sum(abs(sampled_areas - col("potential_kg"))),
                ]
            )


if __name__ == "__main__":
    reduce(*map(Path, sys.argv[1:]))
