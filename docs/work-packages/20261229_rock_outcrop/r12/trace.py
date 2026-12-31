"""Join the actual Forest profiles and the underlying evidence by hill and OFE."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from hills import HERE, sha

x = Path(os.environ["X"])


def trace():
    layers = pd.read_csv(x / "layers.csv")
    assert layers.initial_fraction.eq(0.75).all()
    keys = ["hill", "ofe"]

    def load(a):
        return layers[layers.model.eq(a)].drop(columns="model").reset_index(drop=True)

    d, f, e, c = map(load, ["D0", "F", "E", "C"])
    er = ["ki", "kr", "shear_pa"]
    pd.testing.assert_frame_equal(e, c, check_exact=True)
    pd.testing.assert_frame_equal(
        e.drop(columns=er), f.drop(columns=er), check_exact=True
    )
    pd.testing.assert_frame_equal(
        d.groupby(keys)[er].first(), f.groupby(keys)[er].first(), check_exact=True
    )
    mapped = pd.read_csv(x / "mapping.csv").merge(
        pd.read_csv(x / "erosion.csv"), on=keys, validate="one_to_one"
    )
    orig = pd.read_csv(HERE.parent / "r0/results/ofes.csv")
    mapped = mapped.merge(orig[keys + ["landuse"]], on=keys, validate="one_to_one")
    assert len(mapped) == 1904
    assert (mapped.landuse != mapped.selected).sum() == 6
    for prefix, values in [("old_", d), ("new_", c)]:
        profiles = values.groupby(keys, sort=False)
        assert profiles[er].nunique().eq(1).all().all()
        resolved = profiles.first()[["ksat_mm_h", *er]].copy()
        resolved["resolved_mm"] = profiles.bottom_mm.apply(
            lambda z: "|".join(z.astype(str))
        )
        resolved["resolved_depth_mm"] = profiles.bottom_mm.max()
        mapped = mapped.merge(
            resolved.add_prefix(prefix), on=keys, validate="one_to_one"
        )
        for name, col in zip(
            er,
            [
                "interrill_erodibility_kg_s_m4",
                "rill_erodibility_s_m",
                "critical_shear_pa",
            ],
        ):
            np.testing.assert_array_equal(
                mapped.pop(prefix + name), mapped[prefix + col]
            )
    units = json.loads((x / "units.json").read_bytes())["records"]
    records = []
    for k in json.loads((x / "CE.keys").read_bytes()):
        u = units[k]
        for row in u["components"]:
            records.append(
                {
                    "mukey": k,
                    "cokey": row["cokey"],
                    "share": row["pct"],
                    "effective": row["effective_pct"],
                    "material": row["material"],
                    "signals": "|".join(row["signals"]),
                    "horizons": "|".join(row["chkeys"]),
                    "leader": row["cokey"] == u["leader"],
                    "representative": u["leader"] or u["substitute"]["cokey"],
                    "substitute_unit": (u["substitute"] or {}).get("mukey"),
                    "flags": "|".join(u["reasons"]),
                    "bedrock_pct": u["bedrock_pct"],
                    "rubble_pct": u["rubble_pct"],
                    "rock_pct": u["rock_pct"],
                }
            )
    pd.DataFrame(records).to_csv(x / "components.csv", index=False)
    mapped["mineral_cokey"] = [
        units[str(k)]["leader"] or units[str(k)]["substitute"]["cokey"]
        for k in mapped.mukey
    ]
    mapped.to_csv(x / "profiles.csv", index=False, float_format="%.12g")
    for suffix in [
        "ksat_mm_h",
        "resolved_mm",
        "resolved_depth_mm",
        "critical_shear_pa",
    ]:
        print(suffix, (mapped["old_" + suffix] != mapped["new_" + suffix]).sum())
    evidence = []
    for i in range(1, 865):
        paths = {
            k: x / "CE" / f"p{i}.{k}"
            for k in ("base.yaml", "base.evidence.json", "soil.yaml")
        }
        for a in ["A", "B", "M", "D0", "F", "E", "C", "Z"]:
            base = x / a / str(i)
            name = (
                "D0.yaml"
                if a == "D0"
                else f"p{i}.sol"
                if a in ("A", "B", "M")
                else f"p{i}.soil.yaml"
            )
            paths[a] = base / name
            for suffix in ("man", "slp", "cli"):
                entry = base / f"p{i}.{suffix}"
                assert entry.samefile(x / "common" / entry.name)
                paths[suffix] = entry
            raw = (base / "run.toml").read_text().replace(name, f"p{i}.sol")
            assert raw == (x / "common" / f"p{i}.run.toml").read_text()
        evidence.append(dict(hill=i, **{k: sha(p) for k, p in paths.items()}))
    pd.DataFrame(evidence).to_csv(x / "decks.csv", index=False)


def pilots():
    rows = []
    for a in ("C", "E"):
        for i in (149, 580, 720, 741):
            parent = x / "failure" / a / str(i)
            revised = x / a / str(i)
            # Both attempts used this exact run path. Only the first outputs moved.
            assert str(revised.resolve() / "run.toml") in (parent / "log").read_text()
            if i == 741:
                assert "ENRICH class supply deficit" in (parent / "log").read_text()
                assert not (parent / "ok").exists()
            else:

                def body(base):
                    path = base / "output"
                    return {
                        p.relative_to(path): sha(p)
                        for p in path.rglob("*")
                        if p.is_file()
                    }

                assert body(parent) == body(revised)
            for case, folder in [("R11", parent), ("retry", revised)]:
                wall, u, s, rss = map(
                    float, (folder / "time").read_text().splitlines()[-1].split(",")
                )
                ok = folder / "ok"
                rows.append(
                    {
                        "model": a,
                        "hill": i,
                        "build": case,
                        "hbp": ok.read_text().strip() if ok.exists() else "failed",
                        "wall_s": wall,
                        "cpu_s": u + s,
                        "peak_KiB": int(rss),
                    }
                )
    pd.DataFrame(rows).to_csv(x / "pilot.csv", index=False)


if __name__ == "__main__":
    assert __debug__
    pilots()
    trace()
