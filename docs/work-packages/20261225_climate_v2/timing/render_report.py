"""Render the standalone experiment with the range study's shared chart."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
shared = here.parent / "localized"
html = (here / "viewer.html").read_text()
for key, path in [
    ("THEME", here.parents[3] / "tools/pages/theme.css"),
    ("STYLE", shared / "study.css"),
    ("SCRIPT", shared / "study.js"),
    ("DATA", Path(sys.argv[1]) / "timing.json"),
]:
    html = html.replace(f"/*{key}*/", path.read_text())
(here / "timing.html").write_text(html)
