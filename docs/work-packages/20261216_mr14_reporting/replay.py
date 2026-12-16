"""Generate stopped and continuous versions of the Grand Lake calendar control."""

import argparse
import datetime as dt
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261216_mr10_mr12_channel"))
from grand_lake import stage


def calendar(folder, years):
    folder.mkdir()
    stage(folder, "midnight")
    cli = folder / "p1.cli"
    rows = cli.read_text().splitlines()[:15]
    rows[4] = rows[4].replace("30 1 1", f"30 2020 {years}")
    day = dt.date(2020, 1, 1)
    while day.year < 2020 + years:
        rows.append(f"{day.day} {day.month} {day.year} 0 0 0 0 11 1 180 2 170 -2")
        day += dt.timedelta(days=1)
    cli.write_text("\n".join(rows) + "\n")
    hill, deck = folder / "p1.run.toml", folder / "pw0.run.toml"
    for path in (hill, deck):
        path.write_text(path.read_text().replace("years = 1", f"years = {years}"))
    # The first added storm ends at midnight. The second has 40 mm still due.
    with hill.open("a") as stream:
        for index, duration in [(366, 1800), (731, 3600)]:
            stream.write(f"\n[[inputs.rain_events]]\nstart_day = {index}\nstart_s = 84600\n"
                         f"duration_s = {duration}\ndepth_mm = 80\n")
    return hill, deck


def run(binary, folder, years):
    hill, deck = calendar(folder, years)
    out = folder / "output"
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}

    def save(name, *args):
        with (folder / name).open("wb") as output, (folder / (name + ".log")).open("wb") as log:
            subprocess.run([binary, *args], env=env, stdout=output, stderr=log, check=True)

    for view in ("daily", "element", "outlet", "boundary"):
        save(view + ".csv", "run", hill, "--output", view)
    save("trace.csv", "run", hill, "--trace", "2", "365")
    save("direct.hbp", "write-pass", hill, "1")
    save("batch.txt", "hillslopes", out, "--write-pass", "1", hill)
    if (folder / "direct.hbp").read_bytes() != (out / "H1.hbp").read_bytes():
        raise ValueError("direct and batch HBP differ")
    save("inlet.csv", "pass-boundary", deck)
    save("peak.txt", "watershed", deck, folder / "peak", "--threads", "1")
    if years == 3:
        (folder / "steps.inp").write_text("3 600\n0\n1\n2\n")
        steps = folder / "steps.run.toml"
        steps.write_text(deck.read_text().replace("chan.inp", "steps.inp"))
        save("steps.txt", "watershed", steps, folder / "steps", "--threads", "1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    args = parser.parse_args()
    args.output.mkdir()
    for label, years in [("stop", 2), ("full", 3)]:
        run(args.binary.resolve(), args.output.resolve() / label, years)
