"""Assemble the Cedar evidence tables from complete projects, including restarts."""

import gzip
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
from hills import sha
from score import HERE, R4, cases, emit, x


def records():
    times = []
    scores = pd.read_csv(x / "scores.csv")
    expected = pd.read_csv(R4 / "flood_scores.csv")
    controls = ["A", "B", "M", "D0", "wepp_260430"]
    view = lambda t: (
        t[t.model.isin(controls)].sort_values(["model", "group"]).reset_index(drop=True)
    )
    pd.testing.assert_frame_equal(
        view(scores), view(expected), check_dtype=False, rtol=1e-10, atol=1e-10
    )
    contrasts = []
    frames = {}
    for a in cases:
        base = x / "network" / a
        for key in ["main", "restart"] if a == "C" else ["main"]:
            result = json.loads((base / key / "verified.json").read_bytes())
            assert result["model"] == a
            wall, u, s, rss = map(float, result.pop("cost").split(","))
            times.append(dict(result, wall_s=wall, cpu_s=u + s, peak_KiB=int(rss)))
        frames[a] = pd.read_pickle(base / "flow.pkl")
    emit(pd.DataFrame(times), "network.csv")
    for newer, older in [
        ("B", "A"),
        ("M", "B"),
        ("D0", "M"),
        ("F", "D0"),
        ("E", "F"),
        ("C", "E"),
        ("C", "D0"),
        ("C", "Z"),
        ("C", "A"),
    ]:
        for col in [
            "toe_surface_m3",
            "toe_lateral_m3",
            "toe_bottom_drainage_m3",
            "spring_m3",
            "gauge_m3",
            "hills_kg",
            "outlet_kg",
        ]:
            after, before = [frames[k][col] for k in [newer, older]]
            delta = after - before
            date = delta.abs().idxmax()
            contrasts.append(
                {
                    "new": newer,
                    "reference": older,
                    "field": col,
                    "date": date,
                    "reference_day": before.at[date],
                    "new_day": after.at[date],
                    "delta_day": delta.at[date],
                    "reference_total": before.sum(),
                    "new_total": after.sum(),
                    "delta_total": delta.sum(),
                }
            )
    emit(pd.DataFrame(contrasts), "contrasts.csv")
    balance = pd.concat([pd.read_csv(x / f"{a}.csv") for a in cases])
    hills = pd.concat([pd.read_csv(x / f"{a}.hills.csv") for a in cases])
    assert len(hills) == len(balance) == 864 * len(cases)
    r1 = pd.read_csv(HERE.parent / "r1/results/decks.csv")
    summary = hills.merge(balance, on=["model", "hill"], validate="one_to_one").merge(
        r1[["hill", "role"]], on="hill", how="left", validate="many_to_one"
    )
    assert (summary.role.notna() == summary.cohort).all()
    emit(summary, "hills.csv.gz")
    assert len(pd.read_csv(x / "isolation.csv")) == 864
    assert len(pd.read_csv(x / "repeat.csv")) == 5
    # All non-scientific elapsed times are retained as measured, outside model digests.
    hashes = {}
    for name in [
        "identity.json",
        "retry",
        "retry_hill.json",
        "retry.json",
        "CE.json",
        "units.json",
        "CE/soils.parquet",
        "native-full/output/H741.pass.dat",
        "native822/output/H822.pass.dat",
    ]:
        hashes[name] = sha(x / name)
    (x / "inputs.json").write_text(json.dumps(hashes, sort_keys=True, indent=2) + "\n")


def publish(dest):
    dest.mkdir(exist_ok=True)
    for filename in [
        "annual",
        "audit",
        "cohort",
        "components",
        "contrasts",
        "episodes",
        "events",
        "flow",
        "low",
        "lookup",
        "native",
        "network",
        "pilot",
        "profiles",
        "repeat",
        "refinement",
        "scores",
        "sediment",
        "timing",
    ]:
        shutil.copyfile(x / f"{filename}.csv", dest / f"{filename}.csv")
    for filename in ["inputs.json", "outlet.csv.gz", "hills.csv.gz"]:
        shutil.copyfile(x / filename, dest / filename)
    for filename in ["decks.csv", "layers.csv", "isolation.csv"]:
        (dest / (filename + ".gz")).write_bytes(
            gzip.compress((x / filename).read_bytes(), mtime=0)
        )


if __name__ == "__main__":
    assert __debug__
    records()
    publish(Path(sys.argv[1]))
