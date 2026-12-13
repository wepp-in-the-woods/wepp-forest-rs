"""Check the current Rust daily output against the pinned local input inventory."""
import argparse
import calendar
import csv
from hashlib import sha256
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from replay_local import CASES, COMMON_SUPPORT


def verify(path, start, years, ofes):
    count = 0
    with path.open() as stream:
        rows = csv.DictReader(stream)
        for year in range(1, years + 1):
            for day in range(1, 366 + calendar.isleap(start + year - 1)):
                for ofe in range(1, ofes + 1):
                    row = next(rows, None)
                    if row is None or (ofe, year, day) != tuple(
                        int(row[k]) for k in ("ofe", "simulation_year", "julian_day")
                    ) or not all(math.isfinite(float(v)) for v in row.values()):
                        raise ValueError(f"{path} invalid at {ofe=} {year=} {day=}")
                    count += 1
        if next(rows, None) is not None:
            raise ValueError(f"{path} extra rows")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("/wc1/runs"))
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    with (dest / "archive.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("project hill start years ofes sol man ksflag ofe_days status".split())
        for project, hill, start, years, ofes, extras, digest in CASES:
            key = [project, hill, start, years, ofes]
            source = args.archive / project[:2] / project / "wepp/runs"
            if not source.is_dir():
                writer.writerow(key + ["", "", "", "", "missing runs directory"])
                continue
            names = [f"p{hill}.{ext}" for ext in ("run", "cli", "man", "slp", "sol")]
            try:
                files = {n: (source/n).read_bytes() for n in sorted(names + COMMON_SUPPORT + extras)}
            except FileNotFoundError as exc:
                writer.writerow(key + ["", "", "", "", f"missing {Path(exc.filename).name}"])
                continue
            manifest = "".join(f"{sha256(data).hexdigest()}  {n}\n" for n, data in files.items())
            if sha256(manifest.encode()).hexdigest() != digest:
                raise ValueError(f"{project} inputs differ from {digest}")
            work = dest / project
            work.mkdir()
            for name, data in files.items():
                (work/name).write_bytes(data)
            key.extend(files[f"p{hill}.{ext}"].split()[0].decode() for ext in ("sol", "man"))
            soil = [line.partition(b"#")[0].strip() for line in files[f"p{hill}.sol"].splitlines()]
            n, ksflag = [line for line in soil if line][2].split()
            if int(n) != ofes:
                raise ValueError(f"{project} inconsistent soil layout")
            key.append(int(ksflag))
            daily = work / "daily.csv"
            with daily.open("wb") as output:
                result = subprocess.run([ROOT / "target/release/wepp-forest-rs", "run", names[0]],
                                        cwd=work, env=env, stdout=output, stderr=subprocess.PIPE)
            if result.returncode:
                writer.writerow(key + ["", result.stderr.decode().strip()])
            else:
                writer.writerow(key + [verify(daily, start, years, ofes), "complete"])
            out.flush()


if __name__ == "__main__":
    main()
