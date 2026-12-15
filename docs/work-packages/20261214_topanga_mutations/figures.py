"""Use the Forest release figure renderer on each new model's own pairs."""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
from analyze import MODELS, limits, select
from replay import sha

LABELS = {
    "q": (1, "runoff", "mm"),
    "sed": (2, "sediment delivery", "kg/m"),
    "peak": (3, "peak", "mm/h"),
}


def plots(forest, work):
    script = forest / "docs/release-notes/wepp_261010/render_mutation_figures.py"
    assert (
        sha(script.read_bytes())
        == "13a21c35db175cddfe25dffd44cbc62e7ba9974f0b54e5e5a0dbff699993c3d9"
    )
    spec = importlib.util.spec_from_file_location("report", script)
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    data = pd.read_parquet(work / "pairs.parquet")
    counts = pd.read_csv(work / "counts.csv").set_index(["model", "metric"])
    for model in MODELS[::-1]:
        out = work / model / "figures"
        out.mkdir(parents=True, exist_ok=True)
        for key, (number, label, unit) in LABELS.items():
            f = select(data, model, key)
            col = {"q": "runoff_mm", "sed": "sediment_kg_m", "peak": "peak_mm_h"}[key]
            stats = counts.loc[(model, col)].to_dict()
            expected = {
                "all": stats,
                "outside_axis_limits": stats["outside_axis_limits"],
            }
            print(
                model,
                label,
                report.draw(f, number, label, unit, limits(f, key), out, expected),
                flush=True,
            )


if __name__ == "__main__":
    plots(*[Path(arg) for arg in sys.argv[1:]])
