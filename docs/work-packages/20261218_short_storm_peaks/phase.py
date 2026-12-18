"""Manual 20 mm, 120 s onset sweep. Run from the repository root."""
from pathlib import Path
import csv
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261218_hydrograph_routing"))
from replay import stage


def run(root, start):
    folder = root / str(start)
    deck = stage(folder, "edge")
    hill = deck / "p1.run.toml"
    hill.write_text(hill.read_text().replace("start_s = 540", f"start_s = {start}"))
    channel = deck / "pw0.run.toml"
    # Keep the daily budgets. Omit millions of optional outlet step records.
    channel.write_text("".join(line for line in channel.read_text().splitlines(True)
                               if not line.startswith("steps =")))
    dest = folder / "results"
    with channel.open("a") as runfile:
        runfile.write('\n[short_storm]\nseconds = 10\noutput = "../../results"\n')
    subprocess.run([sys.executable, "-B", "tools/short_storm.py", channel, hill], check=True)
    with (dest / "comparison.csv").open() as stream:
        row = next(csv.DictReader(stream))
    return [start, *[row[field] for step in (600, 10)
                     for field in (f"peak_m3_s_{step}s", f"peak_s_{step}s",
                                   f"volume_m3_{step}s", f"sediment_kg_{step}s")]]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir()
    with (root / "phase.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["start_s", *[f"{name}_{step}s" for step in (600, 10)
                                       for name in ("peak_m3_s", "peak_s", "volume_m3", "sediment_kg")]])
        for start in range(0, 600, 60):
            writer.writerow(run(root, start))
