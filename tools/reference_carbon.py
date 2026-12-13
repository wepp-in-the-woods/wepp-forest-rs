"""Probe DSSAT residue placement and screen first-pass litter N demand."""
import argparse
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import subprocess
import tempfile

from replay_straw import SCALE, write_csv

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "docs/work-packages/20261212_residue_carbon"
PARTIT = "aa56469b5ec1ce466fd77b750d1f5399d5216b4ec8970ba4bc5aa81ab42ceeaa"


def partition(exe, opening, layer, lignin):
    mineral = (opening + 0.5) * SCALE
    depth = 8 * SCALE  # cm at 1.25 g/cm3
    carbon = 5000 * 0.4405 * SCALE
    nitrogen = 5000 * 0.0078 * SCALE
    inputs = f"{layer} {mineral} {depth} {carbon} {nitrogen} {lignin}\n"
    output = subprocess.check_output([exe], input=inputs, text=True)
    direct, mc, sc, lc, mn, sn = map(float, output.split())
    if not (0 <= direct <= mineral and 0 <= lc <= sc and min(mc, mn, sn) >= 0
            and abs(mc + sc - carbon) < 0.001
            and abs(mn + sn - nitrogen - direct) < 0.001
            and abs(direct - layer * 0.02 * mineral / depth) < 0.00001):
        raise ValueError((inputs, output))
    return opening, layer, lignin, direct, mc, sc, lc, mn, sn


def screen(direct):
    # Gross N per respired C. See models.md for the branch restrictions.
    rates = {
        "coupled": 0.4 / 0.6 / 8,
        "DSSAT_soil": max(0.45 / 0.55 / 6, 0.7 / 0.3 / 18),
        "SWATplus_top_nonlignin": 0.45 / 0.55 / (20.05 - 5.0251 * 2),
        "SWATplus_deep_rich_nonlignin": 0.45 / 0.55 * 0.33,
    }
    with (DATA / "bounds.csv").open() as source:
        for row in csv.DictReader(source):
            if row["spread_steps"] != "0":
                continue
            opening = int(row["opening_mg_kg"])
            required = opening * SCALE * (1 - 15 / 283) - float(row["gas_n_kg_ha"])
            for branch, rate in rates.items():
                absorbed = direct[opening] if branch == "DSSAT_soil" else 0
                demand = float(row["co2_c_kg_ha"]) * rate + absorbed
                yield (row["day"], opening, branch, rate, absorbed, required, demand,
                       max(0, required - demand) / SCALE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sha256(args.source.read_bytes()).hexdigest() != PARTIT:
        parser.error("Expected DSSAT PARTIT_C.for at 25c93b9a")
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "probe"
        subprocess.run(["gfortran", "-O0", "-fcheck=all", HERE / "century_partition.f90",
                        args.source.resolve(), "-o", exe], cwd=tmp, check=True)
        rows = [partition(exe, *case) for case in
                product((80, 92, 105), (0, 1), (0.06, 0.12, 0.18))]
    direct = {r[0]: r[3] for r in rows if r[1] and r[2] == 0.12}
    args.output.mkdir(parents=True, exist_ok=False)
    write_csv(args.output / "partition.csv",
              "opening_mg_kg layer lignin_fraction direct_n metabolic_c structural_c lignin_c metabolic_n structural_n".split(),
              rows)
    write_csv(args.output / "reference-bounds.csv",
              "day opening_mg_kg branch n_per_respired_c direct_n required_n gross_capacity_n min_remaining_mg_kg".split(),
              screen(direct))


if __name__ == "__main__":
    main()
