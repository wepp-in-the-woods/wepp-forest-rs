"""Render planning proofs only. The issued series uses the canonical TeX template."""

import csv
import re
from html import escape
from pathlib import Path

import markdown
from weasyprint import HTML

root = Path(__file__).resolve().parent
style = """
@page {
  size: Letter; margin: .79in .78in .79in;
  @top-left {content:'WEPP–FOREST    /    1.0.0'; color:#00736e; font: bold 9pt Lato; letter-spacing:1pt}
  @top-right {content:'REPORT PLAN    •    REVIEW COPY'; font: bold 8.6pt Lato; color:#496277;}
  @bottom-left {content:'WQbeta6   /   Rust 1.0.0                                           17 DEC 2026   •   UTC'; color:#496277; font: 9pt Lato}
  @bottom-right {content:counter(page) '   /   ' counter(pages); color:#15354b; font:bold 9pt Lato}
}
body{margin:0; font:11.55pt/1.405 Lato,sans-serif; color:#283f50}
h1,h2,h3,strong{color:#11354a}
h1,h2,h3 {break-after:avoid; line-height:1.13}
h1{margin:0 0 12pt; font-size:29pt; letter-spacing:-.7pt}
h2{font-size:23pt; letter-spacing:-.45pt; margin:0 0 15pt;break-before:page}
h3{font-size:15pt; margin:17pt 0 6pt}
p{margin:0 0 10pt; orphans:2; widows:2}
.intro{border-bottom:1.1pt solid #a8c5c6; color:#536775; font-size:11pt; padding-bottom:12pt}
.intro + h2{break-before:avoid; font-size:18pt; margin:15pt 0 10pt}
a{color:#006860;text-decoration:underline;text-underline-offset:2pt}
img {max-width:100%;max-height:2.85in;display:block;margin:9pt auto 11pt}
ul {padding-left:17pt;margin:.45em 0 .7em}
li{padding-left:3pt;margin:.25em 0}
table {width:100%;border-collapse:collapse; margin:10pt 0 12pt; font-size:10.6pt;line-height:1.33}
tr{break-inside:avoid}
th {text-align:left; background:#15354b;color:#fff}
td,th{padding:6.5pt 8pt;vertical-align:top}
td{border-bottom:.45pt solid #cfdadd}
tr:nth-child(even) td {background:#f1f6f6}
table tr td:first-child{min-width:102pt}
table.story tr td:first-child{width:31%}
.story td{padding:10pt 9pt; font-size:11.05pt}
.maphead {font-size:10pt; letter-spacing:1.2pt; font-weight:bold; text-transform:uppercase; color:#00736e}
.ledger{font:10.8pt/1.32 Lato}
.ledger h2{font-size:20pt;string-set:section content();margin:0 0 6pt}
.ledger h3 {font-size:12pt;margin:0 0 4pt;bookmark-level:none}
.ledger article{break-inside:avoid; border-top:.7pt solid #c3d2d6;padding:9pt 0}
.ledger article p {margin:0 0 3pt}
.ledger .info {font-size:9pt; color:#496277;font-weight:bold;margin:0 0 4pt;letter-spacing:.12pt}
.ledger article .basis{color:#455d6c;font-size:10pt}
.ledger .trace{background:#f0f6f6; border-left:2pt solid #49938f; padding:5pt 8pt; margin:5pt 0 0; color:#263f50; font:10.25pt/1.3 Lato;overflow-wrap:anywhere}
.ledger .trace strong{display:block; font-size:9.9pt;color:#075e5c;margin-bottom:1.8pt}
.ledger .ref{color:#00736e;margin-right:7pt}
.ledger .map{margin-top:8pt}
.ledger .map a{display:block;margin:0; font-weight:bold; padding:4pt 0; text-decoration:none; border-bottom:.4pt solid #cedadd;}
.ledger .map a::after{content:leader('.') target-counter(attr(href), page);color:#455d6c}
.ledger .meta{font-size:10.5pt;color:#455d6c}
@page appendix {
 @top-right {content:'APPENDIX    /    DRAFT'; font:bold 8.6pt Lato;color:#496277}
 @bottom-left {content:string(section); color:#496277; font:9pt Lato}
}
.ledger{page:appendix}
"""


