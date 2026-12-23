"""Event summary from accepted calibrated S7 sensitivity cases, after report.py."""

import sys

from report import FACTORS, HERE, STEPS, np, read, write


def metrics(selected):
    q = np.concatenate([np.array([float(r[k]) for k in STEPS]) for r in selected])
    t = np.arange(len(q)) * 600.0 + 300.0
    center = q @ t / q.sum() if q.sum() > 0 else 0.0
    return {
        "peak_600s_m3_s": q.max() / 600.0,
        "peak_end_h": (q.argmax() + 1) / 6 if q.sum() > 0 else 0,
        "centroid_h": center / 3600,
        "sigma_h": np.sqrt(q @ ((t - center) ** 2) / q.sum()) / 3600
        if q.sum() > 0
        else 0,
    }


def synchrony(a):
    # Same combined-peak and half-volume definitions as calibration/arrivals.py.
    v = a.sum(axis=0)
    peak = v.argmax()
    peaks = a.max(axis=1)
    ranked = np.sort(a[:, peak])[::-1].cumsum()
    offset = abs(a.argmax(axis=1) - peak)
    cumulative = np.r_[0.0, v.cumsum()]
    ends = np.searchsorted(cumulative, cumulative + cumulative[-1] / 2)
    starts = np.where(ends < len(cumulative))[0]
    return {
        "active_hills": int((peaks > 0).sum()),
        "sum_peaks_m3_s": peaks.sum() / 600,
        "coincidence": v[peak] / peaks.sum(),
        "hills_for_half": int(np.searchsorted(ranked, v[peak] / 2) + 1),
        "share_from_hills_peaking_within_30min": a[offset <= 3, peak].sum() / v[peak],
        "half_volume_h": (ends[starts] - starts).min() / 6,
        "equivalent_h": v.sum() / v[peak] / 6,
    }


def run(sample=False):
    prefix = "sample_" if sample else ""
    ledger = read(HERE / (prefix + "ledger.csv"))
    agg = read(HERE / (prefix + "summary.csv"))
    hills = sorted({int(row["hill"]) for row in ledger})
    assert len(hills) == int(agg[0]["hills"])
    assert sample or len(hills) == 601
    weather = [
        "max_diff_precip_mm",
        "max_diff_liquid_m3",
        "max_diff_melt_m_s",
        "max_diff_swe_close_m3",
        "max_diff_net_m3",
        "max_diff_alpha_source",
        "max_diff_ks_m_s",
        "max_diff_depression_m",
    ]
    checks = ["residual_m3", "pass_minus_toe_m3", "bin_minus_pass_m3"] + weather
    maxima = []
    for k in checks:
        row = max(ledger, key=lambda r: abs(float(r[k])))
        print(k, row[k], row["hill"], row["date"], row["factor"])
        maxima.append(
            {
                "measure": k,
                "max_abs": abs(float(row[k])),
                "hill": row["hill"],
                "date": row["date"],
                "factor": row["factor"],
            }
        )
    write(prefix + "maxima.csv", maxima)
    fluxes = [
        "surface_m3",
        "lateral_m3",
        "tile_m3",
        "base_m3",
        "pass_total_m3",
        "liquid_m3",
        "net_m3",
        "excess_m3",
        "entry_m3",
        "reinfiltration_m3",
        "capture_m3",
        "returns_m3",
        "toe_returns_m3",
        "toe_wave_m3",
        "deep_m3",
        "soil_et_m3",
        "held_change_m3",
        "soil_change_m3",
        "residual_m3",
        "pass_minus_toe_m3",
    ]
    cases = []
    detail = []
    for m in FACTORS:
        group = [r for r in agg if int(r["factor"]) == m]
        q = np.zeros((4, 144))
        all_hills = []
        for h in hills:
            obs = read(HERE / f"f{m}/H{h}.csv")
            daily = np.array([[float(r[k]) for k in STEPS] for r in obs])
            q += daily
            all_hills.append(daily)
            if h in [386, 98, 195]:
                for j, row in enumerate(obs, 1):
                    detail.append(
                        dict(
                            hill=h,
                            factor=m,
                            date=row["date"],
                            surface_m3=float(row["surface_m3"]),
                            **metrics([row]),
                        )
                    )
        intervals = [dict(zip(STEPS, qs)) for qs in q]
        archive = HERE / "reference" / "intervals.csv"
        if m == 1 and not sample and archive.exists():
            rows = [r for r in read(archive) if r["factor"] == "1"]
            baseline = np.array([float(r["surface_m3_s"]) for r in rows]).reshape(
                4, 144
            )
            print(
                "Archived control comparison. Max abs bin difference m³/s",
                abs(baseline - q / 600).max(),
            )
            assert np.allclose(baseline, q / 600, atol=1e-12, rtol=1e-12)
        for start, end in [(0, 1), (1, 2), (0, 2), (0, 4)]:
            selected = group[start:end]
            row = dict(
                hills=len(hills),
                factor=m,
                days=f"{start + 1}-{end}",
                **metrics(intervals[start:end]),
            )
            row.update(
                synchrony(np.stack(all_hills)[:, start:end].reshape(len(hills), -1))
            )
            for k in fluxes:
                row[k] = sum(float(d[k]) for d in selected)
            for k in ["held_open_m3", "soil_open_m3"]:
                row[k] = float(selected[0][k])
            for k in [
                "held_close_m3",
                "mobile_close_m3",
                "retained_close_m3",
                "transit_close_m3",
                "soil_close_m3",
            ]:
                row[k] = float(selected[-1][k])
            cases.append(row)
            print(
                m,
                row["days"],
                *[
                    round(row[k], 5)
                    for k in (
                        "peak_600s_m3_s",
                        "peak_end_h",
                        "centroid_h",
                        "sigma_h",
                        "surface_m3",
                        "lateral_m3",
                        "held_change_m3",
                        "soil_change_m3",
                        "toe_returns_m3",
                        "reinfiltration_m3",
                    )
                ],
            )
    write(prefix + "event.csv", cases)
    if detail:
        write(prefix + "examples.csv", detail)


if __name__ == "__main__":
    run("--sample" in sys.argv)
