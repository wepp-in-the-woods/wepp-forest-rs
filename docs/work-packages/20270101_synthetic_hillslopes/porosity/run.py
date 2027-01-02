"""Generate each frozen pilot deck and replay it twice per porosity setting."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

pilot = Path(__file__).resolve().parents[1] / "i0"
sys.path.insert(0, str(pilot))
from cases import deck, matrix, weather, write
from pilot import manifest, sha, tables

root = Path(sys.argv[1]).resolve()
spec = json.loads((pilot / "manifest.json").read_text())
profiles = dict(matrix())


def job(pair):
    case, mode = pair
    name, k = case.rsplit("-", 1)
    inputs = deck(**profiles[name])
    assert manifest(inputs) == spec["profiles"][name]
    inputs["p.cli"] = weather(k)
    assert sha(inputs["p.cli"].encode()) == spec["weather"][k]
    if mode == "legacy":
        inputs["run.toml"] = "rock_fragment_porosity = false\n" + inputs["run.toml"]
    p = root / "cases" / mode / case
    write(p, inputs)
    hashes = {}
    for exe in ("model", "trace"):
        with (p / (exe + ".log")).open("w") as log:
            result = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "%e %U %S %M",
                    "-o",
                    exe + ".time",
                    root / exe,
                    "hillslopes",
                    exe,
                    "run.toml",
                    "--threads",
                    "1",
                ],
                cwd=p,
                check=False,
                stdout=log,
                stderr=log,
            )
        if result.returncode:
            print(
                "FAIL",
                case,
                mode,
                exe,
                (p / (exe + ".log")).read_text()[-450:],
                flush=True,
            )
            return None
        hashes[exe] = {
            str(f.relative_to(p / exe)): sha(f.read_bytes())
            for f in (p / exe).rglob("*")
            if f.is_file()
        }
    assert len(hashes["model"]) == 10 and hashes["model"] == hashes["trace"], pair
    return dict(case=case, mode=mode, **hashes["model"])


with ThreadPoolExecutor(int(sys.argv[2])) as pool:
    results = list(
        pool.map(
            job,
            [
                (case, mode)
                for case in spec["cases"]
                for mode in ("legacy", "corrected")
            ],
        )
    )
tables(root / "hashes.csv", [r for r in results if r])
print(len(results), sum(r is not None for r in results))
assert all(results)
