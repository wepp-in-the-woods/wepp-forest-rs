"""Generate a frozen list, then check the ordinary and instrumented release builds."""

import csv
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases import MODEL, deck, matrix, weather, write


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    return {name: sha(body.encode()) for name, body in sorted(files.items())}


def tables(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def launch(root, programs, workers):
    cases = list(matrix())
    assert len(cases) == len(dict(cases))
    source = {k: weather(k) for k in ("C1", "C2", "C3", "C4", "C5", "C6")}
    meta = {name: manifest(deck(**opts)) for name, opts in cases}
    jobs = [(f"{name}-{key}", name, key) for name, _ in cases for key in source]
    plan = dict(
        model=MODEL, weather=manifest(source), profiles=meta, cases=[j[0] for j in jobs]
    )
    root.mkdir(parents=True)
    (root / "manifest.json").write_text(
        json.dumps(plan, indent=1, sort_keys=True) + "\n"
    )
    for name, opts in cases:
        write(root / "profiles" / name, deck(**opts))
    write(root / "weather", source)

    def test(job):
        id, name, key = job
        p = root / id
        p.mkdir()
        files = {f.name: f.read_text() for f in (root / "profiles" / name).iterdir()}
        assert manifest(files) == meta[name]
        write(p, dict(files, **{"p.cli": source[key]}))
        result = {"case": id}
        for label, exe in programs.items():
            with (p / (label + ".log")).open("w") as log:
                r = subprocess.run(
                    [
                        "/usr/bin/time",
                        "-o",
                        label + ".time",
                        "-f",
                        "%e %U %S %M",
                        exe,
                        "hillslopes",
                        label,
                        "run.toml",
                        "--threads",
                        "1",
                    ],
                    cwd=p,
                    stdout=log,
                    stderr=log,
                    check=False,
                )
            if r.returncode:
                print(
                    "ERROR",
                    id,
                    label,
                    (p / (label + ".log")).read_text()[-200:],
                    flush=True,
                )
                return None
            files = {
                str(f.relative_to(p / label)): sha(f.read_bytes())
                for f in (p / label).rglob("*")
                if f.is_file()
            }
            if label == "stock":
                assert len(files) == 10
                result.update(files)
            else:
                assert files == {k: v for k, v in result.items() if k != "case"}, id
        return result

    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(test, jobs))
    tables(root / "hashes.csv", [r for r in results if r])
    print(len(jobs), sum(r is not None for r in results))
    assert all(results)


if __name__ == "__main__":
    launch(
        Path(sys.argv[1]),
        dict(stock=Path(sys.argv[2]).resolve(), probe=Path(sys.argv[3]).resolve()),
        int(sys.argv[4]),
    )
