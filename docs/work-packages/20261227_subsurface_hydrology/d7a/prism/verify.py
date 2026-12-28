"""Replay CLIGEN from a clean archive, check diagnostics and publish portable sets."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
import pandas as pd
from prepare import CAL, digest
from h4 import same


def reproduce(job):
    cligen, case, name = job
    folder = case / "build" / name
    test = case / "repeat" / name
    test.mkdir(parents=True, exist_ok=True)
    for key in ["station.par", "inp.yaml", "daily.prn.parquet"]:
        if not (test / key).exists():
            shutil.copyfile(folder / key, test / key)
        assert digest(test / key) == digest(folder / key)
    log = folder / "cligen.log"
    if not (test / "climate.cli.parquet").exists():
        with (test / "cligen.log").open("wb") as out:
            subprocess.run(
                [cligen, "run", "inp.yaml"],
                cwd=test,
                check=True,
                stdout=out,
                stderr=subprocess.STDOUT,
            )
    assert (test / "cligen.log").read_bytes() == log.read_bytes()
    for key in ["climate.cli", "climate.cli.parquet"]:
        assert digest(test / key) == digest(folder / key), (test, key)
    assert digest(test / "climate.cli.parquet") == digest(
        case / "climate" / f"{name}.cli.parquet"
    )
    return log.read_text().splitlines()


def publish(root, exe, dest):
    cases = [root, root / "h4"]
    names = ["pw0"] + [f"p{i}" for i in range(1, 602)]
    with ThreadPoolExecutor(3) as pool:
        logs = list(pool.map(reproduce, [(exe, c, n) for c in cases for n in names]))
    for name in names:
        same(*(case / "climate" / f"{name}.cli.parquet" for case in cases))
    issues = {}
    for log in logs:
        for line in log:
            key = re.fullmatch(
                r"\*\*\* ERROR \*\*\* Could not produce desired level of quality in parameter (\d+) random deviates \(year (\d+)\)\.",
                line,
            )
            assert key, line
            token = " ".join(key.groups())
            issues[token] = issues.get(token, 0) + 1
    summary = {
        "diagnostics_by_parameter_and_year": issues,
        "executables": {"clean_cligen": digest(exe)},
        "same_logs": all(l == logs[0] for l in logs),
        "files": len(logs),
    }
    dest.mkdir(parents=True, exist_ok=True)
    for label, case in zip(["linear-vpd-diagnostic", "h4"], cases, strict=True):
        f = case / "manifest.csv"
        rows = pd.read_csv(f)
        assert len(rows) == 602 and rows.days.eq(len(CAL)).all()
        home = dest / label
        home.mkdir(exist_ok=True)
        zip_path = dest / f"blackwood-1981-2025-{label}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as z:
            for r in rows.itertuples():
                target = home / r.file
                if not target.exists():
                    shutil.copyfile(case / "climate" / r.file, target)
                assert digest(target) == r.sha256
                z.writestr(zipfile.ZipInfo(r.file), target.read_bytes())
            z.writestr(zipfile.ZipInfo("manifest.csv"), f.read_bytes())
        with zipfile.ZipFile(zip_path) as z:
            assert z.testzip() is None
        shutil.copyfile(f, home / "manifest.csv")
        summary[label] = dict(
            sha256=digest(zip_path),
            bytes=zip_path.stat().st_size,
            rows=int(rows.days.sum()),
            caps=int(rows.duration_caps.sum()),
        )
    (root / "verified.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary, flush=True)


if __name__ == "__main__":
    publish(*(Path(x).resolve() for x in sys.argv[1:]))
