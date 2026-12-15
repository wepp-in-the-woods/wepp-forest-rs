import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

root = Path(sys.argv[1]).resolve()
src = root / "canonical/runs"
probe = "--observe" in sys.argv
binary = (
    root / "probe-open"
    if probe
    else Path(os.environ.get("OPENWEPP", "/workdir/openWEPP"))
) / "target/release/openwepp-cli-hill"


def run(i):
    case = root / ("observed" if probe else "open") / str(i)
    out = case / "output"
    out.mkdir(parents=True, exist_ok=True)
    deck = case / "case.run.toml"
    deck.write_text(f'''schema = "openwepp-hillslope-runfile-v1"
run_name = "disturbed-{i}"
unit_system = "metric"
[inputs]
soil = "{src}/p{i}.sol"
management = "{src}/p{i}.man"
slope = "{src}/p{i}.slp"
climate = "{src}/p{i}.cli"
wepp_ui = true
pmetpara = "{src}/pmetpara.txt"
[outputs]
pass = "{out}/H{i}.hbp"
loss = "{out}/H{i}.loss.json"
pass_parquet = "{out}/H{i}.pass.parquet"
''')
    if probe:
        with deck.open("a") as stream:
            print(f'wat = "{out}/H{i}.wat.parquet"', file=stream)
    start = time.time()
    with (case / "log").open("wb") as f:
        result = subprocess.run(
            [
                binary,
                "--run-dir",
                src,
                "--run-file",
                deck,
                "--output-dir",
                out,
                "--policy",
                "compat",
                "--legacy-sidecar-discovery",
                "--direct-production-executor",
            ],
            cwd=case,
            stdout=f,
            stderr=subprocess.STDOUT,
            env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
            check=False,
        )
    print(i, result.returncode, round(time.time() - start, 1), flush=True)
    return result.returncode == 0


ids = [int(s) for s in sys.argv[2:] if s != "--observe"] or pd.read_csv(
    root / "cases.csv"
).representative.unique()
with ThreadPoolExecutor(10) as pool:
    results = list(pool.map(run, ids))
    if not all(results):
        raise RuntimeError("See openWEPP logs for failed hillslopes")
