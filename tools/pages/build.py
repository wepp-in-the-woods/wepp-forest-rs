"""Build a static, relocatable work-package archive. Run from the repository root."""

import argparse
import csv
import os
import re
import shutil
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import escape as esc
from html import unescape
from itertools import groupby
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

HERE = Path(__file__).parent
DOCS = Path("docs")
WORK = DOCS / "work-packages"
GITHUB = "https://github.com/wepp-in-the-woods/wepp-forest-rs"
TOPICS = {
    "Hydrology": r"water|hydro|infiltrat|snow|frost|runoff|soil|flow|irrigat|drain|tile|wave|storm|flood",
    "Sediment": r"sediment|erosion|rill|transport|deposi|settling|^mineral fate|recovery|shear",
    "Watersheds": r"watershed|creek|blackwood|cedar|topanga|kamloops|channel|pond|routing|outlet|confluence",
    "Management": r"plant|crop|residue|silage|tillage|burn|harvest|alfalfa|management|agricultur|forest cover",
    "Water quality": r"chemistr|pollut|nutrient|nitrogen|phosph|wq|pesticide|nitrate",
    "Engineering": r"release|build|performance|runtime|batch|\bcli\b|format|contract|packag|cost|parquet|viewer",
}


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def history():
    # One tree walk for all documents. A report edit need not be a model change.
    records = defaultdict(list)
    for line in git("log", "--no-renames", "--format=@%H %cs", "--name-only", "--", str(WORK)).splitlines():
        if line.startswith("@"):
            commit, day = line[1:].split()
        elif line:
            records[Path(line)].append((commit, day))
    return records


def link(source, target):
    return quote(os.path.relpath(target, source.parent), safe="/-._")


def published(path):
    if path == WORK / "README.md":
        return DOCS / "index.html"
    if path.suffix == ".md":
        # review.md and review.html can be distinct published studies.
        return path.with_suffix(".md.html")
    return path


def source_url(path, rev):
    kind = "tree" if path.is_dir() else "blob"
    return f"{GITHUB}/{kind}/{rev}/{quote(str(path))}"


def local_link(source, raw, files, rev):
    url = urlsplit(unescape(raw))
    if url.scheme or url.netloc or not url.path:
        return raw
    target = Path(os.path.normpath(source.parent / unquote(url.path)))
    suffix = ("?" + url.query if url.query else "") + ("#" + url.fragment if url.fragment else "")
    if target in files:
        dest = published(target) if target.is_relative_to(WORK) else target
        if dest.suffix != ".md":
            return esc(link(published(source), dest) + suffix)
    return esc(source_url(target, rev) + suffix)


def render(path, files, rev):
    # GFM tables, heading anchors and native MathML without a browser dependency.
    html = subprocess.check_output([
        "pandoc", "--from=gfm-raw_html+tex_math_dollars", "--to=html5",
        "--mathml", "--wrap=none", "--no-highlight", str(path)
    ], text=True)
    html = re.sub(r' (href|src)="([^"]+)"',
                  lambda m: f' {m[1]}="{local_link(path, m[2], files, rev)}"', html)
    return html.replace("<table", '<div class="scroll" tabindex="0"><table').replace(
        "</table>", "</table></div>")


def text(html):
    return unescape(re.sub("<[^>]+>", "", html)).strip()


def display_day(iso):
    return date.fromisoformat(iso).strftime("%B %-d, %Y")


