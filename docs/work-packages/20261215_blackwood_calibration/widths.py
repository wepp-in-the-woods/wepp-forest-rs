"""Change only channel widths using the checked corrected upstream areas."""

import csv
import re
import sys
from pathlib import Path

from route import HERE

source, dest = [Path(p).resolve() for p in sys.argv[1:]]
with (HERE.parent / "20261214_blackwood_widths/blackwood_widths.csv").open() as f:
    widths = list(csv.DictReader(f))
assert [int(w["wepp_id"]) for w in widths] == list(range(587, 893))
runs = dest / "runs"
runs.mkdir(parents=True)
(dest / "output").symlink_to(source / "output", target_is_directory=True)
for path in (source / "runs").iterdir():
    if re.match(r"p[0-9]", path.name):
        continue
    if path.name != "pw0.slp":
        (runs / path.name).symlink_to(path)
        continue
    lines = path.read_bytes().splitlines(keepends=True)
    for i, row in enumerate(widths):
        j = 2 + i * 3
        token = list(re.finditer(rb"\S+", lines[j]))[1]
        assert float(token[0]) == float(row["archived_wepp_m"])
        lines[j] = (
            lines[j][: token.start()] + row["rebuilt_wepp_m"].encode() + lines[j][token.end() :]
        )
    (runs / path.name).write_bytes(b"".join(lines))
