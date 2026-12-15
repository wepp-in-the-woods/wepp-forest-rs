"""Time fresh Linux hillslope processes on verified, isolated archive copies."""
from convert_run import stage_control
import argparse
import calendar
import csv
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time

from stage_hillslope import ROOT, stage

CASES = {
    "grand": "cloud/ap/apochromatic-eelgrass/wepp/runs/p23.run",
    "leaburg": "cloud/md/mdobre-foursquare-fovea/wepp/runs/p1.run",
    "mckenzie": "forest/srivas42_claustrophobic_shortcut_p325/p325.run",
    "roads": "forest/roads-broad-charleston_cap/p1.run",
    "pullman": "cloud/fr/fractious-injustice/wepp/runs/p143.run",
    "rap": "cloud/mi/mipa-rap-20261103/wepp/runs/p1.run",
    "victoria": "cloud/eq/equestrian-bonheur/wepp/runs/p10.run",
    "p181": "hangman/hybrid/p181.run",
    "century": "watchlist/p1408/p1408.run",
    "long": "cloud/pl/plastic-bundling/wepp/runs/p1.run",
    "p49": "watchlist/p49/p49.run",
}
SUCCESS = b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"


def select_outputs(deck, mode, years):
    """Select just WAT or HBP on these continuous non-irrigated controls."""
    lines = deck.read_text().splitlines()
    name = "H" + deck.stem[1:]
    inputs = [deck.stem + ext for ext in (".man", ".slp", ".cli", ".sol")]
    if lines[:5] != ["m", "Yes", "1", "1", "Yes"] or lines[-7:] != inputs + ["0", years, "0"]:
        raise ValueError(f"Unexpected run control {deck}")
    if mode == "archive":
        return
    # Both parsers use the final input block. Keep the name of the HBP
    # file in the Rust control as it is included in the binary metadata.
    binary = mode == "pass"
    handoff = ["Yes", f"../output/{name}.hbp"] if binary else ["No"]
    water = ["No"] if binary else ["Yes", f"../output/{name}.wat.dat"]
    control = lines[:4] + handoff + lines[6:9] + water + ["No"] * 9 + lines[-7:]
    deck.write_text("\n".join(control) + "\n")


def validate(path, row, mode, rust):
    first, years, ofes = (int(row[k]) for k in ("first_year", "years", "ofes"))
    with path.open("rb") as f:
        if mode == "pass":
            if f.read(8) != b"WFPHBP01":
                raise ValueError(f"Missing binary HBP header in {path}")
            major, minor, endian, size = struct.unpack("<HHBI", f.read(9))
            f.seek(size)
            _, count, start, _, planes = struct.unpack("<IIIHH", f.read(16))
            f.seek(-16, 2)
            footer = struct.unpack("<II8s", f.read(16))
            # Native Forest adds source components on mixed events (2.1).
            if (major != 2 or minor not in (0, 1) or endian != 1
                    or (count, start, planes) != (years, first, ofes)
                    or footer != (366 * years, years, b"ENDHBP01")):
                raise ValueError(f"Unexpected HBP in {path}: {major}.{minor}, "
                                 f"{count} years from {start}, {planes} OFEs, {footer!r}")
            producer = "Rust" if rust else "Forest"
            print(f"{producer} {row['run']} HBP {major}.{minor}", file=sys.stderr)
        else:
            expected = ofes * sum(365 + calendar.isleap(y) for y in range(first, first + years))
            rows = sum(1 for _ in f) - 1 if rust else sum(line.lstrip()[:1].isdigit() for line in f)
            if rows != expected:
                raise ValueError(f"Expected {expected} daily records in {path}, got {rows}")


def measure(folder, row, mode, model, binary):
    deck = stage(row, folder)
    select_outputs(deck, mode, row["years"])
    rust = model == "rust"
    hill = deck.stem[1:]
    out = folder / "output"
    log = folder / "log"
    if mode == "pass":
        product = out / f"H{hill}.hbp"
        args = ["write-pass", deck.name, hill]
    else:
        product = out / ("daily.csv" if rust else f"H{hill}.wat.dat")
        args = ["run", deck.name]
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    env.update(LC_ALL="C", OMP_NUM_THREADS="1")
    stats = folder / "time"
    cmd = ["/usr/bin/time", "-o", stats, "-f", "%M %U %S", binary]
    if rust:
        args[1] = stage_control(deck)
        cmd.extend(args)
    console = product if rust else folder / "console"
    with deck.open("rb") as control, log.open("wb") as messages, console.open("wb") as stdout:
        start = time.perf_counter_ns()
        result = subprocess.run(cmd, cwd=deck.parent, stdin=control, stdout=stdout,
                                stderr=messages, env=env)
        elapsed = (time.perf_counter_ns() - start) / 1e9
    if result.returncode or (not rust and SUCCESS not in console.read_bytes()):
        raise RuntimeError(f"{row['run']} {mode} {model} exit {result.returncode}: "
                           f"{log.read_text(errors='replace')[-600:]}")
    rss, user, system = stats.read_text().split()
    validate(product, row, mode, rust)
    return [f"{elapsed:.6f}", rss, user, system, sum(p.stat().st_size for p in out.iterdir())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["water", "pass", "archive"])
    parser.add_argument("forest", type=Path, help="wepp_hill (HBP-capable build for pass)")
    parser.add_argument("--rust", type=Path, default=ROOT.parents[1] / "target/release/wepp-forest-rs")
    parser.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    args = parser.parse_args()
    if args.repeat < 1 or args.warmups < 0:
        parser.error("need at least one repeat and nonnegative warmups")
    with (ROOT / "inventory.csv").open() as stream:
        inventory = {r["run"]: r for r in csv.DictReader(stream)}
    binaries = {"rust": args.rust.resolve(strict=True), "forest": args.forest.resolve(strict=True)}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("mode case years ofes balance trial order model wall_s peak_kib user_s sys_s output_bytes".split())
    for case in args.cases:
        row = inventory[CASES[case]]
        if row["wq_config"]:
            raise ValueError("Expected a chemistry-off deck")
        for trial in range(1 - args.warmups, args.repeat + 1):
            models = ["rust", "forest"] if args.mode != "archive" else ["forest"]
            if (trial + list(CASES).index(case)) % 2:
                models.reverse()
            for order, model in enumerate(models, 1):
                with tempfile.TemporaryDirectory() as base:
                    sample = measure(Path(base) / "case", row, args.mode, model, binaries[model])
                writer.writerow([args.mode, case, row["years"], row["ofes"], row["balance"],
                                 trial, order, model, *sample])
                sys.stdout.flush()


if __name__ == "__main__":
    main()
