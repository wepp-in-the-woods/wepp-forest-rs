#!/usr/bin/env python3
"""Lint Forest release sidecars and reader-facing LaTeX reports without modifying them."""

# Adapted from Roger Lew's wepp-forest tools/lint_release_notes.py at 1a86cb0d4.
import argparse
import csv
import hashlib
from datetime import date
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIX = "_release_notes.md"
REPORT_SECTIONS = tuple(
    re.findall(
        r"^\\section\{([^{}]+)\}",
        (ROOT / "docs/release-notes/templates/sections.tex").read_text(),
        re.MULTILINE,
    )
)
if not REPORT_SECTIONS:
    raise ValueError(
        "No canonical report sections in docs/release-notes/templates/sections.tex"
    )


def strings(node):
    """Yield visible prose, including link labels and figure captions."""
    if isinstance(node, list):
        for item in node:
            yield from strings(item)
    elif isinstance(node, dict):
        kind = node.get("t")
        content = node.get("c", [])
        if kind == "Str":
            yield content
        elif kind in {"Code", "CodeBlock", "Math", "RawInline", "RawBlock"}:
            return
        elif kind in {"Image", "Link"}:
            yield from strings(content[1])
        elif kind == "Div" and "thebibliography" in content[0][1]:
            return  # Preserve the spelling of published reference titles.
        elif kind is None:
            for value in node.values():
                yield from strings(value)
        else:
            yield from strings(content)


def parse(path, strict=False):
    return json.loads(
        subprocess.check_output(
            [
                "pandoc",
                *(["--fail-if-warnings"] if strict else []),
                "--from",
                "gfm" if path.suffix == ".md" else "latex",
                "--to",
                "json",
                path.name,
            ],
            cwd=path.parent,
            text=True,
        )
    )


def prose_words(text):
    for token in text.split():
        if any(c in token for c in "/_@\\") or re.search(r"\w\.\w", token):
            continue
        yield from re.findall(r"\b[A-Za-z]+(?:-[A-Za-z]+)*\b", token)


def collect(document, path, locations):
    section = "front matter"
    headings = []
    for block in [document["meta"], *document["blocks"]]:
        if block.get("t") == "Header":
            level, _, title = block["c"]
            section = " ".join(strings(title))
            headings.append((level, section))
        for token in strings(block):
            for word in prose_words(token):
                locations[word].add(f"{path} [{section}]")
    return headings


def spelling(locations):
    words = sorted(locations)
    if not words:
        return []
    converted = subprocess.check_output(
        ["uk2us"], input="\n".join(words) + "\n", text=True
    )
    findings = []
    for word, replacement in zip(words, converted.splitlines(), strict=True):
        if word.lower() in {"tonne", "tonnes"}:
            replacement = "metric ton" + ("s" if word.lower().endswith("s") else "")
        # Optional hyphenation alone does not indicate non-US spelling.
        if word.replace("-", "") == replacement.replace("-", ""):
            continue
        for location in sorted(locations[word]):
            findings.append(f"{location}: use '{replacement}' for '{word}'")
    return findings


def markdown_lint(paths, root):
    args = ["markdown-doc", "lint", "--no-ignore", "--format", "json"]
    for path in paths:
        args.extend(["--path", str(path)])
    result = subprocess.run(args, cwd=root, text=True, capture_output=True, check=False)
    if not result.stdout.strip():
        raise ValueError(result.stderr.strip() or "markdown-doc returned no report")
    report = json.loads(result.stdout)
    errors = []
    if report["summary"]["files_scanned"] != len(paths):
        errors.append(
            f"markdown-doc scanned {report['summary']['files_scanned']} of {len(paths)} sidecars"
        )
    for finding in report["findings"]:
        print(json.dumps(finding, ensure_ascii=False), file=sys.stderr)
    if result.returncode or report["summary"]["errors"]:
        errors.append("markdown-doc lint failed: " + result.stderr.strip())
    return errors


