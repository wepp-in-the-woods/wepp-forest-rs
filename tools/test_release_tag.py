from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from release_candidate import available_tag


class ReleaseTag(unittest.TestCase):
    def test_first_free_date_in_source_snapshot(self):
        day = date(2026, 12, 31)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for code in ("261231", "270101", "270102"):
                self.assertEqual(available_tag(day, directory), code)
                (directory / f"wepp_forest_rs_{code}_release_notes.md").touch()

    def test_only_designated_reissues_keep_role_names(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "wepp_forest_rs_261219_release_notes.md").touch()
            day = date(2026, 12, 19)
            self.assertEqual(available_tag(day, directory, "1.2.2"), "261219")
            self.assertEqual(available_tag(day, directory, "1.3.0"), "261219")
            self.assertEqual(available_tag(day, directory, "1.3.1"), "261220")
