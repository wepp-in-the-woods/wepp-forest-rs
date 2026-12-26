"""Independent geometric, pore and retention accounting on the matched panel."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from replay import IDS, original

FIELDS = [
    "Area",
    "ProfileDepth",
    "ProfilePorosityCap",
    "ProfileFCStore",
    "ProfileWPStore",
    "SoilWaterTotal",
    "frozwt",
]


def limits(layer, source, depth):
    # Intersect each cell explicitly with the cumulative horizon bottoms.
    a = layer.copy()
    a[-1, 0] = depth
    a[:, 1] = a[:, 1].clip(0.8, 2)
    a[:, 8] = a[:, 8].clip(max=10)
    a[:, 10] = a[:, 10].clip(max=85)
    top = np.r_[0, a[:-1, 0]]
    result = []
    for z in range(0, depth, 200):
        weight = (np.minimum(z + 200, a[:, 0]) - np.maximum(z, top)).clip(min=0) / 200
        np.testing.assert_allclose(weight.sum(), 1)
        _, bd, _, _, fc, wp, sand, clay, om, cec, rock = weight @ a
        sand, clay, om, rock = np.array([sand, clay, om, rock]) / 100
        dz = 0.1 if z == 0 else 0.2
        activity = (
            np.clip((cec - om * (142 + 170 * dz)) / (100 * clay), 0.15, 0.65)
            if clay
            else 0.15
        )
        air = (
            3.8
            + 1.9 * clay**2
            - 3.365 * sand
            + 12.6 * activity * clay
            + 100 * om * (sand / 2) ** 2
        ) / 100
        por = (1 - bd / 2.65) * (1 - air)
        # Convert unit dry mass to separate fine-earth and stone volumes.
        fine = (1 - rock) / bd
        cpm = fine / (fine + rock / 2.65)
        factor = min(cpm, 0.83 * por / fc)
        field = max(0.01, fc * factor)
        wilting = max(0.01, wp * factor)
        # Keep the full-cell packing state. Only change the diagnostic pore volume.
        vol, ref_fc, ref_wp, satiated = weight @ source
        result.append(
            [
                por,
                field,
                wilting,
                por * cpm,
                por * (1 - vol),
                1 - cpm,
                vol,
                ref_fc,
                ref_wp,
                field - ref_fc,
                wilting - ref_wp,
                satiated,
            ]
        )
    return 200 * np.sum(result, axis=0)


def audit(archive, work, out):
    source = pd.read_csv(out / "source.csv")
    rows = []
    for basin, ids in IDS.items():
        control = original(archive, basin, "D")
        for hill in ids:
            src = control / f"runs/p{hill}"
            text = src.with_suffix(".sol").read_text()
            names = [
                int(x.split("-")[0])
                for x in (
                    s.split("/")[-1]
                    for s in text.splitlines()
                    if "/soils/" in s and s.endswith(".sol")
                )
            ]
            sol = text.split("Any comments:")[1].strip().splitlines()
            n = int(sol.pop(0).split()[0])
            man = (
                src.with_suffix(".man")
                .read_text()
                .split("Operation Section")[0]
                .splitlines()
            )
            rd = [
                float(man[j + 4].split()[5]) * 1000
                for j, k in enumerate(man)
                if "WeppWillSet" in k
            ]
            assert n == len(names) == len(rd)

            def reported(case, hill=hill, n=n):
                table = pq.ParquetFile(case / f"hills/{hill}/interchange/H.wat.parquet")
                data = (
                    table.read(columns=FIELDS, use_threads=False)
                    .to_pandas()
                    .values.reshape(-1, n, len(FIELDS))
                )
                stable = data[:, :, [0, 1, 3, 4]]
                assert (stable == stable[0]).all()
                return data

            pairs = {
                "active": reported(control),
                "listed": reported(work / basin / "D-listed"),
            }
            for i, key in enumerate(names):
                count = int(sol.pop(0).split("'")[4].split()[0])
                layer = np.array([list(map(float, x.split())) for x in sol[:count]])
                del sol[: count + 1]
                ss = source[source.mukey == key].sort_values("bottom")
                last = ss.iloc[-1]
                assert last.bottom == layer[-1, 0]
                # A prepared 200 mm boundary can split an existing horizon.
                idx = np.searchsorted(ss.bottom, layer[:, 0])
                matching = ss.iloc[idx]
                np.testing.assert_allclose(
                    layer[:, [1, 4, 5, 10]],
                    matching[["bd", "fc", "wp", "rock_pct"]].values,
                    atol=1e-10,
                )
                ref = (
                    matching[
                        ["frag_sum", "wthirdbar_r", "wfifteenbar_r", "wsatiated_r"]
                    ].to_numpy()
                    / 100
                )
                for arm, observed in pairs.items():
                    depth = int(
                        min(last.bottom + (200 if arm == "active" else 0), 1800)
                    )
                    vals = limits(layer, ref, depth)
                    area, z, por, fc, wp = observed[0, i, :5]
                    span = np.ptp(observed[:, i, 2])
                    water = observed[:, i, 5]
                    ice = observed[:, i, 6]
                    flags = {}
                    for label, cap, rock in [
                        ("mass", vals[3], vals[5]),
                        ("survey", vals[4], vals[6]),
                    ]:
                        if np.isfinite(cap):
                            flags[label + "_above_fine_volume"] = np.mean(
                                water > depth - rock
                            )
                            flags[label + "_over"] = np.mean(water > cap)
                            flags[label + "_unfrozen_over"] = np.mean(
                                (water > cap) & (ice == 0)
                            )
                            flags[label + "_excess"] = np.maximum(0, water - cap).mean()
                            flags[label + "_required"] = (
                                max(0, water.max() - cap) / rock
                            )
                    if np.isfinite(vals[-1]):
                        flags["above_satiated"] = np.mean(water > vals[-1])
                        flags["satiated_excess"] = np.maximum(
                            water - vals[-1], 0
                        ).mean()
                    flags["above_model"] = np.mean(water > observed[:, i, 2] + 0.001)
                    flags["max_water"] = water.max()
                    flags["max_date"] = (
                        pd.Timestamp("1980-01-01")
                        + pd.Timedelta(days=int(water.argmax()))
                    ).date()
                    if basin == "cedar":
                        for year, day in [(1994, "10-27"), (1999, "11-25")]:
                            idx = (
                                pd.Timestamp(f"{year}-{day}")
                                - pd.Timestamp("1980-01-01")
                            ).days
                            flags[f"open_{year}"] = water[idx - 1]
                            flags[f"close_{year}"] = water[idx]
                    diff = abs(np.r_[depth, vals[1:3]] - [z, fc, wp]).max()
                    assert diff < 0.001, (basin, hill, i, diff)
                    rows.append(
                        dict(
                            basin=basin,
                            hill=hill,
                            ofe=i + 1,
                            mukey=key,
                            arm=arm,
                            area_m2=area,
                            retained=last.hzdepb_r * 10,
                            listed=last.bottom,
                            depth=depth,
                            restriction=last.restriction,
                            root_limit=rd[i],
                            root_ceiling=min(depth, rd[i]),
                            capacity=vals[0],
                            day1_cap=por,
                            cap_range=span,
                            cap_gap=por - vals[0],
                            fc=fc,
                            wp=wp,
                            max_gap=diff,
                            **flags,
                            **dict(
                                zip(
                                    [
                                        "mass_cap",
                                        "volume_cap",
                                        "mass_rock_mm",
                                        "survey_rock_mm",
                                        "source_fc",
                                        "source_wp",
                                        "fc_difference",
                                        "wp_difference",
                                        "satiated",
                                    ],
                                    vals[3:],
                                    strict=True,
                                )
                            ),
                        )
                    )
    x = pd.DataFrame(rows)
    x.to_csv(out / "profiles.csv", index=False, float_format="%.10g")
    means = []
    for (basin, arm), g in x.groupby(["basin", "arm"]):
        assert g.volume_cap.notna().equals(g.satiated.notna())
        row = {
            "basin": basin,
            "arm": arm,
            "area_m2": g.area_m2.sum(),
            "max_gap": g.max_gap.max(),
        }
        for name in [
            "retained",
            "listed",
            "depth",
            "capacity",
            "fc",
            "wp",
            "root_ceiling",
            "mass_cap",
            "volume_cap",
            "mass_rock_mm",
            "survey_rock_mm",
            "fc_difference",
            "wp_difference",
            "mass_above_fine_volume",
            "survey_above_fine_volume",
            "mass_over",
            "mass_unfrozen_over",
            "mass_excess",
            "mass_required",
            "survey_over",
            "survey_unfrozen_over",
            "survey_excess",
            "survey_required",
            "above_model",
            "satiated",
            "above_satiated",
            "satiated_excess",
        ]:
            good = g[name].notna()
            row[name] = np.average(g.loc[good, name], weights=g.area_m2[good])
            if name in ("volume_cap", "fc_difference"):
                row[name + "_support"] = g.area_m2[good].sum() / row["area_m2"]
            if name == "volume_cap":
                row["matched_mass_cap"] = np.average(
                    g.mass_cap[good], weights=g.area_m2[good]
                )
                row["matched_capacity"] = np.average(
                    g.capacity[good], weights=g.area_m2[good]
                )
        for name, mask in {
            "bedrock": g.restriction != "-",
            "beyond_bedrock": (g.restriction != "-") & (g.depth > g.retained),
            "root_reaches_base": g.root_limit >= g.depth,
            "extension": g.depth > g.listed,
        }.items():
            row[name] = np.average(mask, weights=g.area_m2)
        row["range_max"] = g.cap_range.max()
        row["static_gap_max"] = g.loc[g.cap_range == 0, "cap_gap"].abs().max()
        assert row["static_gap_max"] < 0.001
        means.append(row)
    pd.DataFrame(means).to_csv(out / "geometry.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
