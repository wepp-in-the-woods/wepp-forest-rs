"""Independent direct SQLite, HTTP, cache, national and OFE staging comparisons."""

import argparse
import csv
import importlib.util
import json
import sqlite3
import time
import urllib.error
from pathlib import Path

import forest_soils

HERE = Path(__file__).resolve().parent
R6 = HERE.parent / "r6"
RS = HERE.parents[1] / "20261229_rock_soil_builder"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def batches(keys):
    for i in range(0, len(keys), 48):
        yield keys[i : i + 48]


def compare(args):
    api = module("evidence", args.wepppy / "wepppy/soils/forest_rs/evidence.py")
    sqlite = module("reference", R6 / "survey.py")
    args.out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((R6 / "metadata.json").read_bytes())
    assert api.digest(meta) == api.METADATA
    req = json.loads((R6 / "request.json").read_bytes())
    keys = {r["mukey"] for r in csv.DictReader((RS / "rs1/results/cases.csv").open())}
    keys.update(req["mukeys"][:-1])
    db = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
    # Include a deterministic geographic spread in addition to both inventories and rare cases.
    keys.update(
        str(r[0])
        for r in db.execute(
            "select min(mukey) from mapunit group by lkey order by lkey limit 100 offset 1750"
        )
    )
    keys = sorted(keys, key=int)
    pool, catalog_id = api.catalog(args.source, forest_soils)
    print("loaded", catalog_id, flush=True)
    for _ in range(90):
        try:
            assert api._fetch(args.url + "/v2/metadata") == meta
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 503:
                raise
            time.sleep(5)
    direct = {}
    total = 0
    for batch in batches(keys):
        r = dict(req, mukeys=batch)
        _, expected = sqlite.project(db, r)
        actual = api._fetch(args.url + "/v2/survey", r)
        if actual != expected:
            for name, values in expected["tables"].items():
                for left, right in zip(values, actual["tables"][name], strict=True):
                    if left != right:
                        raise AssertionError(
                            (
                                name,
                                {
                                    k: (v, right.get(k))
                                    for k, v in left.items()
                                    if v != right.get(k)
                                },
                            )
                        )
            raise AssertionError("cardinality")
        total += sum(actual["counts"].values())
        direct.update(api.resolve([expected["tables"]], pool))

    def warm(url, data=None):
        assert data is None
        return meta

    cold = api.acquire(args.url, keys, args.out / "cache", catalog_id)
    assert cold == api.acquire(
        args.url, keys[::-1], args.out / "cache", catalog_id, warm
    )
    assert api.resolve(cold, pool) == direct
    for group in cold:
        for rows in group.values():
            rows.reverse()
    assert api.resolve(cold[::-1], pool) == direct
    for key in req["mukeys"][:-1]:
        one = api.acquire(args.url, [key], args.out / "single", catalog_id)
        assert api.resolve(one, pool)[key] == direct[key]
    for k, (status, leader, rock) in json.loads((R6 / "cases.json").read_text())[
        "units"
    ].items():
        if status == "missing":
            continue
        row = direct[k]
        assert (row["status"], row["rock_pct"]) == (status, rock), (k, row["reasons"])
        if status == "candidate":
            assert row["leader"] == leader
    completion = next(
        c["completion"]
        for c in direct["61829"]["components"]
        if c["cokey"] == "28066775"
    )
    assert completion["cokey"] == "28066747" and len(completion["rows"]) == 2
    assert direct["61829"]["mineral"]["layers"][0]["cec_meq_per_100g"] == 22.5
    assert direct["500960"]["status"] == "review"
    assert direct["500960"]["components"][1]["substitute"]["scope"] == "national_center"
    path = args.out / "pair.soil.yaml"
    receipt = api.stage(
        path,
        [(100, {"61857": 75, "61825": 25}), (20, {"61858": 20})],
        direct,
        catalog_id,
        saturation=0.75,
        frost=True,
        raster_sha256=api.digest("synthetic R6 footprints"),
    )
    saved = json.loads(path.read_bytes())
    assert receipt["base_sha256"] == api.digest(saved)
    assert [v["rock_area_fraction"] for v in saved["ofes"]] == [0.05, 0.06]
    indexed = set()
    for part in args.results.glob("*.ndjson"):
        for line in part.open():
            item = json.loads(line)
            key = item["mukey"]
            if key in direct:
                assert direct[key] == item, key
                indexed.add(key)
    assert indexed == set(keys), len(indexed)
    summary = {
        "catalog": catalog_id,
        "keys": len(keys),
        "rows": total,
        "single": 15,
        "staged_sha256": receipt["base_sha256"],
        "sample_sha256": api.digest(direct),
    }
    (args.out / "verification.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("wepppy", "source", "db", "results", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("url")
    compare(parser.parse_args())
