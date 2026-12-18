"""Run from repository root with BIN and a fresh scratch directory. Requires PyArrow."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pyarrow.parquet as pq


def stage(root, case):
    for src in ("examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"):
        shutil.copytree(src, root / src, ignore=shutil.ignore_patterns("output"))
    deck = root / "examples/run-files"
    hill = deck / "p1.run.toml"
    channel = deck / "pw0.run.toml"
    climate = deck / "p1.cli"
    lines = climate.read_text().splitlines()
    if case == "daily":
        hill.write_text(hill.read_text().replace('"hourly"', '"daily"'))
        text = channel.read_text().split("[outputs.channel_sediment]")[0]
        for key in ("[inputs.channel_sediment]", "settling_factor =", "remobilization_share ="):
            text = text.replace(key, "#")
        channel.write_text(text)
    elif case != "ordinary":
        row = lines[15].split()
        row[3:7] = ["0"] * 4
        lines[15] = " ".join(row)
        climate.write_text("\n".join(lines) + "\n")
        if case == "breakpoint":
            # Same rectangle as t600. Keep the untimed channel climate.
            header = Path("tests/fixtures/climate/midnight.cli").read_text().splitlines()
            data = lines[:13] + header[13:15]
            data[1] = "1 1 0"
            for i, line in enumerate(lines[15:]):
                fields = line.split()
                data.append(" ".join(fields[:3] + ["0" if i else "2"] + fields[7:]))
                if not i:
                    data.extend([f"{600/3600} 0", f"{5280/3600} 80"])
            (deck / "bp.cli").write_text("\n".join(data) + "\n")
            hill.write_text(hill.read_text().replace("p1.cli", "bp.cli"))
        else:
            events = {"t0": [(0, 4680, 80)], "t600": [(600, 4680, 80)],
                      "edge": [(540, 120, 20)], "hour": [(3540, 120, 20)],
                      "same": [(60, 60, 10), (420, 60, 10)],
                      "two": [(60, 60, 10), (1620, 60, 10)],
                      "midnight": [(86280, 120, 20)]}
            with hill.open("a") as out:
                for start, seconds, depth in events[case]:
                    out.write(f"\n[[inputs.rain_events]]\nstart_day = 1\nstart_s = {start}\n"
                              f"duration_s = {seconds}\ndepth_mm = {depth}.0\n")
    return deck


def run(binary, root, case):
    deck = stage(root, case).relative_to(root)
    dest = deck / "output"
    start = time.monotonic()
    for args in (["hillslopes", dest, deck / "p1.run.toml"],
                 ["watershed", deck / "pw0.run.toml", dest]):
        subprocess.run([binary, *args], cwd=root, check=True, stdout=subprocess.DEVNULL)
    elapsed = time.monotonic() - start
    output = root / dest
    if case != "daily":
        with (output / "sediment_steps.csv").open() as f:
            peak = max(csv.DictReader(f), key=lambda r: float(r["mean_m3_s"]))
        print(case, round(elapsed, 3), peak, flush=True)
    for name in ("H.pass", "H.peak", "ebe_pw0"):
        file = output / "interchange" / (name + ".parquet")
        if file.exists():
            print(name, pq.read_table(file).slice(0, 1).to_pylist()[0])


if __name__ == "__main__":
    binary, scratch, *cases = sys.argv[1:]
    for case in cases or ["ordinary", "t0", "t600", "daily", "edge", "hour", "same",
                          "two", "midnight", "breakpoint"]:
        run(Path(binary).resolve(), Path(scratch) / case, case)