def check_report(report, record):
    """Cross-check report records. Actual approval stays with the release owner."""
    tag = report.name
    for filename in ("main.tex", "metadata.tex", "sections.tex", "references.tex",
                     "publication-review.md", "change-register.csv", "publication-manifest.json"):
        if not (report / filename).is_file():
            raise ValueError(f"{tag}: missing {filename}")
    data = json.loads((report / "publication-manifest.json").read_text())
    meta = (report / "metadata.tex").read_text().replace(r"\_", "_")
    revision = data["document_revision"]
    if (data["schema"] != "wepp-release-notes-v1" or data["release_tag"] != tag
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*(?:-draft)?", revision)
            or data["pdf_filename"] != f"{tag}_release-notes-r{revision}.pdf"
            or r"\newcommand{\DocumentRevision}{" + revision + "}" not in meta
            or tag not in meta):
        raise ValueError(f"{tag}: inconsistent release or document identity")
    commit = data["model_source_identity"]
    if (not re.fullmatch("[0-9a-f]{40}", commit) or commit not in record
            or not data["package_version"] or data["package_version"] not in record):
        raise ValueError(f"{tag}: source commit or package version differs from build record")
    binaries = data["binary_sha256"]
    targets = {key.split("/")[0] for key in binaries}
    if (targets != set(data["targets"]) or len(targets) != len(data["targets"])
            or not targets or not all(targets)):
        raise ValueError(f"{tag}: unknown or missing native target")
    expected = set()
    digests = {}
    for target in targets:
        extension = ".exe" if "windows" in target else ""
        pair = [f"{target}/{tag}{role}{extension}" for role in ("", "_hill")]
        expected.update(pair)
        value = binaries.get(pair[0], "")
        digests[target] = value
        if (not re.fullmatch("[0-9a-f]{64}", value) or value != binaries.get(pair[1])):
            raise ValueError(f"{tag}: check role hashes for {target}")
    if set(binaries) != expected:
        raise ValueError(f"{tag}: unexpected role name")
    listed = dict(re.findall(r"^\|[^|]+\| `([^`]+)` \| `([0-9a-f]{64})` \|$", record, re.M))
    if listed != digests:
        raise ValueError(f"{tag}: target digests differ from Markdown table")
    status = data["publication_status"]
    draft = revision.endswith("-draft")
    if status != ("draft" if draft else "approved") or draft != ("DRAFT" in meta):
        raise ValueError(f"{tag}: inconsistent publication status")
    if draft:
        template_main = report.parent / "templates/main.tex"
        if (report / "main.tex").read_text() != template_main.read_text():
            raise ValueError(f"{tag}: use templates/main.tex unchanged for the report layout")
        if r"\newcommand{\PackageVersion}{" + data["package_version"] + "}" not in meta:
            raise ValueError(f"{tag}: PackageVersion in metadata.tex differs from the manifest")
        if any(data[k] is not None for k in ("approval_record", "approved_on", "pdf_sha256")):
            raise ValueError(f"{tag}: draft contains approval or issued PDF fields")
    else:
        if not data["approval_record"] or not data["approved_on"] or not data.get("reviewed_draft_revision"):
            raise ValueError(f"{tag}: missing approval record")
        date.fromisoformat(data["approved_on"])
        if hashlib.sha256((report / data["pdf_filename"]).read_bytes()).hexdigest() != data["pdf_sha256"]:
            raise ValueError(f"{tag}: issued PDF checksum mismatch")
    register = report / "change-register.csv"
    template = report.parent / "templates/change-register.csv"
    with register.open(newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != template.read_text().splitlines()[0].split(","):
            raise ValueError(f"{tag}: unexpected change register columns")
        ids = set()
        text = (report / "sections.tex").read_text()
        for row in rows:
            key = row["change_id"]
            if (None in row or any(not value or not value.strip() for field, value in row.items()
                                   if field != "omission_or_grouping_rationale")
                    or key in ids or key == "RN-EXAMPLE" or key not in text):
                raise ValueError(f"{tag}: check change register line {rows.line_num}")
            ids.add(key)
        if not ids or set(re.findall(r"\bRN-[0-9]+\b", text)) - ids:
            raise ValueError(f"{tag}: report changes missing from register")


def check_abstract(report, document, abstract):
    """The dated summary carries the report abstract and a link to the report."""
    blocks = document["blocks"]
    if (len(blocks) < 4 or [b["t"] for b in blocks[:2]] != ["Header", "Header"]
            or blocks[0]["c"][0] != 1 or blocks[1]["c"][0] != 2
            or list(strings(blocks[1])) != ["Abstract"]):
        raise ValueError(f"{report.name}: expected a title and Abstract heading")
    link = blocks[-1]
    if (link["t"] != "Para" or len(link["c"]) != 1 or link["c"][0]["t"] != "Link"
            or link["c"][0]["c"][2][0] != f"../docs/release-notes/{report.name}/README.md"):
        raise ValueError(f"{report.name}: missing link to the scientific report")
    paragraphs = [list(strings(block)) for block in blocks[2:-1]]
    if not any(paragraphs) or paragraphs != [list(strings(block)) for block in abstract["c"]]:
        raise ValueError(f"{report.name}: Markdown differs from the report abstract")


def lint(root, tags, canonical=False):
    release = root / "release"
    reports = root / "docs/release-notes"
    if not tags:
        tags = sorted(
            {p.name.removesuffix(SUFFIX) for p in release.glob("wepp_forest_rs_*" + SUFFIX)
             if p.name != "wepp_forest_rs_unreleased" + SUFFIX}
            | {p.name for p in reports.glob("wepp_forest_rs_*") if p.is_dir()}
        )
    if not tags:
        raise ValueError("No release notes found")
    paths = []
    for tag in dict.fromkeys(tags):
        if not re.fullmatch(r"wepp_forest_rs_[0-9]{6}", tag):
            raise ValueError(f"Invalid release tag: {tag}")
        path = release / (tag + SUFFIX)
        if not path.is_file():
            raise ValueError(f"Missing release note: {path}")
        paths.append(path)
    errors = markdown_lint(paths, root)
    ledger = (root / "change-log.md").read_text()
    locations = defaultdict(set)
    for path in paths:
        if f"](release/{path.name})" not in ledger:
            errors.append(f"{path.name}: missing change-log link")
        summary = parse(path)
        headings = collect(summary, path.relative_to(root), locations)
        report = reports / path.name.removesuffix(SUFFIX)
        main = report / "main.tex"
        document = parse(main, strict=True) if main.is_file() else None
        if document and "abstract" in document["meta"]:
            check_abstract(report, summary, document["meta"]["abstract"])
            record = (report / "README.md").read_text()
            check_report(report, record)
            version = json.loads((report / "publication-manifest.json").read_text())["package_version"]
            if version not in list(strings(summary["blocks"][0])):
                errors.append(f"{path.name}: abstract title must identify version {version}")
        else:
            required = re.findall(
                r"^## (.+?) \(required\)\s*$",
                (release / "_release_notes_template.md").read_text(),
                re.MULTILINE,
            )
            if not required:
                raise ValueError("No required sections in Markdown release template")
            titles = [h for level, h in headings if level == 2]
            for title in required:
                if title not in titles:
                    errors.append(f"{path.name}: missing required Markdown section '{title}'")
            if [h for h in titles if h in required] != required:
                errors.append(f"{path.name}: required sections must occur once in template order")
            if not canonical and not report.exists():
                continue
            check_report(report, path.read_text())
        tex = re.sub(r"(?<!\\)%.*", "", main.read_text())
        for command in (r"\maketitle", r"\tableofcontents"):
            if not re.search(re.escape(command) + r"(?![A-Za-z])", tex):
                errors.append(f"{main.relative_to(root)}: missing canonical {command}")
        headings = collect(document, main.relative_to(root), locations)
        if [h for level, h in headings if level == 1] != list(REPORT_SECTIONS):
            errors.append(f"{main.relative_to(root)}: expected canonical section order: "
                          + ", ".join(REPORT_SECTIONS))
    return errors + spelling(locations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "tags",
        nargs="*",
        metavar="wepp_forest_rs_YYMMDD",
        help="release tags (default: all sidecars)",
    )
    parser.add_argument(
        "--canonical",
        action="store_true",
        help="require the canonical Markdown and LaTeX sections",
    )
    args = parser.parse_args()
    missing = [
        tool for tool in ("markdown-doc", "pandoc", "uk2us") if not shutil.which(tool)
    ]
    if missing:
        parser.exit(2, "Missing release-note lint tools: " + ", ".join(missing) + "\n")
    try:
        errors = lint(ROOT, args.tags, args.canonical)
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"Release-note lint could not complete: {exc}\n")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print("Release-note lint passed.")


if __name__ == "__main__":
    main()
