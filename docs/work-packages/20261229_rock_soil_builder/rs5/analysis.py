"""Full-history HBP comparison and paired hydraulic checks."""

import hashlib
import json
import re
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def analyse(root, archive, r):
    b, h = r.site, r.hill
    site = root / "trials" / f"{b}{h}"
    years = 46 if b == "BL" else 24
    folder = archive / ("Rule" if b == "BL" else "Map")
    idx = pd.read_csv(folder / "verified.csv").set_index("hill").loc[h]
    name = f"H{h}.hbp"
    cal = None
    total = {}
    hashes = {}
    for arm in ["mineral", "candidate", "water", "archive"]:
        old = arm == "archive"
        case = folder if old else site / arm
        path = case / "output" / name
        if old:
            assert sha(path) == idx.new_sha256
        args = [root / "flux", str(h), path]
        if arm == "candidate":
            args.append(site / "water/output" / name)
        t = pd.read_csv(
            BytesIO(subprocess.check_output(args)),
            header=None,
            names=["year", "day", "q", "peak", "det", "dep", "load", "lat", "recharge"],
        )
        assert len(t) == idx.days
        if cal is None:
            cal = pd.date_range(f"{t.year.iat[0]}-01-01", periods=len(t))
            assert (
                len(cal.year.unique()) == years
                and cal[-1].month == 12
                and cal[-1].day == 31
            )
        assert (t.year == cal.year).all() and (t.day == cal.day_of_year).all()
        assert np.isfinite(t.values).all() and (t.values >= 0).all()
        for year, g in t.groupby("year"):
            annual.append(
                {
                    "site": b,
                    "hill": h,
                    "arm": arm,
                    "year": year,
                    "surface_mm": g.q.sum() * 1000 / idx.area_m2,
                    "peak_m3_s": g.peak.max(),
                    "gross_t_ha": g.det.sum() * 10 / idx.area_m2,
                    "deposited_t_ha": g.dep.sum() * 10 / idx.area_m2,
                    "export_t_ha": g.load.sum() * 10 / idx.area_m2,
                }
            )
        total[arm] = t
        extra = {}
        if not old:
            out = case / "output/interchange"
            wat = pq.read_table(
                out / "H.wat.parquet",
                columns=[
                    "year",
                    "julian",
                    "ofe_id",
                    "Area",
                    "UpStrmQ",
                    "P",
                    "Ep",
                    "Es",
                    "Er",
                    "RM",
                ],
            ).to_pandas()
            assert (
                len(wat) == len(t) * r.n
                and not wat.duplicated(["year", "julian", "ofe_id"]).any()
            )
            assert np.allclose(wat.Area.sum() / len(t), idx.area_m2)
            if arm == "candidate":
                p = json.loads((case / f"p{h}.soil.yaml").read_bytes())["ofes"]
                shares = np.array([1 - o["rock_area_fraction"] for o in p])

                def element(c):
                    return pq.read_table(
                        site / c / "output/interchange/H.element.parquet",
                        columns=["year", "julian", "ofe_id", "Ki", "Kr", "Tcrit"],
                    ).to_pandas()

                candidate, water = map(element, ["candidate", "water"])
                cols = ["year", "julian", "ofe_id", "Tcrit"]
                assert candidate[cols].equals(water[cols])
                for k in ["Ki", "Kr"]:
                    expected = water[k] * shares[water.ofe_id - 1]
                    bad = ~np.isclose(candidate[k], expected, rtol=1e-12, atol=1e-14)
                    if bad.any():
                        # Preserve the failure. Do not use this arm for attribution.
                        first = candidate.index[bad][0]
                        rejects.append(
                            {
                                "site": b,
                                "hill": h,
                                "field": k,
                                "rows": len(candidate),
                                "mismatches": int(bad.sum()),
                                "first_year": int(candidate.year[first]),
                                "first_julian": int(candidate.julian[first]),
                                "first_ofe": int(candidate.ofe_id[first]),
                                "first_candidate": candidate[k][first],
                                "first_scaled": expected[first],
                                "max_abs": (candidate[k] - expected).abs().max(),
                            }
                        )
                for table in ["H.wat", "H.peak", "H.soil"]:
                    a = out / (table + ".parquet")
                    other = site / "water/output/interchange" / a.name
                    if table == "H.soil" and any(
                        x["site"] == b and x["hill"] == h for x in rejects
                    ):
                        # H.soil includes the adjustment itself. Only its Ki may differ.
                        left, right = pq.read_table(a), pq.read_table(other)
                        assert [
                            k for k in left.column_names if not left[k].equals(right[k])
                        ] == ["Ki"]
                    else:
                        assert sha(a) == sha(other)

            def depth(col, wat=wat):
                return (wat.Area * col).sum() / idx.area_m2 / years

            log = (case / "log").read_text()
            checks = re.findall(
                r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
                log,
            )
            assert {c[0] for c in checks} >= {
                "surface",
                "soil",
                "link",
                "lateral",
                "hill",
            }
            assert all(
                int(d) == len(t) and abs(float(m)) <= float(bound)
                for _, d, _, m, bound in checks
            )
            wall, user, system, memory = map(
                float, (case / "time").read_text().strip().split(",")
            )
            extra = {
                "runon_mm_y": depth(wat.UpStrmQ),
                "p_mm_y": depth(wat.P),
                "et_mm_y": depth(wat.Ep + wat.Es + wat.Er),
                "liquid_mm_y": depth(wat.RM),
                "drift_m3": float(next(c[2] for c in checks if c[0] == "hill")),
                "wall_s": wall,
                "cpu_s": user + system,
                "peak_kib": int(memory),
            }
            hashes[arm] = sha(case / "inputs.json")

        def mm(s):
            return s.sum() * 1000 / idx.area_m2 / years

        def rate(s):
            return s.sum() * 10 / idx.area_m2 / years

        yield dict(
            site=b,
            hill=h,
            arm=arm,
            area_m2=idx.area_m2,
            begin=cal[0].year,
            end=cal[-1].year,
            days=len(t),
            surface_mm_y=mm(t.q),
            lateral_mm_y=mm(t.lat),
            recharge_mm_y=mm(t.recharge),
            peak_m3_s=t.peak.max(),
            peak_day=cal[t.peak.idxmax()].date() if t.peak.max() > 0 else None,
            gross_t_ha_y=rate(t.det),
            deposited_t_ha_y=rate(t.dep),
            export_t_ha_y=rate(t.load),
            net_minus_export_kg=t.det.sum() - t.dep.sum() - t.load.sum(),
            **extra,
        )
    assert len(set(hashes.values())) == 1
    mineral = total["mineral"]
    for k in ["water", "candidate", "archive"]:
        delta = total[k].load - mineral.load
        i = delta.abs().idxmax()
        events.append(
            {
                "site": b,
                "hill": h,
                "arm": k,
                "date": cal[i].date(),
                "mineral_kg": mineral.load[i],
                "arm_kg": total[k].load[i],
                "change_kg": delta[i],
                "history_change_kg": delta.sum(),
            }
        )
    replay[f"{b}{h}"] = {
        "inputs": json.loads((site / "water/inputs.json").read_bytes()),
        "passes": {
            a: sha((folder if a == "archive" else site / a) / "output" / name)
            for a in total
        },
    }


if __name__ == "__main__":
    root, archive, out = map(Path, sys.argv[1:])
    replay = {}
    annual = []
    events = []
    rows = []
    rejects = []
    for r in pd.read_csv(root / "sites.csv").itertuples():
        print(r.site, r.hill, flush=True)
        rows.extend(analyse(root, archive, r))
    excluded = {(r["site"], r["hill"]) for r in rejects}
    if rejects:
        pd.DataFrame(rejects).to_csv(out / "rejected.csv", index=False)
    for table, name in [(rows, "flux"), (annual, "annual"), (events, "events")]:
        for row in table:
            if row["arm"] == "water" and (row["site"], row["hill"]) in excluded:
                row["arm"] = "rejected"
        pd.DataFrame(table).to_csv(out / (name + ".csv"), index=False)
    assert all(
        r["field"] == "Ki" and r["site"] == "BL" and r["hill"] in (330, 547)
        for r in rejects
    ), rejects
    (out / "replay.json").write_text(
        json.dumps(replay, indent=2, sort_keys=True) + "\n"
    )
