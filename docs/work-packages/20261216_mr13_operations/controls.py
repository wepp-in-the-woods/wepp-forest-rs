"""Extend the staged MR-13 P11 control. Supply the replay directory and new output."""

import shutil
import subprocess
import sys
from pathlib import Path

from replay import ENV, event, rows

replay, root = (Path(x).resolve() for x in sys.argv[1:])
source = replay / "cases/multi"
runs = root / "runs"
shutil.copytree(source / "runs", runs)
binary = Path("target/release/wepp-forest-rs").resolve()
deck = (runs / "late.run.toml").read_text().split("[[inputs.rain_events]]")[0]
original = (runs / "p11.wq").read_text()
quiet = (runs / "quiet").read_text()
(runs / "dose").write_text(quiet.rstrip().replace("\n0\n", "\n1\n") + "\n2000 6 29 0 4 0 0 1 0 0 1 0 0 0 0\n")
(runs / "dose.wq").write_text(original.replace('id = 2\nmanagement = "quiet"', 'id = 2\nmanagement = "dose"'))

# Substitute explicit rain for the one original Dec 31 rain record.
climate = (runs / "p11.cli").read_text().splitlines()
record = climate[15 + 365].split()
assert record[:4] == ["31", "12", "2000", "4.2"]
record[3:7] = ["0.0"] * 4
climate[15 + 365] = " ".join(record)
(runs / "calendar.cli").write_text("\n".join(climate) + "\n")
calendar = deck.replace("p11.cli", "calendar.cli") + event(366, 82800, 3600, 72)


def run(label, text, config="p11.wq"):
    path = runs / (label + ".toml")
    path.write_text(text)
    out = root / label
    out.mkdir()
    ledger = out / "daily.csv.ledger"
    with (out / "daily.csv").open("wb") as stream, (out / "trace").open("wb") as log:
        subprocess.run(
            [binary, "run", path],
            cwd=runs,
            env=dict(ENV, WEPP_WQ_CONFIG=config, WEPP_WQ_BUDGET_FILE=str(ledger)),
            stdout=stream,
            stderr=log,
            check=True,
        )
    return rows(ledger)


crossing = event(180, 82800, 3600, 72)
dose = run("dose", deck + crossing, "dose.wq")
base = rows(source / "late/daily.csv.ledger")
assert dose[: 180 * 9] == base[: 180 * 9]
for a, b in zip(dose[180 * 9 : 181 * 9], base[180 * 9 : 181 * 9], strict=True):
    assert a["surface_in"] == b["surface_in"] and a["sediment_in"] == b["sediment_in"]
    assert int(a["operations"]) == int(a["ofe"] == "2" and a["species"] == "3")
run("overlap", deck + crossing + event(181, 0, 1800, 24) + event(181, 1, 1800, 24))
run("noon", deck + event(180, 43200, 3600, 72))
full = run("calendar", calendar)
stop = run("terminal", calendar.replace("years = 3", "years = 1"))
assert len(full) == 1096 * 9 and len(stop) == 366 * 9 and full[: len(stop)] == stop
for sp in range(3):
    closing = float(stop[-6 + sp]["pending_dissolved_kg"])
    arrived = full[366 * 9 + 3 + sp]
    print(
        sp + 1,
        "Dec 31 pending kg",
        closing,
        stop[-6 + sp]["pending_attached_kg"],
        "Jan 1 accepted kg",
        float(arrived["surface_in"]) * float(arrived["area_ha"]),
    )
    assert closing > 0 and float(stop[-6 + sp]["pending_attached_kg"]) > 0

# Preserve the February history and replace only leap day's CLI storm.
leap = (runs / "p11.cli").read_text().splitlines()
record = leap[15 + 59].split()
assert record[:4] == ["29", "2", "2000", "18.7"]
record[3:7] = ["0.0"] * 4
leap[15 + 59] = " ".join(record)
(runs / "leap.cli").write_text("\n".join(leap) + "\n")
feb = run("leap", deck.replace("p11.cli", "leap.cli") + event(60, 82800, 3600, 72))
assert feb[: 59 * 9] == base[: 59 * 9]
assert float(feb[59 * 9 + 5]["pending_dissolved_kg"]) > 0
assert float(feb[60 * 9 + 5]["surface_in"]) > 0
