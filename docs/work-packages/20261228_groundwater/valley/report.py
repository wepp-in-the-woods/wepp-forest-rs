"""Standalone distribution and routing comparison from audited result tables."""

import json

import pandas as pd
from pilot import HERE, SED


def main():
    root = HERE / "results"
    data = {}
    for key in (
        "patterns",
        "events",
        "duration",
        "windows",
        "flow",
        "budget",
        "subdivision",
    ):
        frame = pd.read_csv(root / (key + ".csv"))
        data[key] = json.loads(frame.to_json(orient="records", double_precision=8))
    data["settings"] = (
        pd.read_csv(SED / "fit/results/sediment.csv")
        .set_index("run")
        .loc["control":, ["k", "critical_pa", "settling", "onset_pa", "power"]]
        .to_dict("index")
    )
    page = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__THEME__", (HERE.parents[3] / "tools/pages/theme.css").read_text())
        .replace("__DATA__", json.dumps(data, allow_nan=False, separators=(",", ":")))
    )
    (HERE / "valley.html").write_text(page)


if __name__ == "__main__":
    main()
