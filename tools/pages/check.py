"""Check generated navigation, report discovery and preservation of scripts and datasets."""

from html import unescape
from pathlib import Path
import csv
import re
import sys
from urllib.parse import unquote, urlsplit


def scripts(html, source):
    for attrs, payload in re.findall(r"<script\b([^>]*)>(.*?)</script>", html, re.S | re.I):
        src = re.search(r'\bsrc="([^"]+)"', attrs)
        if src:
            if source is None:
                raise ValueError(f"Published report still needs {src[1]}")
            yield (source.parent / src[1]).read_text()
        else:
            yield payload


def check(site):
    docs = [site / "index.html", *site.rglob("*.md.html")]
    anchors = {}
    links = set()
    reports = set()
    for path in docs:
        content = path.read_text()
        anchors[path] = set(re.findall(r' id="([^"]+)"', content))
        for href in re.findall(r' (?:href|src)="([^"]+)"', content):
            url = urlsplit(unescape(href))
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            links.add((path, target, unquote(url.fragment)))
        for section in re.findall(r'id="study-reports">(.*?)</section>', content, re.S):
            for href in re.findall(r'href="([^"]+)"', section):
                reports.add((path.parent / unquote(href)).resolve())

    failures = []
    for path, target, fragment in sorted(links):
        if not target.is_relative_to(site) or not target.is_file():
            failures.append(f"{path} links to missing {target}")
        elif target in anchors and fragment and fragment not in anchors[target]:
            failures.append(f"{path} links to missing {target}#{fragment}")
    with Path(__file__).with_name("legacy.csv").open() as stream:
        for row in csv.DictReader(stream):
            if site / row["path"] not in reports:
                failures.append(f"Missing historical report {row['path']}")
    for path in sorted(reports):
        source = Path("docs") / path.relative_to(site)
        data = path.read_text()
        if 'class="study-trail"' not in data:
            failures.append(f"Missing package navigation on {path}")
        if list(scripts(source.read_text(), source)) != list(scripts(data, None)):
            failures.append(f"Changed report scripts or data in {path}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Verified {len(links)} internal links and {len(reports)} report payloads.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
