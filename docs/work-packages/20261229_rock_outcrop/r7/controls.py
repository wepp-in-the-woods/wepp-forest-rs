"""Check unchanged mineral calculations against the pinned API 1 binary and R6 climate inputs."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import forest_soils
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent


def mineral():
    cases = json.loads(
        (
            HERE.parents[1] / "20261229_rock_soil_builder/rs4/results/cases.json"
        ).read_bytes()
    )
    tables = json.loads((HERE.parent / "r6/survey.json").read_bytes())["tables"]
    assert forest_soils.API_VERSION == 1
    requests = []
    for key in ("61824", "61825", "61857", "61858"):
        leader = cases[key]["leader"]
        layers = sorted(
            [h for h in tables["chorizon"] if h["cokey"] == leader],
            key=lambda h: h["hzdepb_r"],
        )
        requests.append([key, [layers]])
    original = json.loads(forest_soils.derive(json.dumps(requests)))
    checks = {}
    for k, old in original:
        new = cases[k]["mineral"]
        old["rows"] = [h for h in old["rows"] if h["valid"]]
        assert old["count"] == len(new["layers"])
        for h, l in zip(old["rows"][: old["count"]], new["layers"], strict=True):
            for name, source in [
                ("prepared_fc_m3_m3", "field_cap"),
                ("prepared_wp_m3_m3", "wilt_pt"),
                ("rock_dry_mass_pct", "smr"),
                ("fine_earth_bulk_density_g_cm3", "dbthirdbar_r"),
                ("lateral_to_vertical_ratio", "anisotropy"),
                ("cec_meq_per_100g", "cec7_r"),
                ("sand_pct", "sandtotal_r"),
                ("clay_pct", "claytotal_r"),
                ("organic_matter_pct", "om_r"),
            ]:
                assert h[source] == l[name], (k, name, h[source], l[name])
            assert h["ksat_r"] * 3.6 == l["vertical_ksat_mm_h"]
        for name, source in [
            ("critical_shear_pa", "shear"),
            ("interrill_erodibility_kg_s_m4", "interrill"),
            ("rill_erodibility_s_m", "rill"),
        ]:
            assert old["rows"][0][source] == new[name]
        checks[k] = old["count"]
    assert len(checks) == 4
    return {
        "legacy_binary": hashlib.sha256(
            Path(forest_soils.__file__).read_bytes()
        ).hexdigest(),
        "layers": checks,
    }


def climate(wepppy, products):
    spec = importlib.util.spec_from_file_location(
        "adapter", wepppy / "wepppy/climates/observed_reconstruction.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = {}
    names = {
        "day": "date",
        "rain": "precip_mm",
        "low": "tmin_c",
        "high": "tmax_c",
        "dew": "tdew_c",
        "measured": "source_observed",
        "vp": "vp_pa",
        "rh_lo": "rhmin_pct",
        "rh_hi": "rhmax_pct",
    }
    for source in ("PRISM", "Daymet", "gridMET"):
        root = products / source / "v3"
        d = pq.read_table(root / "daily.prn.parquet")
        assert d.equals(pq.read_table(root.parent / "v2/daily.prn.parquet"))
        expected = d.rename_columns([names[n] for n in d.column_names])
        daily = expected
        if source == "PRISM":
            low, high = zip(
                *[
                    (1.0, 15.0) if i == 1 else (3.0, 1.0) if i == 2 else (0.5, 3.0)
                    for i in range(len(d))
                ]
            )
            daily = (
                daily.drop(["rhmin_pct", "rhmax_pct"])
                .append_column("vpdmin", pa.array(low))
                .append_column("vpdmax", pa.array(high))
            )
        out, method, flags = module.prepare_daily(
            daily, source, deficit_unit="hPa" if source == "PRISM" else None
        )
        assert expected.equals(out.select(expected.column_names)), source
        donor = (
            pq.read_table(root / "hourly.parquet")
            .select(["start", "air"])
            .rename_columns(["timestamp_utc", "t2m_k"])
        )
        assert module.prepare_hourly(out, donor, -480).equals(donor)
        results[source] = {
            "days": len(out),
            "hours": len(donor),
            "method": method,
            "flags": len(flags),
        }
    return results


if __name__ == "__main__":
    result = {"mineral": mineral(), "daily": climate(*map(Path, sys.argv[1:]))}
    (HERE / "controls.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
