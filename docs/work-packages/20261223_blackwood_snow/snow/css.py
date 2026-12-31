"""Optional rebuild of the regional series from the hash-pinned NRCS donor cache."""

import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OBS = HERE.parents[3] / "tests/fixtures/snotel_observed/observations"


def reduce():
    source = json.loads((OBS / "provenance/snotel_css_lab_ca.json").read_bytes())
    series, meta = source["raw_files"]
    for file in (series, meta):
        assert (
            hashlib.sha256(Path(file["path"]).read_bytes()).hexdigest()
            == file["sha256"]
        )
    (station,) = json.loads(Path(meta["path"]).read_bytes())
    print(
        {k: station[k] for k in ("latitude", "longitude", "elevation", "dataTimeZone")}
    )
    (data,) = json.loads(Path(series["path"]).read_bytes())
    saved = []
    for field in data["data"]:
        code = field["stationElement"]["elementCode"]
        if code in ("PREC", "WTEQ", "SNWD", "TMAX", "TMIN"):
            rows = [
                {
                    k: v
                    for k, v in row.items()
                    if k in ("date", "value", "qcFlag", "qaFlag")
                }
                for row in field["values"]
            ]
            saved.append({"stationElement": {"elementCode": code}, "values": rows})
    payload = json.dumps([{"data": saved}], separators=(",", ":")).encode()
    (HERE / "428.json.gz").write_bytes(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    reduce()
