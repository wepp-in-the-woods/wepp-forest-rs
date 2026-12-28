"""Check timing repeats and separate the newer face treatment from implementation cost."""

import sys
from pathlib import Path

import pandas as pd
from close import CLOSE
from face_case import hills
from repeat import ARMS, CHECKS
from run_speed import output
from verify_speed import identity, readlog, runset

# isort: split
from results import load, save


def repeats(root):
    original = pd.read_csv(root / "histories.csv")
    all_rows = []
    for stage, cases in [("confirm", CHECKS), ("cross", CLOSE)]:
        all_rows.append(
            original[
                [
                    (b, h) in cases
                    for b, h in zip(original.basin, original.hill, strict=True)
                ]
            ]
        )
        for i in [1, 2]:
            all_rows.append(runset(root, f"{stage}{i}", cases, ARMS))
    data = pd.concat(all_rows, ignore_index=True)
    assert data.groupby(["basin", "hill", "arm"]).size().eq(3).all()
    assert data.groupby(["basin", "hill"]).result.nunique().eq(1).all()
    save(data, root / "repeats.csv")
    print(data.groupby(["basin", "hill", "arm"]).wall_s.median().unstack())


def faces(root):
    records = pd.read_csv(root / "histories.csv")
    results = []
    for b, h in hills():
        spec = records[
            (records.basin == b) & (records.hill == h) & (records.arm == "resume")
        ].iloc[0]
        days, cols = int(spec.days), int(spec.ofes)
        pair = []
        for stage in ["panel0", "discharge"]:
            work = root / stage / b / str(h) / "D/resume"
            assert (work / "binary").read_text().strip() == spec.binary
            stats, _ = readlog(work, days, cols)
            with (work / "err").open() as f:
                assert f.readline().strip() == "DISCHARGE," + (
                    "true" if stage == "discharge" else "false"
                )
            assert (work / "sync").read_text().strip() == "2 8 integrated"
            assert not (work / "fixed-window").exists()
            if stage == "panel0":
                previous = work
            else:
                assert work.joinpath("runs").samefile(previous / "runs")
                for file in ["sync", "trial", "study-arm", "inflow"]:
                    assert (work / file).read_bytes() == (previous / file).read_bytes()
            load(work)
            pair.append(pd.read_parquet(work / "daily.parquet"))
        original, trial = pair
        assert trial.index.equals(original.index)
        diff = trial - original
        key = ["surface", "lateral", "base", "delivery", "et"]
        annual = diff.loc["1982" : "2002" if b == "cedar" else "2025", key]
        values = annual.groupby(annual.index.year).sum().mean()
        row = {
            "basin": b,
            "hill": h,
            "ofes": cols,
            "days": days,
            **values.to_dict(),
            **stats,
        }
        active = diff.ne(0).any(axis=1)
        row["first_daily_change"] = (
            diff.index[active.argmax()].date() if active.any() else ""
        )
        for metric in ["peak", "surface", "delivery", "stock"]:
            t = diff[metric].abs().idxmax()
            row["max_delta_" + metric] = diff.loc[t, metric]
            row["equal_" + metric] = original.loc[t, metric]
            row["flux_" + metric] = trial.loc[t, metric]
            row["date_" + metric] = t.date() if diff.loc[t, metric] != 0 else ""
        actual = output(work)
        assert len(actual) == 11
        row["result"] = identity(actual)
        row["same_files"] = row["result"] == spec.result
        results.append(row)
    save(pd.DataFrame(results), root / "faces.csv")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    {"faces": faces, "repeats": repeats}[sys.argv[2]](root)
