"""One nearest ERA5-Land node serves the four R13 sentinel hills."""

import json
import sys
import time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError

import pyarrow.parquet as pq
from wepppy.climates.era5_land import _fetch, acquire


def fetch(params):
    for attempt in range(4):
        try:
            time.sleep(1)
            return _fetch(params)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(int(exc.headers.get("Retry-After", 30 + 30 * attempt)))


def main(root):
    cache = root / "air"
    cache.mkdir(exist_ok=True)
    series, report = acquire(
        cache,
        "r13-20261230",
        {"cell": [39.1, -120.2]},
        date(1980, 1, 1),
        date(2026, 1, 1),
        sampling="nearest",
        fetch=fetch,
    )
    (root / "donors.json").write_text(json.dumps(report, indent=2))
    pq.write_table(series["cell"], root / "air.parquet")
    print(len(series["cell"]), report["requests"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
