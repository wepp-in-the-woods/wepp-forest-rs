"""Separate layer arithmetic from wave closure on the worst development week."""

import csv
import math
import subprocess
import sys
from pathlib import Path

from bench import execute
from build import change


def main():
    work = Path(sys.argv[1]).resolve()
    # A separate copy retains all frozen clock, forcing and wave choices.
    dest = work / "precision-src"
    dest.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            "beda8975",
            "src",
            "Cargo.lock",
            "Cargo.toml",
            "third_party",
            "docs",
            "examples",
            "tests",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        subprocess.run(["tar", "-xC", dest], stdin=proc.stdout, check=True)
        assert proc.wait() == 0
    src = dest / "src/continuous"
    change(
        src / "mod.rs",
        "deep += column.percolate(supply + lateral_in[h] / area)?;",
        """
        let initial=audit::soil(column);
        let application=supply+lateral_in[h]/area;
        let drainage=column.percolate(application)?;
        deep+=drainage;
        let percolated=audit::soil(column);
    """,
    )
    change(
        src / "mod.rs",
        "lateral_out[h] = lat * area;",
        """
        if d.year==11 && (66..=72).contains(&julian) {
            eprintln!("LAYER {} {} {} {} {} {} {} {} {} {} {} {}",
              julian,index+1,h+1,area,initial,f64::from(application),f64::from(drainage),
              percolated,f64::from(lat),f64::from(overflow),f64::from(drained),audit::soil(column));
        }
        lateral_out[h] = lat * area;""",
    )
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", dest / "target"],
        cwd=dest,
        check=True,
    )
    (work / "precision").symlink_to(dest / "target/release/wepp-forest-rs")
    run = work / "week"
    assert execute(work, run, 1641, "precision", daily=True)[-1]
    assert (run / "out").read_bytes() == (
        work / "controls/1641/1/mesh/out"
    ).read_bytes()
    totals = {}
    for line in (run / "log").read_text().splitlines():
        if line.startswith("LAYER "):
            j, i, h, area, before, entry, deep, mid, lat, overflow, tile, after = map(
                float, line.split()[1:]
            )
            error = math.fsum([before, entry, -deep, -mid]) * area
            drain = math.fsum([mid, -lat, -overflow, -tile, -after]) * area
            totals.setdefault((int(j), int(i)), []).append(
                [h, error, drain, entry * area, deep * area]
            )
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        [
            "day",
            "ofe",
            "percolation_residual_m3",
            "drain_residual_m3",
            "supply_m3",
            "deep_m3",
        ]
    )
    assert len(totals) == 21
    for key, records in totals.items():
        assert [r[0] for r in records] == list(range(1, 24))
        w.writerow([*key, *map(math.fsum, list(zip(*records))[1:])])


if __name__ == "__main__":
    main()