def page(dest, title, body, rev, *, catalog=False):
    root = link(dest, DOCS / "index.html")
    assets = link(dest, DOCS / "assets")
    script = f'<script defer src="{assets}/catalog.js"></script>' if catalog else ""
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · WEPP Forest</title>
<link rel="stylesheet" href="{assets}/theme.css">{script}</head>
<body class="viewer">
<a class="skip" href="#content">Skip to content</a>
<header class="mast"><nav class="frame" aria-label="Site">
<a class="brand" href="{root}"><svg width="43" height="32" viewBox="0 0 48 34" fill="none"
stroke="#8fddbd" stroke-width="2.3" stroke-linecap="round" aria-hidden="true">
<path d="M2 6c19 0 15 19 44 19M2 13c16 0 15 17 36 18M2 20c11 0 11 9 21 11M17 3c11 3 11 15 29 15M29 3c4 2 6 8 17 8"/></svg>WEPP FOREST</a>
<a class="current" href="{root}">Work packages</a>
<a href="{GITHUB}/blob/main/docs/user-guide.md">User guide</a>
<a href="{GITHUB}/blob/main/docs/release-notes/README.md">Release notes</a>
<a href="{GITHUB}">GitHub ↗</a></nav></header>
<main class="frame" id="content">{body}</main>
<footer class="frame">Site built from <a href="{GITHUB}/tree/{rev}">{rev[:8]}</a>
 · Model revisions are recorded in each study.</footer></body></html>"""


def read_index(files, rev):
    # A package can have several assignments or a linked status.
    entries = defaultdict(list)
    table = render(WORK / "README.md", files, rev)
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.DOTALL):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.DOTALL)
        if len(cells) != 3:
            continue
        status, assignment, action = cells
        match = re.search(r'href="work-packages/([0-9]{8}_[^/]+)/', assignment)
        if match:
            # Render the handoff at the package root, two levels below the index.
            action = re.sub(r'href="(?![a-zA-Z]+:|/|#)', 'href="../../', action)
            entries[match[1]].append((text(assignment), text(status), action))
    return entries


def package_info(folder, root, entries, headings):
    day = date.fromisoformat(folder.name[:8]).isoformat()
    title = headings[root]
    status = "Unlisted"
    if folder.name in entries:
        title, status, _ = entries[folder.name][0]
    elif "**Archived research." in root.read_text():
        status = "Archived research"
    subject = f"{title} {headings[root]} {folder.name[9:].replace('_', ' ')}"
    topics = [name for name, pat in TOPICS.items() if re.search(pat, subject, re.IGNORECASE)]
    return day, title, status, topics or ["Other"], entries.get(folder.name, [])


def catalog(packages, reports, headings, contexts, rev):
    dest = DOCS / "index.html"
    dates = sorted({info[0] for info in packages.values()}, reverse=True)
    topics = sorted({t for info in packages.values() for t in info[3]})
    count = sum(len(items) for items in reports.values())
    filters = f"""<div class="intro"><h1>Work packages</h1>
<p>Browse {len(packages)} studies and {count} reports by study date. Results apply to the model versions and inputs tested at the time.</p></div>
<form id="filters" class="panel" hidden>
<label>Search<input type="search" name="q" placeholder="Study, site, report or package ID"></label>
<label>Study date<select name="date"><option value="">All dates</option>
{''.join(f'<option value="{d}">{display_day(d)}</option>' for d in dates)}</select></label>
<label>Topic<select name="topic"><option value="">All topics</option>
{''.join(f'<option>{t}</option>' for t in topics)}</select></label>
<label>Status<select name="status"><option value="">All statuses</option>
<option value="active">Active or in progress</option><option value="held">Held</option>
<option value="verified">Verified</option><option value="complete">Complete or closed</option>
<option value="integrated">Integrated</option><option value="archived">Archived</option></select></label>
<label class="check"><input type="checkbox" name="reports" value="1"> Has reports</label>
<button type="reset">Clear</button></form>
<p id="count" role="status" aria-live="polite"></p>"""
    groups = []
    for day, paths in groupby(packages, key=lambda p: packages[p][0]):
        rows = []
        for path in paths:
            _, title, status, tags, _ = packages[path]
            items = reports[path.parent]
            target = link(dest, published(path))
            badge = ""
            if items:
                label = "report" if len(items) == 1 else "reports"
                badge = f'<a class="badge" href="{target}#study-reports">{len(items)} {label} →</a>'
            terms = " ".join([path.parent.name, headings[path], *tags,
                              *(headings[p] + " " + contexts[p] for p in items)])
            rows.append(f"""<li data-search="{esc(terms)}" data-topics="{esc('|'.join(tags))}">
