"""Exercise split requests, interrupted batches, changed identities and publication using R6."""

import argparse
import json
import sqlite3
import tempfile
from pathlib import Path
from urllib.error import HTTPError

from selection import records
from verify import R6, RS, module


def check(path, db):
    api = module("evidence", path / "wepppy/soils/forest_rs/evidence.py")
    ref = module("independent", R6 / "survey.py")
    meta = json.loads((R6 / "metadata.json").read_bytes())
    source = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    keys = ["61825", "61857"]
    calls = []

    def fetch(url, req=None):
        if req is None:
            return meta
        batch = req["mukeys"]
        calls.append(batch)
        if len(batch) > 1:
            raise HTTPError(url, 413, "size", {}, None)
        return ref.project(source, req)[1]

    def interrupt(url, req=None):
        if req and req["mukeys"] == keys[1:]:
            raise TimeoutError
        return fetch(url, req)

    with tempfile.TemporaryDirectory() as tmp:
        cache = Path(tmp)
        for fetcher, error in [
            (interrupt, TimeoutError),
            (lambda url: dict(meta, release="other"), ValueError),
        ]:
            try:
                api.acquire("local", keys, cache, "a", fetcher)
            except error:
                assert not list(cache.rglob("*.json"))
            else:
                raise AssertionError("incomplete request succeeded")
        calls.clear()
        groups = api.acquire("local", keys, cache, "a", fetch)
        assert calls == [keys, keys[:1], keys[1:]] and len(groups) == 2
        calls.clear()
        assert (
            api.acquire("local", keys, cache, "b", fetch) == groups and len(calls) == 3
        )
        assert len(list(cache.rglob("*.json"))) == 4
        cases = json.loads((RS / "rs4/results/cases.json").read_bytes())
        out = cache / "demo.soil.yaml"
        opts = {"saturation": 0.7, "frost": True, "raster_sha256": "sample"}
        api.stage(out, [(100, {"61857": 100})], cases, "b", **opts)
        # A larger excluded component is evidence, never an extra staging gate.
        trial = cache / "selection.soil.yaml"
        here = Path(__file__).resolve().parent
        ident = json.loads((here / "verification.json").read_bytes())["catalog"]
        footprint = [(100, {"49524": 100})]
        api.stage(
            trial,
            footprint,
            cases,
            ident,
            saturation=0.7,
            frost=True,
            raster_sha256=api.digest(footprint),
        )
        for file in (trial, trial.with_suffix(".evidence.json")):
            assert file.read_bytes() == (here / "example" / file.name).read_bytes()
        rows = list(records(trial))[1:]
        assert [(r[5], r[6], r[8], r[9]) for r in rows] == [
            ("28434894", 70, "excluded", "pore_space"),
            ("28434895", 20, "excluded", "texture"),
            ("28434896", 5, "selected", ""),
            ("28434897", 5, "excluded", "texture"),
        ]
        trial.write_bytes(trial.read_bytes() + b" ")
        try:
            list(records(trial))
        except ValueError:
            pass
        else:
            raise AssertionError("Drifted soil accepted")
        before = {p: p.read_bytes() for p in cache.iterdir() if p.is_file()}
        for mix in (
            {"61829": 100},
            {"61859": 55, "61857": 45},
            {"1652136": 100},
            {"464804": 100},
            {"61857": 90},
        ):
            try:
                api.stage(out, [(100, mix)], cases, "b", **opts)
            except ValueError:
                assert all(p.read_bytes() == raw for p, raw in before.items())
            else:
                raise AssertionError(mix)
    print("Split, interrupted, stale, identity and five footprint refusals passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wepppy", type=Path)
    parser.add_argument("gpkg", type=Path)
    args = parser.parse_args()
    check(args.wepppy, args.gpkg)
