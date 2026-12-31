"""Prepare only the four station hills for production verification."""

import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPRING = HERE.parents[1] / "20261223_blackwood_diagnosis/spring"
MODES = {"D": "distributed", "S": "standard"}
BOUNDS = {"RST": (-3, 3), "HP": (-2, 4)}
CONTROLS = {"RST": -1.5, "HP": 0.0}


def name(rule, x):
    return f"{rule}{x:+}"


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


def replay(archive, root):
    """Run only the four station hills under the two frozen settings."""
    import csv
    import shutil
    import subprocess
    from concurrent.futures import ThreadPoolExecutor

    def hill(job):
        case, h = job
        log = case / f"{h}.log"
        with log.open("wb") as stream:
            subprocess.run(
                [
                    root / "model",
                    "hillslopes",
                    case / f"hills/{h}",
                    case / f"runs/p{h}.run.toml",
                    "--threads",
                    "1",
                ],
                cwd=case,
                stdout=stream,
                stderr=stream,
                check=True,
            )
        print("Verified exit", case, h, flush=True)

    jobs = []
    with (root / "optima.csv").open() as f:
        for row in csv.DictReader(f):
            rule, x = row["rule"], float(row["value_c"])
            for mode in MODES.values():
                source = archive / "P25/full" / mode / "runs"
                case = root / name(rule, x) / "full" / mode
                runs = case / "runs"
                runs.mkdir(parents=True)
                for h in [149, 195, 210, 417]:
                    deck = f"p{h}.run.toml"
                    content = configure((source / deck).read_bytes(), rule, x)
                    (runs / deck).write_bytes(content)
                    for path in tomllib.loads(content.decode())["inputs"].values():
                        if isinstance(path, str):
                            shutil.copyfile(source / path, runs / path)
                    jobs.append((case, h))
    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(hill, jobs))


if __name__ == "__main__":
    import sys

    replay(*[Path(x).resolve() for x in sys.argv[1:]])