<a class="study" href="{target}">{esc(title)}</a>
<span class="state">{esc(status)}</span><span>{badge}</span></li>""")
        groups.append(f'<section data-date="{day}"><h2>{display_day(day)}</h2><ul class="panel">{"".join(rows)}</ul></section>')
    return page(dest, "Work packages", filters + '<div id="archive">' + "".join(groups) + "</div>", rev, catalog=True)


def article(path, root, info, notes, datasets, reports, html, headings, contexts, changes, rev):
    day, title, status, _, assignments = info
    dest = published(path)
    commit, updated = changes[path][0] if changes[path] else (rev, "Uncommitted")
    created = changes[path][-1][1] if changes[path] else updated
    trail = f'<a href="{link(dest, DOCS / "index.html")}">Work packages</a>'
    if path != root:
        trail += f' / <a href="{link(dest, published(root))}">{esc(title)}</a>'
    history_url = f"{GITHUB}/commits/{rev}/{quote(str(path))}"
    side = [f'<a href="{link(dest, published(root))}">Overview</a>']
    groups = []
    for label, anchor, paths in [("Reports", "reports", reports), ("Methods and notes", "notes", notes),
                                 ("Data and figures", "data", datasets)]:
        if not paths:
            continue
        side.append(f'<a href="#study-{anchor}">{label} <span>{len(paths)}</span></a>')
        rows = []
        for p in paths:
            name = headings.get(p, str(p.relative_to(root.parent)))
            href = link(dest, published(p))
            detail = ""
            if p in contexts:
                detail = f'<small>{esc(contexts[p])}</small>'
            elif p in headings:
                detail = f'<small>{esc(str(p.relative_to(root.parent)))}</small>'
            rows.append(f'<li><a href="{href}">{esc(name)}</a>{detail}</li>')
        groups.append(f'<section class="panel files" id="study-{anchor}"><h2>{label}</h2><ul>{"".join(rows)}</ul></section>')
    if path == root and assignments:
        side.append('<a href="#handoff">Follow-up</a>')
    side.append(f'<a href="{history_url}">History ↗</a>')
    sections = "".join(f'<a href="#{esc(anchor)}">{esc(text(name))}</a>'
                       for anchor, name in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', html))
    handoff = ""
    if path == root and assignments:
        handoff = '<div class="handoff" id="handoff"><strong>From the package index</strong>'
        for name, state, action in assignments:
            label = f"{esc(name)} · {esc(state)}. " if len(assignments) > 1 else ""
            handoff += f"<p>{label}{action}</p>"
        handoff += "</div>"
    body = f"""<div class="trail">{trail}</div>
<div class="meta"><strong>{display_day(day)}</strong> · {esc(status)}</div>
<div class="reading"><div>
<article class="panel">{html}</article>
{handoff}
{''.join(groups)}
</div><aside>
<nav class="panel" aria-label="Work package"><h2>Work package</h2>{''.join(side)}</nav>
<div class="panel record"><h2>Document history</h2>
First recorded {created}<br>Last edited {updated}<br>
<a href="{source_url(path, commit)}">Source at {commit[:8]} ↗</a></div>
{f'<nav class="panel contents" aria-label="Page sections"><h2>On this page</h2>{sections}</nav>' if sections else ''}
</aside></div>"""
    return page(dest, headings[path], body, rev)


def report(path, root, info, context, style, changes):
    # Insert presentation around the existing document. Keep scripts and payloads verbatim.
    day, title, *_ = info
    src = path.read_text()
    # The early front exposure report ships a separate data file.
    script = re.compile(r'<script src="([a-zA-Z0-9_-]+\.js)"></script>')

    def inline(match):
        js = (path.parent / match[1]).read_text()
        if "</script" in js.lower():
            raise ValueError(f"Cannot safely inline {match[1]} in {path}")
        return f"<script>{js}</script>"

    src = script.sub(inline, src)
    # Use the same destination as Markdown links, including the package
    # index, which the viewer publishes at the site root.
    def report_link(match):
        target = Path(os.path.normpath(path.parent / match[2]))
        return match[1] + link(path, published(target))

    src = re.sub(r'(<a\b[^<>]*?\shref=")((?:\.\.?/|[\w-]+/)*[\w-]+\.md)(?=[#"])',
                 report_link, src)
    commit, edited = changes[path][0] if changes[path] else (git("rev-parse", "HEAD"), "Uncommitted")
    location = re.search(r"<header><strong>WEPP FOREST</strong><span>([^<]+)</span></header>", src)
    site = esc(text(location[1])) + " · " if location else ""
    banner = f"""<div class="study-trail" role="navigation" aria-label="Study">
