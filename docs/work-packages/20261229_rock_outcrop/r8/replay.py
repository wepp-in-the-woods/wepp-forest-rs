"""Stage the R4 Cedar controls as v2 files in a new, private directory."""

import json
import shlex
import sys
from pathlib import Path

HEADER = "soil_albedo initial_saturation_fraction interrill_erodibility_kg_s_m4 rill_erodibility_s_m critical_shear_pa"
LAYER = (
    "bottom_mm fine_earth_bulk_density_g_cm3 vertical_ksat_mm_h lateral_to_vertical_ratio "
    "prepared_fc_m3_m3 prepared_wp_m3_m3 sand_pct clay_pct organic_matter_pct cec_meq_per_100g rock_dry_mass_pct"
)


def numbers(keys, values):
    return dict(zip(keys.split(), map(float, values), strict=True))


def stage(archive, root, hill):
    source = archive / "inputs/M"
    target = root / str(hill)
    target.mkdir(parents=True)
    for name in [
        "frost.txt",
        "pmetpara.txt",
        *[f"p{hill}.{x}" for x in ["man", "cli", "slp", "sol"]],
    ]:
        (target / name).symlink_to(source / name)
    template = (source / f"p{hill}.run.toml").read_text()
    (target / "legacy.toml").write_text(template)
    lines = iter(
        line
        for line in (source / f"p{hill}.sol").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    )
    assert next(lines).strip() == "7778"
    next(lines)
    count, flag = map(int, next(lines).split())
    mineral = []
    for _ in range(count):
        name, texture, n, *props = shlex.split(next(lines))
        layers = [numbers(LAYER, next(lines).split()) for _ in range(int(n))]
        mineral.append(
            dict(name=name, texture=texture, layers=layers, **numbers(HEADER, props))
        )
        enabled, depth, k = next(lines).split()
        mineral[-1]["bottom_boundary"] = {
            "enabled": int(enabled),
            "thickness_mm": float(depth),
            "conductivity_mm_h": float(k),
        }
    assert not list(lines)
    shares = [
        float(line.split()[0])
        for line in (archive / f"D0/{hill}/fractions").read_text().splitlines()
    ]
    for case, fractions in [
        ("M", [0.0] * count),
        ("D0", [1.0 - s for s in shares]),
        ("rock", [1.0] * count),
        (
            "contact",
            [
                float(j in {2, 3} if hill == 793 else j == count)
                for j in range(1, count + 1)
            ],
        ),
    ]:
        ofes = [
            {
                "source_key": f"R4-{hill}-{i}",
                "rock_area_fraction": f,
                "mineral": m if f < 1 else None,
            }
            for i, (f, m) in enumerate(zip(fractions, mineral, strict=True), 1)
        ]
        doc = {
            "schema": "wepp-forest-soil-v2",
            "frost_and_conductivity_adjustment": bool(flag),
            "ofes": ofes,
        }
        (target / f"{case}.yaml").write_text(json.dumps(doc, indent=2))
        (target / f"{case}.toml").write_text(
            template.replace(f"p{hill}.sol", f"{case}.yaml")
        )


if __name__ == "__main__":
    for value in sys.argv[3:]:
        stage(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), int(value))
