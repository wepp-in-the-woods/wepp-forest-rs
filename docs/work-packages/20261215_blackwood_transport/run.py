"""Run independent Blackwood histories with the forest-assigned hill passes."""

import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAL = HERE.parent / "20261215_blackwood_calibration"
sys.path.insert(0, str(CAL))
from route import stage

# Transmissivity = hydraulic conductivity times saturated thickness in m²/s.
# The soil input is a scale check only. The decades are stress tests.
CASES = {
    "reference": 0,
    "soil_scale": 0.5 / 3_600_000 * 0.4,
    **{f"T1e{i}": 10.0**i for i in range(-4, 1)},
    "no_surface": 0,
    "no_erosion": 0,
    "gradient": 0,
    "exclude_base": 0,
    "exclude_lateral": 0,
    "exclude_both": 0,
    "depth400": 0,
    "depth40": 0,
    "depth4": 0,
    "renew400": 0,
}


def armor(src, dest):
    deck = stage(src, dest, 1, 19)
    with (CAL / "armoring_coefficients.csv").open() as f:
        coef = list(csv.DictReader(f))
    assert [int(r["wepp_id"]) for r in coef] == list(range(587, 893))
    for file, first, step, col in [("pw0.chn", 12, 10, 2), ("pw0.sol", 3, 3, 7)]:
        path = dest / "runs" / file
        lines = path.read_bytes().splitlines(keepends=True)
        for row, i in zip(
            coef,
            [j for j in range(first, len(lines), step) if lines[j].strip()],
            strict=True,
        ):
            token = list(re.finditer(rb"\S+", lines[i]))[col]
            assert float(token[0]) == 19
            lines[i] = (
                lines[i][: token.start()]
                + row["head19_end50_Kdiv1_Pa"].encode()
                + lines[i][token.end() :]
            )
        path.write_bytes(b"".join(lines))
    return deck


def thickness(src, dest, mm):
    deck = stage(src, dest, 1, 19)
    path = deck.parent / "pw0.chn"
    lines = path.read_bytes().splitlines(keepends=True)
    assert len(lines[12::10]) == 306
    for i in range(12, len(lines), 10):
        tok = list(re.finditer(rb"\S+", lines[i]))[3]
        assert float(tok[0]) == 900.0
        lines[i] = (
            lines[i][: tok.start()] + str(mm / 1000.0).encode() + lines[i][tok.end() :]
        )
    path.write_bytes(b"".join(lines))
    return deck


if __name__ == "__main__":
    src, work = [Path(v).resolve() for v in sys.argv[1:3]]
    soil = (src / "runs/pw0.sol").read_text().splitlines()
    assert len(soil[4::3]) == 306 and all(
        float(r.split()[0]) == 400 and float(r.split()[2]) == 0.5 for r in soil[4::3]
    )

    def run(case):
        dest = work / case
        dest.mkdir()
        deck = armor(src, dest) if case == "gradient" else src / "runs/pw0.run"
        if case.startswith("depth"):
            deck = thickness(src, dest, int(case[5:]))
        if case == "renew400":
            deck = thickness(src, dest, 400)
        env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
        env.update(
            MODE=case, BED_T=str(CASES[case]), REACH_TRACE=str(work / (case + ".bin"))
        )
        with (work / (case + ".log")).open("w") as f:
            subprocess.run(
                [
                    work / "build/target/release/wepp-forest-rs",
                    "watershed",
                    deck,
                    dest / "routed",
                    "--threads",
                    "3",
                ],
                env=env,
                check=True,
                stdout=f,
                stderr=f,
            )
        for file in ["chan.out", "chanwb.out"] + (
            ["water_events.csv"] if case == "reference" else []
        ):
            assert (src / "routed" / file).read_bytes() == (
                dest / "routed" / file
            ).read_bytes(), (case, file)
        print("verified", case, flush=True)

    with ThreadPoolExecutor(10) as pool:
        list(pool.map(run, sys.argv[3:] or CASES))
