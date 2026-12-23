"""Build the offline event report from the daily comparison and its CLIGEN inputs."""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent


def precipitation(case, root):
    # Only the common, non-breakpoint daily CLIGEN format used by these replays.
    folders = [
        root / role / str(case["id"]) / "runs"
        for role in ("fortran", "production", "candidate")
    ]
    (source,) = folders[0].glob("*.cli")
    raw = source.read_bytes()
    for folder in folders[1:]:
        if (folder / source.name).read_bytes() != raw:
            raise ValueError(f"Different forcing in {folder}")
    lines = raw.decode().splitlines()
    if lines[13].split()[:4] != ["da", "mo", "year", "prcp"]:
        raise ValueError(f"Expected daily CLIGEN precipitation in {source}")
    first = date(case["start"], 1, 1)
    result = []
    for i in range(case["days"]):
        day, month, year, amount = lines[i + 15].split()[:4]
        if date(int(year), int(month), int(day)) != first + timedelta(
            i
        ) or not 0 <= float(amount) < float("inf"):
            raise ValueError(f"Invalid CLIGEN day {i + 1} in {source}")
        result.append(float(amount))
    return result


def main(root):
    report = (HERE.parent / "hillslopes.html").read_text()
    start = report.index('<script id="payload" type="application/json">')
    data = json.loads(
        report[report.index(">", start) + 1 : report.index("</script>", start)]
    )
    for case in data["cases"]:
        case["precip"] = precipitation(case, root)
    # Share the original typography, colors, controls and header without a network dependency.
    shell = (
        report[: report.index("<main>")]
        .rstrip()
        .replace("Hillslope comparison", "Event correlation")
        .replace("Export daily CSV", "Export events")
    )
    template = (HERE / "events.html").read_text()
    style, body = template.split("</style>", 1)
    html = (
        shell.replace("    </style>", style.removeprefix("<style>") + "</style>")
        + body
        + "</body>\n</html>\n"
    )
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    (HERE.parent / "events.html").write_text(html.replace("__HISTORIES__", payload))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
