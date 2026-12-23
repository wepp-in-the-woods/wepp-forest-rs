"""Manual calibrated Blackwood runs. Reuse the S12 full-history production driver."""

import argparse
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPRING = HERE.parents[1] / "20261223_blackwood_diagnosis/spring"
MODES = {"D": "distributed", "S": "standard"}
BOUNDS = {"RST": (-3, 3), "HP": (-2, 4)}
CONTROLS = {"RST": -1.5, "HP": 0.0}


def name(rule, x):
    return f"{rule}{x:+g}"


def configure(source, rule, x):
    text = source.decode()
    expected = tomllib.loads(text)
    assert expected["years"] == 46
    snow = expected["inputs"]["snow"]
    assert snow == {"rst": -1.5, "newsnw": 100.0, "ssd": 250.0}
    if rule == "RST":
        snow["rst"] = x
        text = text.replace("rst = -1.5", f"rain_snow_threshold_c = {x}")
        parsed = tomllib.loads(text)
        new = parsed["inputs"]["snow"]
        new["rst"] = new.pop("rain_snow_threshold_c")
    else:
        snow.update(
            precipitation_phase="harder_pomeroy_hourly", hp_phase_temperature_offset_c=x
        )
        text = text.replace(
            "[inputs.snow]",
            '[inputs.snow]\nprecipitation_phase = "harder_pomeroy_hourly"\n'
            + f"hp_phase_temperature_offset_c = {x}",
        )
        parsed = tomllib.loads(text)
    assert parsed == expected
    return text.encode()


def stage(archive, root, rule, x):
    lo, hi = BOUNDS[rule]
    assert lo <= x <= hi
    work = root / name(rule, x)
    if not work.exists():
        base = archive / "P25/base"
        (work / "full").mkdir(parents=True)
        shutil.copyfile(root / "model", work / "full/model")
        (work / "full/model").chmod(0o755)
        shutil.copytree(base, work / "base")
        runs = work / "base/runs"
        for deck in [runs / f"p{h}.run.toml" for h in range(1, 602)] + [
            runs / "width.toml"
        ]:
            deck.write_bytes(configure(deck.read_bytes(), rule, x))
    assert (work / "full/model").read_bytes() == (root / "model").read_bytes()
    return work


def simulate(archive, root, rule, x, mode, workers):
    work = stage(archive, root, rule, x)
    with (work / (mode + ".log")).open("x") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-v",
                sys.executable,
                "-B",
                SPRING / "replay.py",
                work / "base",
                work / "full",
                MODES[mode],
                "--workers",
                str(workers),
                "--threads",
                "12",
            ],
            check=True,
            stdout=log,
            stderr=log,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("root", type=Path)
    ap.add_argument("rule", choices=BOUNDS)
    ap.add_argument("value", type=float)
    ap.add_argument("mode", choices=MODES)
    ap.add_argument("--workers", type=int, default=44)
    args = ap.parse_args()
    simulate(args.archive, args.root, args.rule, args.value, args.mode, args.workers)
