"""Verify the wider diagnostic projection on the unaffected Daymet pair."""

import json
import shutil
import subprocess

import pyarrow.parquet as pq
from histories import sha, x

exe = x / "diagnostic/target/release/cligen"
rows = []
for mode in ["daily", "hourly"]:
    src = x / "weather" / f"381-Daymet-{mode}"
    dest = x / f"width-{mode}"
    dest.mkdir()
    for f in ["daily.prn.parquet", "station.par", "inp.yaml", "hourly.parquet"]:
        if (src / f).is_file():
            shutil.copyfile(src / f, dest / f)
    subprocess.run(
        [exe, "run", "inp.yaml"],
        check=True,
        cwd=dest,
        env={},
        stdout=subprocess.DEVNULL,
    )
    paths = [p / "site.cli.parquet" for p in [src, dest]]
    a, b = map(pq.read_table, paths)
    assert a.equals(b)
    rows.append(
        {
            "mode": mode,
            "rows": len(a),
            "columns": len(a.column_names),
            "installed": sha(paths[0]),
            "diagnostic": sha(paths[1]),
        }
    )
print(rows)
(x / "results/width.json").write_text(json.dumps(rows, indent=2) + "\n")
