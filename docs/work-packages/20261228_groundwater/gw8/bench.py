"""Manual GW8 whole-history qualification. Run alone after generating and checking all passes."""

import csv
import hashlib
import statistics
import subprocess
import sys
from pathlib import Path

GW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GW / "gw01"))
from prepare import deck, roots, sha

BASE = "56d7979f8546c42976868e2df1cb5c4f2998ca6e9c92421ad0595c8259837180"


def fingerprint(folder):
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            h.update(
                p.relative_to(folder).as_posix().encode()
                + b"\0"
                + bytes.fromhex(sha(p))
            )
    return h.hexdigest()


def launch(binary, control, target, cpus="16-25"):
    target.mkdir()
    with (target / "stderr").open("w") as err:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                target / "time",
                "taskset",
                "-c",
                cpus,
                binary,
                "watershed",
                control,
                target / "output",
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ],
            stderr=err,
            check=True,
        )
    return (target / "time").read_text().strip().split(",")


def measure(case, root, old, baseline, candidate):
    directory = root / case
    verified = list(
        csv.DictReader((directory / "verified.csv").read_text().splitlines())
    )
    legacy = old / "runs" / deck(case)
    new = directory / "runs/pw0.run.toml"
    assert sha(baseline) == BASE
    bench = directory / "bench"
    bench.mkdir()
    names = "deck path repeat role binary_sha256 control_sha256 wall_s user_s system_s peak_kib pass_bytes output_bytes output_sha256"
    with (bench / "samples.csv").open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(names.split())
        for name, path in [("legacy", legacy), ("recharge", new)]:
            ratios = []
            identities = {}
            for n in range(1, 7):
                wall = {}
                pair = [("baseline", baseline, legacy), ("candidate", candidate, path)]
                for role, binary, control in pair if n % 2 else reversed(pair):
                    target = bench / f"{name}-{role}-{n}"
                    elapsed = launch(binary, control, target)
                    out = target / "output"
                    identity = fingerprint(out)
                    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
                    pass_bytes = sum(
                        int(r["new_bytes" if control == new else "old_bytes"])
                        for r in verified
                    )
                    writer.writerow(
                        [
                            case,
                            name,
                            n,
                            role,
                            sha(binary),
                            sha(control),
                            *elapsed,
                            pass_bytes,
                            size,
                            identity,
                        ]
                    )
                    f.flush()
                    print(case, name, n, role, elapsed, flush=True)
                    assert identity == identities.setdefault(role, identity), (
                        case,
                        name,
                        role,
                    )
                    wall[role] = float(elapsed[0])
                if name == "legacy":
                    assert identities["baseline"] == identities["candidate"], case
                if n > 1:
                    ratios.append(wall["candidate"] / wall["baseline"])
            print(
                case, name, ratios, statistics.median(ratios), max(ratios), flush=True
            )
            if statistics.median(ratios) > 1.05:
                raise RuntimeError(f"{case} {name} above 5% ceiling")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    a, b, root, baseline, candidate = map(Path, sys.argv[1:6])
    for case in sys.argv[6:]:
        measure(case, root, roots(a, b)[case], baseline, candidate)
