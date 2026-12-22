"""Render the technical review with internal navigation and two figures."""

import json
import math
import re
import subprocess
from pathlib import Path

from audit import branch, critical, hydraulics

HERE = Path(__file__).resolve().parent


def profiles():
    """Sample both analytic branches and the two limits at the jump."""
    view = hydraulics()["constriction"]
    shock = view["jump_m"]
    rows = []
    for x in sorted([*range(0, 501, 2), shock, shock]):
        b = (
            5 - 0.7065 * (1 + math.cos(2 * math.pi * (x - 250) / 300))
            if 100 <= x <= 400
            else 5
        )
        q = 20 / b
        upstream = x < shock or (x == shock and rows[-1][0] != shock)
        e = view["critical_head_m"] - (0 if upstream else view["loss_m"])
        y = critical(q) if x == 250 else branch(q, e, x > 250 and upstream)
        rows.append([x, y, b])
    points = [r[1] for r in rows if r[0] == shock]
    for actual, target in zip(points, [view["before_m"], view["after_m"]], strict=True):
        assert math.isclose(actual, target)
    return rows


def render():
    content = subprocess.check_output(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none", str(HERE / "review.md")],
        text=True,
    )
    ids = re.findall(r'<h2 id="([^"]+)">', content)
    names = [
        "Judgment",
        "Scope",
        "Numerical audit",
        "Hydraulic tests",
        "Sediment balance",
        "Field evidence",
        "Forest implications",
        "Next experiment",
        "Sources",
    ]
    nav = "".join(
        f'<a href="#{ref}"><span>{n:02}</span>{title}</a>'
        for n, (ref, title) in enumerate(zip(ids, names, strict=True), 1)
    )
    content = content.replace(
        "<table>", '<div class="scroll" tabindex="0"><table>'
    ).replace("</table>", "</table></div>")
    source = (HERE / "view.in").read_text()
    for fig in ("JUMP_VIEW", "FIELD_VIEW"):
        start = f"<!-- {fig} -->"
        a, block = source.split(start)
        block, b = block.split(f"<!-- /{fig} -->")
        source = a + b
        assert content.count(start) == 1
        content = content.replace(start, block)
    checks = json.loads((HERE / "checks.json").read_text())
    assert checks["hydraulics"] == hydraulics()
    html = source.replace("<!-- NAV -->", nav).replace("<!-- BODY -->", content)
    for name, data in [("field", checks["field"]), ("profile", profiles())]:
        html = html.replace(
            f"/*{name}*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
        )
    (HERE / "review.html").write_text(html)


if __name__ == "__main__":
    render()
