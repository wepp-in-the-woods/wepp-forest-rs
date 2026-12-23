"""Check the three fresh calibrated runs against the frozen inputs and controls."""

import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
cal = here.parents[1] / "20261222_s8_blackwood/calibration"
old = here.parent / "lateral/availability"
sys.path[:0] = [str(here.parent / "spring"), str(cal)]
from audit import trial_outlet
from check_inputs import paired
from standard import digest

key = "p120_t15"
work = Path.cwd()
native = work / "F25" / key
rust = work / "P25/full"
dest = work / "results"


def pair(mode):
    # The S8 checker expects native and final directories side by side.
    folder = work / "pairs" / mode
    for name, target in [("native", native), ("final", rust / mode)]:
        link = folder / name / key
        link.parent.mkdir(exist_ok=True, parents=True)
        if not link.exists():
            link.symlink_to(target)
        assert link.resolve() == target
    _, count, sha = paired(folder, key)
    baseline = (
        pd.read_csv(old / "calibrated-inputs.csv").set_index("pair").loc["matched"]
    )
    assert (count, sha) == (baseline.files, baseline.sha256)
    return {"mode": mode, "paired_files": count, "input_sha256": sha}


def passes(mode):
    folder = rust / mode
    rows = pd.read_csv(folder / "passes.csv").sort_values("hill")
    assert rows.hill.tolist() == list(range(1, 602))
    for v in rows.itertuples():
        assert digest(folder / f"runs/p{v.hill}.run.toml") == v.deck_sha256
        assert digest(folder / f"output/H{v.hill}.hbp") == v.hbp_sha256
    return rows


def verify():
    runs = pd.read_csv(old / "calibrated-runs.csv").set_index("model")
    assert digest(native.with_suffix(".csv")) == runs.at["F25", "sha256"]
    assert (
        native.with_name(key + "-flags.csv").read_bytes()
        == (old / "peak-flags-F25.csv").read_bytes()
    )
    ref = {
        line.split()[1]: line.split()[0]
        for line in (old / "passes-F25.sha256").read_text().splitlines()
    }
    assert len(ref) == 601
    for i in range(1, 602):
        name = f"output/H{i}.pass.dat"
        assert ref[name] == digest(native / name)
    standard = rust / "standard/runs"
    distributed = rust / "distributed/runs"
    names = {p.name for p in distributed.iterdir()}
    assert len(names) == 3015 and names == {p.name for p in standard.iterdir()}
    for name in names:
        switch = (
            b"distributed_hydrology = true\n" if name.endswith(".run.toml") else b""
        )
        assert (distributed / name).read_bytes() == switch + (
            standard / name
        ).read_bytes()
    rows = []
    for mode in ("standard", "distributed"):
        assert (rust / mode / "model.sha256").read_text().strip() == digest(
            rust / "model"
        )
        assert "Exit status: 0" in (rust / mode / "route.log").read_text()
        entry = pair(mode)
        p = passes(mode)
        audit = trial_outlet(work / "P25", mode)
        assert audit["min_volume_minus_peak_halfstep_m3"] >= 0
        if mode == "distributed":
            fields = ["hill", "deck_sha256", "hbp_sha256"]
            pd.testing.assert_frame_equal(
                p[fields].reset_index(drop=True),
                pd.read_csv(old / "passes-P25.csv")[fields],
            )
            assert audit["outlet_sha256"] == runs.at["R25", "sha256"]
        p.to_csv(dest / f"{mode}-passes.csv", index=False)
        rows.append({**entry, **audit})
    pd.DataFrame(rows).to_csv(dest / "audit.csv", index=False)
    print(
        "Paired inputs, 1,803 passes, two coupled Rust audits and both archived outlet series verified."
    )


if __name__ == "__main__":
    verify()
