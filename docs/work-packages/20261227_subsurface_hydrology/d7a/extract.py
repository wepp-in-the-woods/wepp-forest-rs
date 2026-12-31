"""Replay the frozen N5 budget checks on new histories, in scratch."""

from pathlib import Path
import sys
import subprocess
from cases import N5, case_path, CASES


def extract(root, label):
    case = case_path(root, label)
    if (
        len(list((case / "output").glob("*.hbp"))) == 601
        and not (case / "land.parquet").exists()
    ):
        subprocess.run([sys.executable, "-B", N5 / "hills.py", "4", case], check=True)
    err = case / "route.err"
    if (
        (case / "land.parquet").exists()
        and (case / "out/sediment_budget.csv").exists()
        and err.is_file()
        and any(line.startswith("cost ") for line in err.read_text().splitlines())
        and not (case / "summary.json").exists()
    ):
        subprocess.run([sys.executable, "-B", N5 / "account.py", case], check=True)
    return (case / "summary.json").exists()


if __name__ == "__main__":
    for label in sys.argv[2:] or CASES:
        print(label, extract(Path(sys.argv[1]).resolve(), label), flush=True)
