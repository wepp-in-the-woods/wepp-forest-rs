"""Run the scoped three-hill watershed from input decks into a fresh directory."""
from convert_run import stage_control
import argparse
from pathlib import Path
import shutil
import subprocess
from replay_p1 import PIN, FIXTURE


def fixture(forest, destination, slot3):
    destination.mkdir(parents=True)
    runs = destination/"runs"
    runs.mkdir()
    (destination/"output").mkdir()

    def extract(source, name):
        with (runs/name).open("wb") as stream:
            subprocess.run(["git", "-C", forest, "show", f"{PIN}:{source}"], stdout=stream, check=True)

    template = "tests/fixtures/hbp_three_hills_channel"
    for ext in ("run", "str", "chn", "imp", "man", "slp", "sol"):
        name = f"pw0.{ext}"
        extract(f"{template}/{name}", name)
    for name in ("wepp_ui.txt", "pmetpara.txt", "gwcoeff.txt", "snow.txt"):
        extract(f"{FIXTURE}/{name}", name)
    extract(f"{FIXTURE}/p1.cli", "pw0.cli")
    (runs/"chan.inp").write_text("3 600\n0\n1\n4\n")
    for hill, source in enumerate([1, 2, slot3], 1):
        name = f"p{hill}.run"
        extract(f"{FIXTURE}/{name}", name)
        deck = runs/name
        deck.write_text(deck.read_text().replace(".pass.dat", ".hbp"))
        for ext in ("man", "cli", "sol", "slp"):
            extract(f"{FIXTURE}/p{source}.{ext}", f"p{hill}.{ext}")
    return runs


def assemble(source, destination):
    destination.mkdir(parents=True)
    runs = destination/"runs"
    runs.mkdir()
    (destination/"output").mkdir()
    for name in ("chan.inp", "wepp_ui.txt", "pmetpara.txt", "gwcoeff.txt", "snow.txt"):
        shutil.copyfile(source/name, runs/name)
    for name in ("pw0.run", "p1.run", "p2.run", "p3.run"):
        shutil.copyfile(source/name, runs/name)
        lines = (source/name).read_text().splitlines()
        inputs = lines[-9:-2] if name == "pw0.run" else lines[-7:-3]
        for item in inputs:
            if Path(item).name != item:
                raise ValueError(f"expected local input filename, got {item!r}")
            shutil.copyfile(source/item, runs/item)
    return runs


def write_passes(binary, runs):
    lines = (runs/"pw0.run").read_text().splitlines()
    for hill in range(1, 4):
        deck = runs/f"p{hill}.run"
        path = (runs/lines[4+3*hill]).resolve()
        if path.parent != runs.parent.resolve()/"output" or deck.read_text().splitlines()[5] != lines[4+3*hill]:
            raise ValueError(f"unexpected pass destination for slot {hill}")
        with path.open("xb") as stream:
            subprocess.run([binary, "write-pass", stage_control(deck), str(hill)], stdout=stream, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, help="directory containing pw0.run and p1/p2/p3.run")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--case", choices=("baseline", "sediment"),
                        help="assemble this case from a pinned Forest Git checkout given as inputs")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=root, check=True)
    binary = root/"target/release/wepp-forest-rs"
    if args.case:
        runs = fixture(args.inputs, args.destination, 23 if args.case == "sediment" else 3)
    else:
        runs = assemble(args.inputs, args.destination)
    write_passes(binary, runs)
    subprocess.run([binary, "watershed", stage_control(runs/"pw0.run"), runs.parent/"routed"], check=True)


if __name__ == "__main__":
    main()