def render(path, html, title):
    HTML(
        string=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>{style}</style></head><body>{html}</body></html>',
        base_url=str(root),
    ).write_pdf(root / path)


body = markdown.markdown((root / "plan.md").read_text(), extensions=["tables"])
body = body.replace(
    "<p><strong>Scientific and Engineering",
    '<p class="intro"><strong>Scientific and Engineering',
)
body = body.replace(
    "<table>\n<thead>\n<tr>\n<th>Section",
    '<table class="story">\n<thead>\n<tr>\n<th>Section',
)
render("report-plan.pdf", body, "How to present WEPP-Forest 1.0.0 • Editorial plan")
with (root / "ledger.csv").open() as f:
    records = list(csv.DictReader(f))
by_id = {row["id"]: row for row in records}
if len(by_id) != len(records) or len(records) != 275:
    raise ValueError("Expected 275 distinct Forest appendix entries")
for row in records:
    if (
        not all(row[key].strip() for key in ("source_file", "inspection_cue"))
        or int(row["line"]) < 1
    ):
        raise ValueError(f"Missing inspection details for {row['id']}")


# Only the combined proof contains the targets for references in the text.
def link_entry(match):
    ref = match.group(1)
    if ref not in by_id:
        raise ValueError(f"No Forest entry for {ref}")
    return f'<a href="#item-{ref}">{ref}</a>'


linked = re.sub(r"<strong>([HTPN]?\d{3})</strong>", link_entry, body)
linked = linked.replace(
    "<strong>Forest ledger</strong>", '<a href="#ledger">Forest ledger</a>'
)
groups = {}
for row in records:
    ref = row["id"]
    if ref.startswith("H"):
        year = int(row["date"][:4])
        label = (
            "Early Forest repairs, 2020–2025"
            if year < 2026
            else "Forest repairs, February–August 2026"
            if int(row["date"][5:7]) < 10
            else "Forest repairs, October–December 2026"
        )
    elif ref.startswith("T"):
        label = "Build, reporting and test infrastructure"
    elif ref.startswith("P") or row["classification"] == "precision":
        label = "Numerical and reporting precision"
    elif ref.startswith("N"):
        label = "Uncertain cases and reversals"
    else:
        label = row["topic"]
    groups.setdefault(label, []).append(row)
head = """<div class="ledger" id="ledger"><p class="maphead">Appendix &nbsp; / &nbsp; Historical reference</p>
<h1>What changed in Forest?</h1>
<p><strong>May 2020 through December 16, 2026.</strong> We identified 234 Forest patches that addressed model, input or reporting failures. Some patches corrected several problems. Some problems took several patches to fix.</p>
<img style="max-height:1.22in" src="history.png" alt="98 Forest repair patches through WQbeta6 and 136 after it.">
<p>“Through beta” places a change in the history leading to WQbeta6 revision 2. “After beta” identifies later Forest work. Neither label establishes what shipped in Rust. Entries 001–144 retain their original numbers. H covers earlier repairs and 145 covers a later channel fix.</p>
<p class="meta"><strong>Finding the code.</strong> The shaded notes give the historical file, line and operation. “Before” refers to the file immediately before the dated change. “After” points to an added correction or check. In other versions, search for the named routine or variable. Select an entry number to return to this index.</p>
<nav class="map">"""
for i, (title, rows) in enumerate(groups.items()):
    head += f'<a href="#g{i}">{title} &nbsp; · &nbsp; {len(rows)}</a>'
