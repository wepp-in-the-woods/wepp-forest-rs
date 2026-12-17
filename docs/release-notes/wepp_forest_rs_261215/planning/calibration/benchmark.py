"""Check the two timed runs on the 1,349-hill network and record their timings."""

import csv
import hashlib
import math
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROGRAMS = {
    "beta": "9ff0f7b24adc62894299a27f892680a4d26b8e45ef8010f01f91461393626dab",
    "beta_hill": "cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda",
    "rust": "d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6",
}
PASS_HASH = "7135abadb5af84a81acb81663df13f70589d3afe412d03864fe78e19f31352dc"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_inputs(root, binaries):
    for name, expected in PROGRAMS.items():
        assert digest(binaries / name) == expected
    native = root / "regen"
    rust = root / "common"
    for control in (rust / "runs").iterdir():
        if control.is_file():
            assert control.read_bytes() == (native / "runs" / control.name).read_bytes()
    assert (native / "runs/chan.inp").read_text().split() == [
        "1",
        "600",
        "0",
        "2",
        "1909",
        "1450",
    ]
    passes = sorted((native / "output").glob("H*.hbp"))
    assert {p.stem for p in passes} == {f"H{i}" for i in range(1, 1350)}
    manifest = hashlib.sha256()
    for p in passes:
        assert (rust / "output" / p.name).samefile(p)
        with p.open("rb") as stream:
            assert stream.read(12) == b"WFPHBP01\x02\x00\x01\x00"
        manifest.update(f"{digest(p)}  output/{p.name}\n".encode("ascii"))
    assert manifest.hexdigest() == PASS_HASH


def records(path, program):
    with path.open() as stream:
        if program == "beta":
            for _ in range(8):
                next(stream)
            for line in stream:
                if line.strip():
                    d, m, y, _, vol, peak, sediment, _, _, _, reach = line.split()
                    yield (
                        date(1989 + int(y), int(m), int(d)),
                        int(reach),
                        vol,
                        peak,
                        sediment,
                    )
        else:
            for r in csv.DictReader(stream):
                day = date(int(r["year"]), 1, 1) + timedelta(days=int(r["day"]) - 1)
                yield (
                    day,
                    int(r["element"]),
                    r["volume_m3"],
                    r["peak_m3_s"],
                    r["outlet_sediment_kg"],
                )


def check_run(folder, program, output):
    path = folder / output
    if program == "beta":
        assert (
            "WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY"
            in (folder / "route.log").read_text()
        )
    start = date(1990, 1, 1)
    length = (date(2011, 1, 1) - start).days
    todo = {
        (start + timedelta(days=i), reach)
        for i in range(length)
        for reach in (1450, 1909)
    }
    for day, reach, *values in records(path, program):
        todo.remove((day, reach))
        assert all(math.isfinite(float(v)) and float(v) >= 0 for v in values)
    assert not todo
    lines = (folder / "time.log").read_text().splitlines()

    def field(label):
        (value,) = [s.rsplit(": ", 1)[1] for s in lines if s.strip().startswith(label)]
        return value

    assert field("Exit status") == "0"
    elapsed = field("Elapsed (wall clock)")
    seconds = sum(float(v) * 60**i for i, v in enumerate(reversed(elapsed.split(":"))))
    return {
        "program": program,
        "binary_sha256": PROGRAMS[program],
        "wall_seconds": f"{seconds:.2f}",
        "peak_rss_KiB": int(field("Maximum resident set size")),
        "user_seconds": field("User time"),
        "system_seconds": field("System time"),
        "days_per_reach": length,
        "reaches": 2,
        "output_sha256": digest(path),
    }


if __name__ == "__main__":
    root, binaries = map(Path, sys.argv[1:])
    check_inputs(root, binaries)
    rows = [
        check_run(root / "regen", "beta", "output/ebe_pw0.txt"),
        check_run(root / "common", "rust", "routed/water_events.csv"),
    ]
    with (HERE / "timing.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
