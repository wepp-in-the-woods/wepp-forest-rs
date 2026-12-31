"""Cross-check each derived component, contact and selected K with its original survey evidence."""

import json
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def audit(pair):
    src, dest = pair
    totals = Counter()
    with src.open() as f, dest.open() as g:
        expected = {}
        for line in g:
            u = json.loads(line)
            expected[u["mukey"]] = u
        for line in f:
            t = json.loads(line)
            k = t["mapunit"][0]["mukey"]
            u = expected.pop(k)
            components = {c["cokey"]: c for c in u["components"]}
            assert len(components) == len(u["components"]) == len(t["component"]), k
            horizons = {h["chkey"]: h for h in t["chorizon"]}
            totals["units"] += 1
            totals["horizons"] += len(horizons)
            totals["source_zero_k"] += sum(h["ksat_r"] == 0 for h in horizons.values())
            for original in t["component"]:
                ck = original["cokey"]
                c = components[ck]
                totals["components"] += 1
                assert original["comppct_r"] == c["pct"], (k, ck)
                contacts = [r for r in t["corestrictions"] if r["cokey"] == ck]
                assert {r["corestrictkey"] for r in contacts} == {
                    r["corestrictkey"] for r in c["restrictions"]
                }, (k, ck)
                totals["restrictions"] += len(contacts)
                for h in c["chkeys"]:
                    assert horizons[h]["cokey"] == ck, (k, h)
                name = (original["compname"] or "").strip().lower()
                if (
                    name.startswith("rock outcrop")
                    and any(
                        r["reskind"] == "Lithic bedrock" and r["resdept_r"] == 0
                        for r in contacts
                    )
                    and any(
                        (h["desgnmaster"] or "").strip() == "R" and h["hzdept_r"] == 0
                        for h in horizons.values()
                        if h["cokey"] == ck
                    )
                ):
                    totals["rs0_discovery"] += 1
                    if c["material"] != "outcrop":
                        totals["discovery_only_" + name] += 1
                if c["material"] == "outcrop":
                    assert original["compname"].strip().lower() == "rock outcrop"
                    assert any(
                        r["reskind"] == "Lithic bedrock" and r["resdept_r"] == 0
                        for r in contacts
                    )
                    assert any(
                        h["desgnmaster"] == "R" and h["hzdept_r"] == 0
                        for h in horizons.values()
                        if h["cokey"] == ck
                    )
                    totals["confirmed_components"] += 1
                if "completion" in c:
                    for copied in c["completion"]["rows"]:
                        h = horizons[copied["recipient"]]
                        for name in copied["fields"]:
                            assert h[name] is None, (k, h["chkey"], name)
                            totals["filled_missing_fields"] += 1
                if "substitute" in c:
                    assert c["material"] == "no_horizons" and not any(
                        h["cokey"] == ck for h in horizons.values()
                    ), (k, ck)
                if ck != u["leader"] or c["material"] != "mineral":
                    continue
                layers = u["mineral"]["layers"]
                assert len(layers) <= len(c["chkeys"])
                for l, hkey in zip(layers, c["chkeys"]):
                    h = horizons[hkey]
                    assert (
                        l["bottom_mm"] <= 10 * h["hzdepb_r"] and h["desgnmaster"] != "R"
                    ), (k, hkey)
                    if h["ksat_r"] is not None:
                        assert math.isclose(
                            l["vertical_ksat_mm_h"], 3.6 * h["ksat_r"], rel_tol=1e-14
                        ), (k, hkey)
                        totals["selected_measured_k"] += 1
                        totals["selected_zero_k"] += int(h["ksat_r"] == 0)
                if len(layers) < len(c["chkeys"]):
                    stop = horizons[c["chkeys"][len(layers)]]
                    if stop["ksat_r"] == 0:
                        assert (
                            u["mineral"]["bottom_boundary"]["conductivity_mm_h"] == 0
                        ), (k, ck)
                        totals["hydraulic_zero_boundary"] += 1
                elif c["boundary_um_s"] == 0:
                    assert u["mineral"]["bottom_boundary"]["conductivity_mm_h"] == 0, (
                        k,
                        ck,
                    )
                    totals["geological_zero_boundary"] += 1
    assert not expected
    return totals


if __name__ == "__main__":
    src, dest = map(Path, sys.argv[1:])
    manifest = json.loads((src / "manifest.json").read_bytes())
    counts = Counter()
    with ProcessPoolExecutor(max_workers=6) as pool:
        for totals in pool.map(
            audit, ((src / file, dest / file) for file in manifest["parts"])
        ):
            counts.update(totals)
    for metric, key in zip(
        ("units", "components", "horizons", "restrictions"),
        ("mapunit", "component", "chorizon", "corestrictions"),
        strict=True,
    ):
        assert counts[metric] == manifest["counts"][key]
    print(counts)
    (HERE / "results/audit.json").write_text(
        json.dumps(counts, indent=2, sort_keys=True) + "\n"
    )