head += '<a href="#notes">Open finding, ratings and coverage</a></nav>'
kind = {
    "repair": "Repair",
    "mixed": "Repair + other changes",
    "tooling-fix": "Tool or evidence fix",
    "precision": "Precision",
    "reversal": "Reversal",
    "possible": "Uncertain",
}
for i, (title, rows) in enumerate(groups.items()):
    head += f'<h2 id="g{i}">{title}</h2>'
    if title.startswith("Impoundments"):
        head += '<p class="meta">These entries describe Forest pond behavior. Rust 1.0.0 does not provide executable pond routing.</p>'
    if title.startswith("Uncertain"):
        head += '<p class="meta">These records explain why certain changes were excluded from the repair total.</p>'
    for x in rows:
        ref = x["id"]
        pre = x["ancestry"].startswith("Before")
        where = "Through beta" if pre else "After beta"
        rating = (
            ""
            if x["original_severity"] == "Unrated"
            else " &nbsp; · &nbsp; " + x["original_severity"] + " impact"
        )
        headline = (
            x["topic"]
            if x["topic"] != title
            else "Forest "
            + ("precision change" if x["classification"] == "precision" else "repair")
        )
        if x["topic"] == title:
            headline = x["problem_or_context"]
        head += f'<article id="item-{ref}"><p class="info"><a href="#ledger" class="ref">{ref}</a> {x["date"]} &nbsp; · &nbsp; {where} &nbsp; · &nbsp; {kind[x["classification"]]}{rating}</p>'
        head += f"<h3>{escape(headline)}</h3>"
        if x["topic"] != title:
            head += f"<p>{escape(x['problem_or_context'])}</p>"
        head += f'<p><strong>Change.</strong> {escape(x["change"])}</p><p class="basis">{escape(x["evidence_or_limit"])}</p>'
        side = {"prior": "Before", "revised": "After"}[x["source_version"]]
        head += f'<div class="trace"><strong>{escape(x["source_file"])} &nbsp; · &nbsp; {side} &nbsp; · &nbsp; line {int(x["line"])}</strong>{escape(x["inspection_cue"])}</div></article>'
head += """
<h2 id="notes">Open finding, ratings and coverage</h2>
<h3>Open · Breakpoint rainfall times</h3>
<p>Forest checked time order when rainfall increased. When the cumulative rain stayed level, the reader could accept a repeated time or subtract time from a storm. After 3.6 mm at 00:30 and a dry interval to 00:45, an unchanged value at 00:15 cut the reported 45 minutes to 15. Repeating 00:45 passed as well. Both should fail. A later increase to 5.6 mm at 01:00 is valid.</p>
<p>The historical test measured duration and total rain only. It did not measure runoff or erosion. The December 16 addendum documented this as open in Forest. It is excluded from repair totals.</p>
<div class="trace"><strong>src/brkpt.for &nbsp; · &nbsp; December 16 review &nbsp; · &nbsp; lines 75–97</strong>In BRKPT, follow dtime when the increment drain is zero. Only rising pptcum reaches the time-order check, yet both paths update stmdur.</div>
<h3 style="margin-top:13pt">How to read the ratings</h3>
<p>The previous ledger rated 142 repairs. A high rating (66) indicates a stop, lost treatment or flow, or a large documented scientific consequence. Moderate (63) covers meaningful but bounded errors or incomplete evidence of downstream impact. Low (13) covers small or localized consequences. Two additional precision changes were rated low. A bundled repair takes the strongest supported rating. An unrated entry has no original assessment.</p>
<p>Impact is conditional on the specific trigger. It does not measure frequency, and dates identify patches rather than the age of a defect. The wind-height correction in <a href="#item-067">067</a> is also documented in the September 2024 upstream release. No general claim about other branches, upstream responsibility or discovery priority follows.</p>
<h3>How the totals reconcile</h3>
<p>The audit follows all 830 reachable commits from the initial Forest repository through the December 16 cutoff. It covers both parents of merges, including earlier Lake Tahoe sources. There were 98 integrations, 421 supporting records, 36 feature changes, 210 repair entries, 24 mixed repairs, 29 tool or evidence corrections, four precision changes, four uncertain cases and four reversals. No additional merge-only repair was identified.</p>
<p>Numerical effects are historical case reports unless the plan labels a new comparison. The original beta and Rust software differ in more ways than a single repair. Readers should use the case descriptions, triggers, units and controls to decide what to check in a project.</p>
</div>"""
render(
    "forest-ledger.pdf",
    head,
    "Forest repair history • Reader appendix for WEPP-Forest 1.0.0",
)
render(
    "review.pdf",
    linked + head,
    "WEPP-Forest 1.0.0 • Reader plan and full Forest repair history",
)
