"""Exercise release record checks with disposable reports built from the templates."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from lint_release_notes import ROOT, SUFFIX, check_report, lint


class ReleaseNotes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        tag = "wepp_forest_rs_010101"
        templates = ROOT / "docs/release-notes/templates"
        self.report = self.root / "docs/release-notes" / tag
        for dest in (self.report, self.report.parent / "templates"):
            shutil.copytree(templates, dest, ignore=shutil.ignore_patterns("build"))
        for name in ("metadata.tex", "sections.tex", "change-register.csv"):
            path = self.report / name
            path.write_text(path.read_text().replace("YYMMDD", tag[-6:]).replace("X.Y.Z", "0.1.0")
                            .replace("RN-EXAMPLE", "RN-01"))
        self.path = self.report / "publication-manifest.json"
        self.manifest = json.loads(self.path.read_text().replace("YYMMDD", tag[-6:]))
        targets = ["x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc"]
        self.manifest.update(package_version="0.1.0", model_source_identity="a" * 40, targets=targets)
        summary = (ROOT / "release/_release_notes_template.md").read_text()
        self.summary = summary.replace(" (required)", "").replace("<version>", "0.1.0")
        self.summary += "\n" + "a" * 40 + "\n\n| Role | Target | SHA-256 |\n| --- | --- | --- |\n"
        for target, digit in zip(targets, "bc", strict=True):
            extension = ".exe" if "windows" in target else ""
            for role in ("", "_hill"):
                self.manifest["binary_sha256"][f"{target}/{tag}{role}{extension}"] = digit * 64
            self.summary += f"| Pair | `{target}` | `{digit * 64}` |\n"
        self.path.write_text(json.dumps(self.manifest))

    def check(self):
        self.path.write_text(json.dumps(self.manifest))
        check_report(self.report, self.summary)

    def test_draft_layout(self):
        main = self.report / "main.tex"
        main.write_text(main.read_text().replace("lmodern", "tgpagella"))
        with self.assertRaisesRegex(ValueError, "templates/main.tex"):
            self.check()

    def test_displayed_package_version(self):
        meta = self.report / "metadata.tex"
        meta.write_text(meta.read_text().replace("0.1.0", "1.0.0"))
        with self.assertRaisesRegex(ValueError, "PackageVersion"):
            self.check()

    def test_report_identity(self):
        self.check()
        self.manifest["model_source_identity"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "source commit"):
            self.check()

    def test_target_and_role_coverage(self):
        hashes = self.manifest["binary_sha256"]
        first = next(iter(hashes))
        hashes[first] = "0" * 64
        with self.assertRaisesRegex(ValueError, "role hashes"):
            self.check()
        self.manifest["binary_sha256"] = {key: value for key, value in hashes.items()
                                          if key.split("/")[0] != first.split("/")[0]}
        with self.assertRaisesRegex(ValueError, "target"):
            self.check()

    def test_wrong_target_in_summary(self):
        self.summary = self.summary.replace("x86_64-pc-windows-msvc", "wrong-target")
        with self.assertRaisesRegex(ValueError, "target digests"):
            self.check()

    def test_draft_cannot_claim_approval(self):
        # Keep this case usable when an approved manifest supersedes the draft.
        if self.manifest["publication_status"] != "draft":
            self.skipTest("candidate report has since been issued")
        self.manifest["approval_record"] = "unreviewed"
        with self.assertRaisesRegex(ValueError, "draft contains"):
            self.check()
        self.manifest["publication_status"] = "approved"
        with self.assertRaisesRegex(ValueError, "publication status"):
            self.check()

    def test_change_register(self):
        register = self.report / "change-register.csv"
        lines = register.read_text().splitlines()
        for text in (lines[:-1], lines + lines[-1:], lines[:1] + [lines[1].split(",")[0]]):
            register.write_text("\n".join(text) + "\n")
            with self.assertRaisesRegex(ValueError, "register"):
                self.check()

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("pandoc", "uk2us", "markdown-doc")),
                         "full release-note tools required")
    def test_scientific_abstract(self):
        sections = self.report / "sections.tex"
        sections.write_text("\\begin{abstract}\nRunoff was 5 mm.\n\\end{abstract}\n" + sections.read_text())
        record = self.report / "README.md"
        record.write_text(self.summary)
        path = self.root / "release" / (self.report.name + SUFFIX)
        path.parent.mkdir()
        (self.root / "change-log.md").write_text(f"[Abstract](release/{path.name})\n")
        abstract = ("# WEPP-Forest 0.1.0\n\n## Abstract\n\nRunoff was 5 mm.\n\n"
                    f"[Report](../docs/release-notes/{self.report.name}/README.md)\n")
        path.write_text(abstract)
        self.assertEqual(lint(self.root, [], canonical=True), [])
        path.write_text(abstract.replace("5 mm", "6 mm"))
        with self.assertRaisesRegex(ValueError, "differs from the report abstract"):
            lint(self.root, [])
        path.write_text(abstract)
        record.write_text(self.summary.replace("b" * 64, "d" * 64))
        with self.assertRaisesRegex(ValueError, "target digests"):
            lint(self.root, [])

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("pandoc", "uk2us", "markdown-doc")),
                         "full release-note tools required")
    def test_template_order(self):
        source = ROOT / "release"
        folder = self.root / "release"
        folder.mkdir()
        shutil.copy(ROOT / "docs/release-checklist.md", self.root / "docs")
        shutil.copy(source / "_release_notes_template.md", folder)
        summary = folder / (self.report.name + SUFFIX)
        (self.root / "change-log.md").write_text(f"[Notes](release/{summary.name})\n")
        summary.write_text(self.summary)
        self.assertEqual(lint(self.root, [self.report.name], canonical=True), [])
        summary.write_text(self.summary + "\n## Validation\n")
        errors = lint(self.root, [self.report.name], canonical=True)
        self.assertTrue(any("template order" in e for e in errors), errors)
