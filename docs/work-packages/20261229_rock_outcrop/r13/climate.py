"""Check the pinned producer and ensure a weather pair differs only in hourly air."""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq
from wepp_runner.forest_release import digest
from wepppy.climates.forest_weather import generate

root = Path(sys.argv[1])
base = root / "weather"
inventory = json.loads(Path("/opt/r11/r11-runtime.json").read_bytes())["inventory"]
exe = Path(inventory["generator"])
assert digest(exe) == inventory["generator_sha"]


def pair(path):
    label = path.stem
    i, source = label.split("-")
    series = {
        "source": source,
        "utc_offset_minutes": -480,
        "burn": 17,
        "deficit_unit": "hPa",
    }
    inputs = {
        "daily": path,
        "hourly": root / "air.parquet",
        "station": base / "station.par",
    }
    result = {}
    tables = []
    bypass = []
    for mode in ["daily", "hourly"]:
        directory = base / f"{label}-{mode}"
        stamp = directory / "receipt.json"
        if not stamp.exists():
            if directory.exists():
                shutil.rmtree(directory)
            try:
                meta = generate(directory, inputs, series, mode, exe)
            except subprocess.CalledProcessError:
                # Only test the wider text projection after reproducing
                # the precise four-character field overflow on this input.
                assert source == "Daymet"
                check = subprocess.run(
                    [exe, "run", "inp.yaml"],
                    cwd=directory,
                    capture_output=True,
                    check=False,
                    env={},
                )
                assert check.returncode and b'field 9: "****"' in check.stderr, (
                    check.stderr
                )
                shutil.rmtree(directory)
                meta = generate(
                    directory,
                    inputs,
                    series,
                    mode,
                    root / "diagnostic/target/release/cligen",
                )
                meta["failure"] = check.stderr.decode().strip()
                assert "****" not in (directory / "site.cli").read_text()
                assert pq.read_table(directory / "site.cli.parquet")[
                    "solar_langley_day"
                ].equals(pq.read_table(path)["solar_langley_day"])
            stamp.write_text(json.dumps(meta))
        meta = json.loads(stamp.read_text())
        target = directory / "site.cli.parquet"
        assert digest(target) == meta["climate_sha256"]
        bypass.append(meta.get("failure"))
        tables.append(pq.read_table(target))
        result[mode] = meta["climate_sha256"]
    a, b = tables
    diffs = [key for key in a.column_names if not a[key].equals(b[key])]
    print(label, len(a), diffs, flush=True)
    assert set(diffs) <= {"generation_profile", "run_id"}, diffs
    assert bypass[0] == bypass[1]
    return dict(
        text_error=bypass[0],
        hill=i,
        source=source,
        days=len(a),
        observed=meta["observed"],
        adjustments=len(meta["adjustments"]),
        input=digest(path),
        **result,
    )


with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(pair, sorted(base.glob("*-*.parquet"))))
assert len(rows) == 12
(root / "pairs.json").write_text(json.dumps(rows, indent=2))
