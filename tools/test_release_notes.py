"""Exercise release record checks with disposable copies of the candidate."""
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
        tag = "wepp_forest_rs_261215"
        source = ROOT / "docs/release-notes"
        self.report = self.root / "docs/release-notes" / tag
        shutil.copytree(source / tag, self.report, ignore=shutil.ignore_patterns("build"))
        shutil.copytree(source / "templates", self.report.parent / "templates",
                        ignore=shutil.ignore_patterns("build"))
        self.summary = (ROOT / "release" / (tag + SUFFIX)).read_text()
        self.path = self.report / "publication-manifest.json"
        self.manifest = json.loads(self.path.read_text())

    def check(self):
        self.path.write_text(json.dumps(self.manifest))
        check_report(self.report, self.summary)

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
    def test_template_order(self):
        source = ROOT / "release"
        folder = self.root / "release"
        folder.mkdir()
        shutil.copy(ROOT / "change-log.md", self.root)
        shutil.copy(source / "_release_notes_template.md", folder)
        summary = folder / (self.report.name + SUFFIX)
        summary.write_text(self.summary + "\n## Validation\n")
        errors = lint(self.root, [self.report.name], canonical=True)
        self.assertTrue(any("template order" in e for e in errors), errors)
