"""Bound the high-rate check to its first year. Never include in annual scoring."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

from build import sub
from run import start

w = Path(sys.argv[1]).resolve()
years = int(sys.argv[2]) if len(sys.argv) > 2 else 1
assert years in (1, 2)
out = w / ("first_year" if years == 1 else "two_year")
(out / "candidate").parent.mkdir()
(out / "candidate").symlink_to(w / "underflow/candidate")
directory = out / "decks/blackwood/61/D"
directory.mkdir(parents=True)
for item in (w / "decks/blackwood/61/D").iterdir():
    dest = directory / item.name
    if item.name == "p61.run.toml":
        dest.write_text(sub(item.read_text(), "years = 46", f"years = {years}"))
    else:
        dest.symlink_to(item)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(lambda g: start(out, "blackwood", 61, g, 8), ["equal", "flux"]))
