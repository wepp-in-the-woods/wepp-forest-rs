"""Stage immutable inputs and compare complete production and instrumented daily output."""
import csv
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tools"))
import stage_hillslope as stage
import convert_run
from subhourly import cargo_binary, model_environment

work = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
assert mode in ("base", "probe")
binary = cargo_binary(work, work / "target", "wepp-forest-rs")
with (stage.ROOT / "inventory.csv").open() as f:
    inventory = list(csv.DictReader(f))
ids = [26, 488, 746, 1338, 1342, 1487, 1489, 1491, 1596, 1627]
def run(i):
    row = inventory[i - 1]
    assert row["ofes"] == "1" and row["balance"] == "hourly" and not row["wq_config"]
    folder = work / str(i)
    deck = stage.stage(row, folder) if mode == "base" else folder / "runs" / Path(row["run"]).name
    deck = convert_run.stage_control(deck)
    with (folder / (mode+".csv")).open("w") as out, (folder / (mode+".log")).open("w") as err:
        subprocess.run([binary, "run", deck.name],
                       cwd=deck.parent, env=model_environment(), stdout=out, stderr=err, check=True)
    if mode == "probe":
        subprocess.run(["cmp", folder/"base.csv", folder/"probe.csv"],check=True)
    print(i, row["run"], flush=True)

with ThreadPoolExecutor(6) as pool:
    list(pool.map(run, ids))
