"""Assemble the offline report from audited daily series and score tables."""

import base64, csv, io, json, sys
import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parent / "calibration"


def encode(x):
    return json.dumps(x, separators=(",", ":"), allow_nan=False)


def bounds():
    with np.load(HERE.parents[3] / "tests/fixtures/blackwood_air/724.npz") as src:
        data = src["pixel_csv"].tobytes().decode()
    for row in csv.DictReader(io.StringIO(data)):
        day = row[""]
        low, high = float(row["tmmn"]), float(row["tmmx"])
        if low > high:
            yield (
                f'<tr><td><button data-fix="{day}">{day}</button></td>'
                f'<td>{low:.1f}</td><td>{high:.1f}</td><td>{(low + high) / 2:.2f}</td></tr>'
            )


def render(root):
    geo = json.loads((MAP / "locations.json").read_text())
    geo.pop("hills")
    geo["relief"] = (
        "data:image/jpeg;base64,"
        + base64.b64encode((MAP / "relief.jpg").read_bytes()).decode()
    )
    with (HERE / "scores.csv").open() as stream:
        scores = list(csv.DictReader(stream))
    with (HERE / "changes.csv").open() as stream:
        changes = list(csv.DictReader(stream))
    template = (HERE / "viewer.html").read_text()
    for tag, data in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE / "air.css").read_text(),
        "SCORES": encode(scores),
        "INTERVALS": encode(changes),
        "GEO": encode(geo),
        "FIXES": "".join(bounds()),
        "SERIES": (root / "series.json").read_text(),
        "JS": (HERE / "air.js").read_text(),
    }.items():
        assert template.count("@@" + tag + "@@") == 1
        template = template.replace("@@" + tag + "@@", data)
    (HERE / "stations.html").write_text(template)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
