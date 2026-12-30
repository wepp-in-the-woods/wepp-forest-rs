"""Manual RS4 replay of the R7 native API on immutable survey partitions."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import forest_soils


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(src, out, reverse):
    manifest = json.loads((src / "manifest.json").read_text())
    assert manifest["metadata"] == json.loads(
        (
            Path(__file__).parents[2] / "20261229_rock_outcrop/r6/metadata.json"
        ).read_text()
    )
    out.mkdir(exist_ok=True)
    catalog = forest_soils.SurveyCatalog()
    assert forest_soils.SURVEY_API_VERSION == 2
    start = time.monotonic()
    parts = list(manifest["parts"].items())
    if reverse:
        if any(out.iterdir()):
            raise ValueError("Use an empty directory to test a fresh catalog")
        parts.reverse()
    for i, (name, digest) in enumerate(parts):
        raw = (src / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        catalog.add(raw.decode())
        if i % 40 == 0:
            print("catalog", i, time.monotonic() - start, flush=True)
    assert catalog.freeze() == manifest["counts"]["mapunit"]
    stamp = {
        "binary": sha(Path(forest_soils.__file__)),
        "manifest": sha(src / "manifest.json"),
    }
    for i, name in enumerate(manifest["parts"]):
        path = out / name
        receipt = out / (name + ".json")
        if (
            path.exists()
            and receipt.exists()
            and json.loads(receipt.read_text()) == {**stamp, "sha256": sha(path)}
        ):
            continue
        rows = (src / name).read_text().splitlines()
        tmp = path.with_suffix(".partial")
        with tmp.open("w") as f:
            for j in range(0, len(rows), 64):
                result = json.loads(catalog.derive("\n".join(rows[j : j + 64])))
                assert len(result) == len(rows[j : j + 64])
                for key, r in result.items():
                    assert key == r["mukey"]
                    f.write(
                        json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n"
                    )
        tmp.replace(path)
        receipt.write_text(json.dumps({**stamp, "sha256": sha(path)}))
        if i % 20 == 0:
            print("profiles", i, time.monotonic() - start, flush=True)
    print(stamp, time.monotonic() - start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--reverse",
        action="store_true",
        help="Ingest donor partitions in reverse order for an independent repeat",
    )
    args = parser.parse_args()
    build(args.source, args.out, args.reverse)