<a href="{link(path, DOCS / 'index.html')}">WEPP FOREST</a>
<a href="{link(path, published(root))}">← {esc(title)}</a>
<a href="{source_url(path, commit)}">Report source · {edited} ↗</a>\n<a download href="{esc(path.name)}">Download HTML ↓</a>
</div><div class="study-context"><b>Study · {display_day(day)}</b> &nbsp; {site}{esc(context)}</div>"""
    # Some standalone documents omit the optional body tag.
    body = re.search(r"<body\b[^>]*>", src, re.IGNORECASE)
    if body:
        pos = body.end()
    elif "</head>" in src:
        pos = src.index("</head>") + len("</head>")
    else:
        pos = src.index("</style>") + len("</style>")
    before = src[:pos]
    pos_style = before.find("</head>")
    if pos_style < 0:
        pos_style = body.start() if body else pos
    sheet = f"\n<style>\n{style}</style>\n"
    return before[:pos_style] + sheet + before[pos_style:] + banner + src[pos:]


def build(out):
    if out.resolve().is_relative_to(DOCS.resolve()):
        raise ValueError("Build outside docs/ to keep published files separate from their sources.")
    out.mkdir(parents=True, exist_ok=False)
    rev = git("rev-parse", "HEAD")
    files = {Path(p) for p in git("ls-files", "-z", "--", "docs").split("\0") if p}
    for path in sorted(files):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in docs: {path}")
        dest = out / path.relative_to(DOCS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)

    def write(path, content):
        (out / path.relative_to(DOCS)).write_text(content)

    assets = out / "assets"
    assets.mkdir(exist_ok=True)
    shutil.copyfile(HERE / "catalog.js", assets / "catalog.js")
    common = (HERE / "theme.css").read_text()
    (assets / "theme.css").write_text(common + (HERE / "viewer.css").read_text())
    style = common + (HERE / "reports.css").read_text()
    changes = history()
    entries = read_index(files, rev)
    paths = sorted(p for p in files if p.is_relative_to(WORK) and p.parent != WORK)
    roots = {WORK / p.parts[2] for p in paths if re.match(r"\d{8}_", p.parts[2])}
    docs = [p for p in paths if p.suffix == ".md"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip(docs, pool.map(lambda p: render(p, files, rev), docs)))
    headings = {}
    for path, html in pages.items():
        h = re.search(r"<h1\b[^>]*>(.*?)</h1>", html)
        headings[path] = text(h[1]) if h else path.stem
    references = {Path(os.path.normpath(p.parent / unquote(urlsplit(h).path)))
                  for p, html in pages.items()
                  for h in re.findall(r'href="([^"]+\.html(?:#[^"]*)?)"', html)}
    reports = defaultdict(list)
    contexts = {}
    # Original reports predate the metadata convention. Only use the annotation
    # when its Git blob matches, so a regenerated report cannot inherit old claims.
    with (HERE / "legacy.csv").open() as stream:
        legacy = {(row["path"], row["blob"]): row["study"] for row in csv.DictReader(stream)}
    for path in paths:
        if path.suffix != ".html":
            continue
        with path.open() as stream:
            prefix = stream.read(4096)
        title = re.search(r"<title>(.+?)</title>", prefix, re.IGNORECASE)
        if not title or not re.search(r"<!doctype html", prefix, re.IGNORECASE):
            continue
        if path.name == "viewer.html" or path.name.endswith("-viewer.html"):
            continue
        if path not in references:
            continue
        meta = re.search(r'<meta name="wepp-study" content="([^"]+)">', prefix)
        blob = git("hash-object", str(path))
        contexts[path] = unescape(meta[1]) if meta else legacy.get(
            (str(path.relative_to(DOCS)), blob),
            "Model revision unspecified. See the package for inputs and methods.",
        )
        name = text(title[1]).removeprefix("Blackwood Creek · ")
        headings[path] = re.sub(r" · (WEPP Forest|W06)$", "", name)
        reports[WORK / path.parts[2]].append(path)

    packages = {}
    order = {name: n for n, name in enumerate(entries)}
    by_folder = defaultdict(list)
    for p in paths:
        by_folder[WORK / p.parts[2]].append(p)
    for folder in sorted(roots, key=lambda f: (-int(f.name[:8]), order.get(f.name, len(order)), f.name)):
        root = folder / "package.md"
        if root not in pages:
            root = folder / "tracker.md"
        if root not in pages:
            raise ValueError(f"Missing package or tracker in {folder}")
        info = packages[root] = package_info(folder, root, entries, headings)
        notes = [p for p in by_folder[folder] if p != root and p in pages]
        datasets = [
            p for p in by_folder[folder]
            if p.suffix in {".csv", ".tsv", ".json", ".png", ".pdf", ".sha256"}
        ]
        for path in [root, *notes]:
            write(published(path), article(path, root, info, notes, datasets, reports[folder],
                                           pages[path], headings, contexts, changes, rev))
        for path in reports[folder]:
            write(path, report(path, root, info, contexts[path], style, changes))
    write(DOCS / "index.html", catalog(packages, reports, headings, contexts, rev))
    print(f"Built {len(packages)} packages, {len(pages)} documents and {len(contexts)} reports.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory outside docs/")
    build(parser.parse_args().output)
