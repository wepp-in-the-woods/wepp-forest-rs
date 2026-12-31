"""Offline checks on reference data and the proposed compatibility matrix."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_text())


def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def check_survey(cases):
    request, meta, body = map(read, ["request.json", "metadata.json", "survey.json"])
    for k in ("profile", "release", "dataset"):
        assert request[k] == meta[k] == body[k]
    assert len(request["mukeys"]) <= meta["max_mukeys"]
    data = body["tables"]
    assert set(data) == set(meta["tables"]) == set(body["counts"])
    indices = {}
    for table, rows in data.items():
        spec = meta["tables"][table]
        index = {r[spec["key"]]: r for r in rows}
        assert len(index) == len(rows) == body["counts"][table]
        assert list(map(int, index)) == sorted(map(int, index))
        for row in rows:
            assert row.keys() == spec["fields"].keys()
            for key, v in row.items():
                kind = spec["fields"][key][0]
                if v is not None:
                    assert isinstance(
                        v,
                        {"TEXT": str, "id": str, "INTEGER": int, "REAL": (float, int)}[
                            kind
                        ],
                    )
        indices[spec["key"]] = index
    for table, rows in data.items():
        for row in rows:
            for key in row.keys() & indices.keys():
                assert row[key] in indices[key]
    assert (
        set(cases["units"])
        == set(request["mukeys"])
        == set(indices["mukey"]) | set(body["missing"])
    )
    assert body["missing"] == ["9999999999"]
    for key, (status, reason, expected) in cases["units"].items():
        comp = [r for r in data["component"] if r["mukey"] == key]
        if status == "missing":
            assert not comp and key in body["missing"]
            continue
        shares = sum(r["comppct_r"] for r in comp)
        assert shares == (90 if reason == "incomplete_shares" else 100)
        rock = 0
        for c in comp:
            k = c["cokey"]
            contact = any(
                r["cokey"] == k
                and r["reskind"] == "Lithic bedrock"
                and r["resdept_r"] == 0
                for r in data["corestrictions"]
            )
            surface = any(
                r["cokey"] == k and r["desgnmaster"] == "R" and r["hzdept_r"] == 0
                for r in data["chorizon"]
            )
            if c["compname"] == "Rock outcrop" and surface and contact:
                rock += c["comppct_r"]
        assert rock == expected, (key, rock)
        if status == "candidate":
            assert max(comp, key=lambda c: c["comppct_r"])["cokey"] == reason
    assert indices["chkey"]["84547902"]["ksat_r"] == 0
    assert [
        r["resdept_r"] for r in data["corestrictions"] if r["cokey"] == "28210934"
    ] == [43, 69]
    assert indices["corestrictkey"]["7998166"]["reskind"] == "Paralithic bedrock"
    assert math.isclose(indices["chkey"]["85168203"]["ksat_r"] * 3.6, 0.0018)
    for c in ("28306532", "28306533", "28256906", "28256907"):
        assert all(h["cokey"] != c for h in data["chorizon"])
    completion = cases["mineral_completion"]
    for src, donor, bottom, k, cec, kf, values in completion["rows"]:
        r, d = indices["chkey"][src], indices["chkey"][donor]
        assert (
            r["cokey"] == completion["recipient"] and d["cokey"] == completion["donor"]
        )
        assert all(r[f] is None for f in completion["fields"])
        assert [d[f] for f in completion["fields"]] == values
        assert (10 * r["hzdepb_r"], 3.6 * r["ksat_r"], r["cec7_r"], r["kffact"]) == (
            bottom,
            k,
            cec,
            kf,
        )
    for fraction, area, local_soil, local_return, lateral_return in cases["exchange"]:
        assert area == 100 * (1 - fraction)
        assert local_soil == area * 0.01 and local_return == fraction
        assert lateral_return == (0.4 if area == 0 else 0)
    return sum(body["counts"].values())


def scenario(choice, source, change=""):
    # Start with real climate features and explicitly simulate future soil support.
    m = read("manifest.json")
    g = read("pins/generator-sidecar.json")
    readers = [read(f"pins/{role}.json")["features"] for role in ("hill", "watershed")]
    for r in readers:
        r["soil_yaml_schemas"] = [r["soil_yaml_schema"], m["preset"]["soil"]]
    profile, schema, _ = m["preset"]["profiles"][choice]
    inputs = {
        "inventory": m["binary_sha256"],
        "worker": m["binary_sha256"].copy(),
        "sidecar": digest("pins/generator-sidecar.json"),
        "generator": g,
        "readers": readers,
        "profile": profile,
        "schema": schema,
        "builder": 2,
        "method": {
            "Daymet": "daily_vp_v1",
            "PRISM": "melodist_h4_v1",
            "gridMET": "melodist_h4_v1",
        }[source],
        "hours": list(range(24)) if choice == "hourly" else [],
        "temperature": "smoothed" if choice == "daily" else None,
        "low": -1,
        "high": 3,
        "pairs": [[True, 45, 90], [False, 60, 85]],
    }
    if change == "old_generator":
        g["features"]["profiles"].pop("observed_hourly_parquet_v1")
    elif change in ("old_hill", "old_watershed"):
        readers[int(change == "old_watershed")]["climate_parquet_versions"] = [2]
    elif change == "swapped_binary":
        inputs["worker"]["cligen"] = inputs["worker"]["hill"]
    elif change == "worker_drift":
        inputs["worker"]["forest_soils"] = "0" * 64
    elif change == "missing_hour":
        inputs["hours"].pop(5)
    elif change == "masked_null":
        inputs["pairs"][1][1] = None
    elif change == "missing_extremum":
        inputs["pairs"][0][2] = None
    elif change == "no_soil_v2":
        readers[0].pop("soil_yaml_schemas")
    elif change:
        k, v = {
            "dew_only": ("method", "daily_tdew_v1"),
            "no_inventory": ("inventory", None),
            "stale_sidecar": ("sidecar", "0" * 64),
            "raw_schema_one": ("schema", 1),
            "no_builder": ("builder", 1),
            "explicit_temperature": ("temperature", "smoothed"),
            "reversed_temperature": ("low", 4),
        }[change]
        inputs[k] = v
    return inputs


def negotiate(choice, source, change=""):
    x = scenario(choice, source, change)
    if x["inventory"] != x["worker"] or x["sidecar"] != digest(
        "pins/generator-sidecar.json"
    ):
        return "identity"
    g = x["generator"]["features"]
    if x["profile"] not in g["profiles"]:
        return "profile"
    schema = x["schema"]
    if g["profiles"][x["profile"]] != schema:
        return "schema"
    if x["method"] not in g["humidity_input_methods"] or any(
        a is None or b is None or not 0 < a <= b <= 100 for _, a, b in x["pairs"]
    ):
        return "humidity"
    if x["low"] > x["high"] or (schema == 3 and x["temperature"] is not None):
        return "temperature"
    if schema == 3 and x["hours"] != list(range(24)):
        return "clock"
    for r in x["readers"]:
        if (
            schema not in r["climate_parquet_versions"]
            or "melodist_h4_v1" not in r["climate_hourly_humidity"]
        ):
            return "reader"
        if schema == 3 and g["hourly_method"] not in r["climate_hourly_air"]:
            return "reader"
        if schema == 2 and x["temperature"] not in r["hourly_temperature_methods"]:
            return "reader"
        if "wepp-forest-soil-v2" not in r.get("soil_yaml_schemas", []):
            return "soil"
    if x["builder"] != 2:
        return "builder"
    return "eligible"


def main():
    assert __debug__, "run without -O"
    manifest = read("manifest.json")
    for name, want in manifest["artifacts"].items():
        assert digest(name) == want, name
    cases = read("cases.json")
    rows = check_survey(cases)
    caps = read("pins/cligen.json")
    side = read("pins/generator-sidecar.json")
    assert side["sha256"] == manifest["binary_sha256"]["cligen"]
    assert side["capabilities_sha256"] == digest("pins/cligen.json")
    assert side["source_commit"] == manifest["sources"]["cligen-rs"]["revision"]
    for p, v in side["features"]["profiles"].items():
        assert p in caps["generation_profiles"] and v in caps["cli_parquet_versions"]
    for role in ("hill", "watershed"):
        pin = read(f"pins/{role}.json")
        assert pin["sha256"] == manifest["binary_sha256"][role]
        assert pin["binary_role"] == ("hillslope" if role == "hill" else role)
        f = pin["features"]
        assert f["soil_yaml_schema"] == "wepp-forest-soil-v1"
        assert any(
            (v["major"], v["minor"]) == (3, 0)
            for v in f["hbp_write_profiles" if role == "hill" else "hbp_read_profiles"]
        )
    for source in read("weather.json")["series"]:
        for choice in ("daily", "hourly"):
            assert negotiate(choice, source) == "eligible"
    for choice, source, mutation, reason in cases["unsupported"]:
        assert negotiate(choice, source, mutation) == reason, mutation
    print(
        f"{rows} source rows, 6 climate combinations, {len(cases['unsupported'])} exclusions. Reference only."
    )


if __name__ == "__main__":
    main()
