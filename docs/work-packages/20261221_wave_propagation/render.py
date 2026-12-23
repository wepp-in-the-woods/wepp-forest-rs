"""Embed all plotted data and controls in one file for offline use."""

import json
import sys
from pathlib import Path

from analyze import HERE, rows


def render(path):
    wet = {}
    for r in rows(path / "wet.csv"):
        snap = (
            "driven"
            if r["test"] == "driven"
            else str(int(r["step"]) * float(r["c"]) / int(r["n"]))
        )
        key = ",".join((snap, r["c"], r["mode"], r["station"]))
        wet.setdefault(key, []).append(
            [
                float(r[k])
                for k in ("n", "gain", "pred_gain", "phase_deg", "pred_phase_deg")
            ]
        )
    dry = {}
    for r in rows(path / "sections.csv"):
        key = ",".join((r["fixture"], r["n"], r["c"]))
        values = dry.setdefault(key, [])
        assert len(values) + 1 == int(r["section"])
        values.append(
            [
                [float(r[f"{m}_{k}"]) * scale for m in ("exact", "pred", "actual")]
                for k, scale in (("m2_s", 1), ("kg", 1000))
            ]
            + [
                [
                    0,
                    float(r["pred_early_m3"]) * 1000,
                    float(r["actual_early_m3"]) * 1000,
                ]
            ]
        )
    assert len(dry) == 36 and len(wet) == 480
    data = json.dumps([dry, wet], separators=(",", ":"), allow_nan=False)
    html = (HERE / "view.in").read_text().replace("/*DATA*/", data)
    (path / "propagation.html").write_text(html)


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
