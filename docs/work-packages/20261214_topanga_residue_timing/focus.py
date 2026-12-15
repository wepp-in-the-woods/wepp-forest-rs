"""Start each intervention on the event itself after the unchanged preceding history."""

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from analyze_timing import MODES, census, codes, dtype, read, save, work
from replay_timing import ENV


def trace(scenario, hill, case, day):
    i = np.searchsorted(codes, day)
    assert codes[i] == day
    key = Path(scenario, f"h{hill}", case)
    original = work / "legacy" / key
    parent = read(original)
    for schedule in MODES:
        path = work / schedule / key
        for history in (
            ["continuous", "same_start"] if schedule != "legacy" else ["continuous"]
        ):
            if history == "same_start":
                path = work / "switch" / str(day) / schedule / key
                path.mkdir(exist_ok=True, parents=True)
                env = dict(
                    ENV,
                    START=str(day),
                    TIMING=schedule,
                    OBSERVE=str(path / "daily.bin"),
                )
                env.pop("CAPACITY", None)
                with (path / "events.csv").open("wb") as log:
                    subprocess.run(
                        [
                            work / "target/release/wepp-forest-rs",
                            "run",
                            f"p{hill}.run",
                            "--output",
                            "daily",
                        ],
                        cwd=census / "cases" / key / "runs",
                        env=env,
                        stderr=log,
                        stdout=subprocess.DEVNULL,
                        check=True,
                    )
                assert (path / "daily.bin").read_bytes()[: i * dtype.itemsize] == (
                    original / "daily.bin"
                ).read_bytes()[: i * dtype.itemsize]
            d = read(path)
            if history == "same_start":
                for name in [
                    "start",
                    "rain",
                    "request",
                    "residue",
                    "net",
                    "storm",
                    "plant",
                    "demand",
                    "ks",
                    "suction",
                    "cover",
                    "reserved",
                ]:
                    assert parent[name][i] == d[name][i], (name, day, key)
            rec = {
                "scenario": scenario,
                "hill": hill,
                "case": case,
                "ofe": 1,
                "date": day,
                "history": history,
                "mode": schedule,
            }
            for name in [
                "rain",
                "start",
                "residue",
                "demand",
                "reserved",
                "opening",
                "pool",
                "released",
                "net",
                "storm",
                "ret",
                "q",
                "es",
                "ep",
                "deep",
                "lateral",
                "end",
            ]:
                rec[name + "_mm"] = d[name][i] * 1000
            hours = d["hours"][i].astype(float) * 1000
            rec.update(
                peak_mm_h=d["peak"][i] * 3.6e6,
                sediment_kg_m=d["sed"][i],
                return_peak_mm_h=hours.max(),
                max_hour=hours.argmax() + 1 if hours.max() > 0 else None,
            )
            if hill == 106 and day == 1986046 and case == "baseline":
                for hour, depth in enumerate(hours, 1):
                    profiles.append(
                        {
                            "history": history,
                            "mode": schedule,
                            "hour": hour,
                            "return_mm": depth,
                        }
                    )
            rows.append(rec)


profiles, rows = [], []
f = pd.read_csv(work / "histories.csv")
examples = {
    ("undisturbed", 106, case, 1986046)
    for case in ["baseline", "cover-plus", "cover-minus"]
}
for mode in MODES[1:]:
    frame = f[(f.case == "baseline") & (f["mode"] == mode)]
    for k in ["peak", "q", "sed"]:
        r = frame.loc[frame[k + "_abs"].idxmax()]
        examples.add((r.scenario, r.hill, r.case, r[k + "_date"]))
for item in sorted(examples):
    trace(*item)
save(work, "events", rows)
save(work, "hourly", profiles)
