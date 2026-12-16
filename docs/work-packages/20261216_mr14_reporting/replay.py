"""Generate stopped and continuous versions of the Grand Lake calendar control."""

import argparse
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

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
    for y, j in [(1, 59), (1, 60), (1, 366), (2, 1), (2, 365), (3, 1)]:
        if y <= years:
            name = f"trace-{y}-{j}.csv"
            save(name, "run", hill, "--trace", str(y), str(j))
            assert (folder / name).read_bytes() == (folder / "daily.csv").read_bytes()

    save("direct.hbp", "write-pass", hill, "1")
    save("batch.txt", "hillslopes", out, "--write-pass", "1", hill)
    if (folder / "direct.hbp").read_bytes() != (out / "H1.hbp").read_bytes():
        raise ValueError("direct and batch HBP differ")
    save("inlet.csv", "pass-boundary", deck)
    save("peak.txt", "watershed", deck, folder / "peak", "--threads", "1")
    quiet = folder / "quiet.toml"
    quiet.write_text(deck.read_text().split("[outputs.channel_sediment]")[0])
    save("quiet.txt", "watershed", quiet, folder / "quiet", "--threads", "1")
    if years == 2:
        # Keep the hill pass fixed. Freeze only the channel plane on the last date.
        weather = (folder / "p1.cli").read_text().splitlines()
        weather[-1] = "31 12 2021 3 3 0.5 1 -5 -5 0 0 0 -5"
        (folder / "frozen.cli").write_text("\n".join(weather) + "\n")
        cold = folder / "frozen.toml"
        cold.write_text(quiet.read_text().replace("p1.cli", "frozen.cli").replace('"parquet"', '"text"'))
        save("cold.txt", "watershed", cold, folder.parent / "cold-text", "--threads", "1")
        save("cold-pq.txt", "watershed", cold, folder.parent / "cold-pq", "--threads", "1", "--parquet")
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
