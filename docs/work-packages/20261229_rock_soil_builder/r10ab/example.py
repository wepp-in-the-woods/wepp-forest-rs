"""Preserve a complete standalone example from the verified spatial replay."""

import hashlib
import json
import sys
from pathlib import Path

import pyarrow.parquet as pq


def example(root):
    (row,) = [
        r
        for r in pq.read_table(root / "soils.parquet").to_pylist()
        if r["mukey"] == "61829" and r["hillslope_id"] == 55
    ]
    out = {"soils_parquet_row": row}
    for key, name in (
        ("evidence", "base.evidence.json"),
        ("base", "base.yaml"),
        ("soil", "soil.yaml"),
    ):
        raw = (root / f"p{row['hillslope_id']}.{name}").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row[key + "_sha256"]
        out[key] = json.loads(raw)
    assert out["soil"]["ofes"][0]["rock_area_fraction"] == 0.7
    assert out["evidence"]["units"]["61829"]["leader"] == "28066775"
    return out


if __name__ == "__main__":
    print(json.dumps(example(Path(sys.argv[1])), sort_keys=True, indent=2))
