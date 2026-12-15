"""Compare the complete hillslope runs against the archived calibration passes."""

import argparse
from pathlib import Path

import pandas as pd
from compare import CASES, passes


def changes(work, previous, case, model, source):
    keys = ["year", "day", "element", "hill"]
    old = pd.read_csv(previous / f"{source}.csv").set_index(keys, verify_integrity=True)
    new = passes(work / model / case)
    if model == "network":
        # Parent Forest stopped before P296 could write a complete pass.
        new = new[new.index.get_level_values("hill") != 296]
    assert old.index.equals(new.index) and old.columns.equals(new.columns)
    for key in old:
        x, y = old[key], new[key]
        delta = y - x
        assert delta.notna().all()
        idx = delta.abs().idxmax()
        yield {
            "case": case,
            "model": model,
            "quantity": key,
            "rows": len(delta),
            "old": x.sum(),
            "new": y.sum(),
            "delta": delta.sum(),
            "abs_delta": delta.abs().sum(),
            "changed": (delta != 0).sum(),
            **dict(zip(keys, idx)),
            "at_max_old": x[idx],
            "at_max_new": y[idx],
            "max_delta": delta[idx],
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("calibration", type=Path)
    args = parser.parse_args()
    rows = []
    for case, folder in zip(CASES[:2], ["final", "selected"]):
        for model, source in [("network", "compare"), ("rust", "control")]:
            rows.extend(
                changes(args.workspace, args.calibration / folder, case, model, source)
            )
    pd.DataFrame(rows).to_csv(
        args.workspace / "parents.csv", index=False, float_format="%.14g"
    )
