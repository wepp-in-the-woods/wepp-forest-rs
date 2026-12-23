"""Summarize encoded day payloads and OFE nonduplicated storage/flux balances."""

import csv
import sys

from run import FACTORS, FIELDS, HERE, MELT, STEPS, np, write


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def summarize(folder):
    source = read(folder / "ofes.csv")
    a = np.array([[float(v[k]) for k in FIELDS + MELT] for v in source])
    a = a.reshape((len(FACTORS), 4, -1, len(FIELDS + MELT)))
    names = FIELDS + MELT
    terms = {k: a[..., i] for i, k in enumerate(names)}
    # Compare the full weather contribution after the common lead-in, without assuming
    # future growth or rill-width feedback is absent.
    checks = [
        "precip_mm",
        "liquid_m3",
        "swe_close_m3",
        "net_m3",
        "alpha_source",
        "ks_m_s",
        "depression_m",
    ]
    weather = {
        f"max_diff_{k}": abs(terms[k] - terms[k][:1]).max(axis=2) for k in checks
    }
    weather["max_diff_melt_m_s"] = abs(
        a[..., len(FIELDS) :] - a[:1, ..., len(FIELDS) :]
    ).max(axis=(2, 3))
    opening = [
        "area_m2",
        "mobile_open_m3",
        "retained_open_m3",
        "transit_open_m3",
        "soil_open_m3",
        "alpha_source",
        "ks_m_s",
        "depression_m",
        "slope",
    ]
    for k in opening:
        assert (terms[k][:, 0] == terms[k][0, 0]).all(), (folder, k)
    assert (terms["precip_mm"] == terms["precip_mm"][0]).all(), folder
    for i, m in enumerate(FACTORS):
        path = HERE / f"f{m}" / (folder.name + ".csv")
        for j, r in enumerate(read(path)):
            x = {k: terms[k][i, j] for k in names}
            data = {
                "hill": int(r["hill"]),
                "factor": m,
                "date": r["date"],
                "ofes": len(x["area_m2"]),
            }
            for k in ["surface_m3", "lateral_m3", "tile_m3", "base_m3"]:
                data[k] = float(r[k])
            data["slow_m3"] = data["lateral_m3"] + data["tile_m3"] + data["base_m3"]
            data["pass_total_m3"] = data["surface_m3"] + data["slow_m3"]
            data["precip_m3"] = x["precip_mm"] @ x["area_m2"] / 1000
            for k in [
                "area_m2",
                "liquid_m3",
                "net_m3",
                "excess_m3",
                "entry_m3",
                "reinfiltration_m3",
                "capture_m3",
                "returns_m3",
                "mobile_open_m3",
                "retained_open_m3",
                "transit_open_m3",
                "mobile_close_m3",
                "retained_close_m3",
                "transit_close_m3",
                "soil_open_m3",
                "soil_close_m3",
                "deep_m3",
                "soil_et_m3",
                "swe_close_m3",
            ]:
                data[k] = x[k].sum()
            data["toe_returns_m3"] = x["returns_m3"][-1]
            data["toe_wave_m3"] = x["outlet_m3"][-1] - data["toe_returns_m3"]
            data["slow_soil_m3"] = x["lat_out_m3"][-1] + x["tile_m3"].sum()
            for suffix in ("open", "close"):
                data[f"held_{suffix}_m3"] = sum(
                    data[f"{k}_{suffix}_m3"] for k in ("mobile", "retained", "transit")
                )
            for k in ("held", "soil"):
                data[f"{k}_change_m3"] = data[f"{k}_close_m3"] - data[f"{k}_open_m3"]
            data["residual_m3"] = (
                data["net_m3"]
                - data["soil_et_m3"]
                - data["deep_m3"]
                - data["slow_soil_m3"]
                - x["outlet_m3"][-1]
                - data["held_change_m3"]
                - data["soil_change_m3"]
            )
            for k, v in weather.items():
                data[k] = v[i, j]
            data["pass_minus_toe_m3"] = data["surface_m3"] - x["outlet_m3"][-1]
            bins = np.array([float(r[k]) for k in STEPS])
            data["bin_minus_pass_m3"] = bins.sum() - data["surface_m3"]
            yield data, bins


def run(hills):
    allrows = []
    group = []
    intervals = []
    totals = {}
    for folder in hills:
        for data, bins in summarize(folder):
            allrows.append(data)
            key = data["factor"], data["date"]
            if key not in totals:
                totals[key] = [{}, np.zeros(144)]
            sums, q = totals[key]
            for k, v in data.items():
                if k in ("hill", "factor", "date"):
                    continue
                if k.startswith("max_diff_"):
                    sums[k] = max(v, sums.get(k, 0))
                else:
                    sums[k] = sums.get(k, 0) + v
            q += bins
    for (m, d), (sums, q) in sorted(totals.items()):
        group.append(
            dict(
                hills=len(hills),
                factor=m,
                date=d,
                **sums,
                peak_m3_s=q.max() / 600,
                peak_end_s=(q.argmax() + 1) * 600 if np.any(q) else 0,
                surface_centroid_s=(q @ np.arange(300, 86400, 600) / q.sum())
                if q.sum() > 0
                else 0,
            )
        )
        for j, v in enumerate(q):
            intervals.append(
                {
                    "hills": len(hills),
                    "factor": m,
                    "date": d,
                    "interval_end_s": (j + 1) * 600,
                    "surface_m3": v,
                    "surface_m3_s": v / 600,
                }
            )
    prefix = "" if len(hills) == 601 else "sample_"
    write(prefix + "ledger.csv", allrows)
    write(prefix + "summary.csv", group)
    write(prefix + "intervals.csv", intervals)
    for r in group:
        print(
            r["hills"],
            r["date"],
            r["factor"],
            *[
                f"{r[k]:.7g}"
                for k in (
                    "surface_m3",
                    "peak_m3_s",
                    "peak_end_s",
                    "slow_m3",
                    "held_change_m3",
                    "residual_m3",
                    "max_diff_liquid_m3",
                    "max_diff_melt_m_s",
                    "max_diff_net_m3",
                )
            ],
        )


if __name__ == "__main__":
    folders = sorted(
        (p.parent for p in (HERE / "work").glob("H*/verified")),
        key=lambda x: int(x.name[1:]),
    )
    if len(sys.argv) > 1:
        folders = [p for p in folders if p.name[1:] in sys.argv[1:]]
    assert folders
    run(folders)
