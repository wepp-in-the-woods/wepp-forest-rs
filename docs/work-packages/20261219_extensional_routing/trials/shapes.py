"""Stage one balanced and one chain watershed with identical local storm forcing."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import watershed_scale


def stage(project, reaches, binary):
    def write_passes(runs, hills):
        fixture = ROOT / "examples/run-files"
        shutil.copyfile(fixture / "p1.cli", runs / "p1.cli")
        control = (fixture / "p1.run.toml").read_text().replace("../delicate-game/", "")
        names = []
        for hill in range(1, hills + 1):
            name = f"p{hill}.run.toml"
            text = control.replace("hillslope_id = 1", f"hillslope_id = {hill}")
            (runs / name).write_text(text.replace("H1.hbp", f"H{hill}.hbp"))
            names.append(name)
        subprocess.run([binary, "hillslopes", "../output", *names, "--threads", "4"],
                       cwd=runs, check=True)

    hills = 2 * reaches
    # Reuse the scale fixture's geometry, soils and management with actual
    # hourly passes from the 80 mm storm in place of its cloned daily passes.
    with patch.object(watershed_scale, "passes", write_passes):
        watershed_scale.stage(project, hills)
    runs = project / "runs"
    control = next(runs.glob("pw0.run.*.toml")).read_text()
    (runs / "balanced.toml").write_text(control)
    structure = (runs / "pw0.str").read_text().splitlines()
    for i in range(1, reaches + 1):
        fields = structure[i].split()
        fields[4:7] = [str(hills + i - 1 if i > 1 else 0), "0", "0"]
        structure[i] = " ".join(fields)
    (runs / "chain.str").write_text("\n".join(structure) + "\n")
    (runs / "chain.toml").write_text(control.replace("pw0.str", "chain.str"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="new scratch directory")
    parser.add_argument("reaches", type=int, choices=[3, 31, 127])
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    stage(args.project.resolve(), args.reaches, args.binary.resolve())
