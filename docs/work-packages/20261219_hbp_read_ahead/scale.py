"""Manual three-year HBP 2.2 decks. Supply a new directory on a local volume."""
import argparse
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import watershed_scale
from convert_run import render


def seeds(runs, binary):
    """Eight production writer outputs, including two consecutive wet dates."""
    climate = (ROOT / "examples/delicate-game/p1.cli").read_text().splitlines()
    control = (ROOT / "examples/delicate-game/p1.run.toml").read_text()
    for zone in range(8):
        rows = climate.copy()
        for i in range(15, len(rows)):
            fields = rows[i].split()
            day, month, year = map(int, fields[:3])
            if year == 3 and month == 7 and day in (7, 8, 15 + zone):
                fields[3:9] = [str(80 + 3 * zone), "1.30", f"{0.1 + 0.08 * zone:.2f}",
                               "3.10", "25.0", "12.0"]
                rows[i] = " ".join(fields)
        name = f"zone{zone}"
        (runs / f"{name}.cli").write_text("\n".join(rows) + "\n")
        deck = runs / f"{name}.run.toml"
        deck.write_text(control.replace("p1.cli", f"{name}.cli"))
        data = subprocess.check_output([binary, "write-pass", deck])
        assert data[:12] == b"WFPHBP01\x02\0\x02\0"
        (runs / f"{name}.hbp").write_bytes(data)
    (runs / "p1.cli").write_bytes((runs / "zone0.cli").read_bytes())
    (runs / "p1.run.toml").write_text(control)


def stage(project, hills, binary):
    channels = hills * 2 // 5
    # Reuse the standard channel geometry, management and soil fixture.
    with patch.object(watershed_scale, "passes", lambda *_: None), \
            patch.object(watershed_scale, "stage_control", return_value="Staged geometry"):
        watershed_scale.stage(project, 2 * channels)
    runs = project / "runs"
    seeds(runs, binary)
    (runs / "chan.inp").write_text(f"1 600\n0\n1\n{hills + channels}\n")
    with (runs / "pw0.str").open("w") as stream:
        print("99.1", file=stream)
        for i in range(channels, 0, -1):
            left, right = (hills + channels + 1 - k if k <= channels else 0
                           for k in (2 * i, 2 * i + 1))
            top = 2 * channels + channels + 1 - i if left == 0 else 0
            print(2, 2 * i - 1, 2 * i, top, left, right, 0, 0, 0, 0, file=stream)
    with (runs / "pw0.run").open("w") as stream:
        print(f"M\nYes\n1\n2\n{hills}", file=stream)
        for hill in range(1, hills + 1):
            print(f"M\nY\n../output/H{hill}.hbp", file=stream)
        print("pw0.str\npw0.chn\npw0.imp\npw0.man\npw0.slp\np1.cli\npw0.sol\n0\n3", file=stream)
    (runs / "pw0.run.toml").write_text(render(runs / "pw0.run", text_output=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("hills", type=int, choices=(1000, 5000, 50000))
    parser.add_argument("--binary", type=Path, default=ROOT / "target/release/wepp-forest-rs")
    args = parser.parse_args()
    stage(args.project.resolve(), args.hills, args.binary.resolve())
