"""Bounded checks for the paired routing diagnostic. Full grid runs stay manual."""
import csv
import filecmp
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import short_storm as storm


class ShortStorm(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_private_grid_and_pass_signature(self):
        for name in ("src", "third_party"):
            shutil.copytree(storm.ROOT / name, self.root / name)
        storm.configure(self.root, 10)
        self.assertIn("STEP_SECONDS: usize = 10;", (self.root / "src/pass_day.rs").read_text())
        parser = self.root / "third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp"
        self.assertIn("DIAG0010", (parser / "mod.rs").read_text())
        self.assertIn("DIAG0010", (self.root / "src/continuous/hbp.rs").read_text())
        self.assertIn("rows.chunks_exact(360)", (parser / "payload_validator.rs").read_text())
        self.assertIn("[[f64; 6]; 8640]", (parser / "types.rs").read_text())

    def test_spatial_control_changes_only_cell_limit(self):
        for name in ("src", "third_party"):
            shutil.copytree(storm.ROOT / name, self.root / name)
        double = self.root / "spatial"
        for name in ("src", "third_party"):
            shutil.copytree(self.root / name, double / name)
        storm.configure(self.root, 10)
        storm.configure(double, 10, spacing=True)
        path = Path("src/channel.rs")
        base = (self.root / path).read_text()
        self.assertIn("const MAX_CELLS: usize = 101;", base)
        self.assertEqual((double / path).read_text(), base.replace(
            "MAX_CELLS: usize = 101;", "MAX_CELLS: usize = 2 * 101;"))
        (double / path).write_text(base)
        for name in ("src", "third_party"):
            self.assertEqual(storm.subhourly.source_digest(self.root / name),
                             storm.subhourly.source_digest(double / name))

    def test_spacing_requires_identical_fine_arrivals(self):
        for folder, peak in [("10", 25), ("10-double", 26)]:
            d = self.root / folder
            d.mkdir()
            (d / "peaks.csv").write_text(f"year,day,peak_m3_s\n2024,366,{peak}\n")
            (d / "arrivals.csv").write_text("same\n")
        storm.compare(self.root, 10, spacing=True)
        with (self.root / "spacing.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream)), [
                ["year", "day", "peak_m3_s_standard", "peak_m3_s_double"],
                ["2024", "366", "25", "26"]])
        (self.root / "10-double/arrivals.csv").write_text("diff\n")
        # These same-size writes can share an mtime. Each comparison
        # represents a separate diagnostic invocation with a fresh cache.
        filecmp.clear_cache()
        with self.assertRaisesRegex(ValueError, "changed hillslope"):
            storm.compare(self.root, 10, spacing=True)

    def test_short_storm_default_and_opt_in_spacing(self):
        deck = storm.ROOT / "examples/run-files"
        args = ["short_storm.py", str(deck / "pw0.run.toml"), str(deck / "p1.run.toml")]
        for flag in ([], ["--check-spacing"]):
            dest = self.root / ("spatial" if flag else "default")
            calls = []

            def build(revision, step, *, spacing):
                calls.append((step, spacing))
                return "diagnostic", "key"

            def run(command, *, cwd, env, stdout, check):
                stdout.write("year,day,peak_s\n2024,1,0\n")
                (cwd / "arrivals.csv").write_text("header\n")

            with patch("sys.argv", args + flag + ["-o", str(dest)]), \
                    patch.object(storm, "build", build), \
                    patch.object(storm.subprocess, "check_output", return_value="HEAD"), \
                    patch.object(storm.subprocess, "run", run):
                storm.main()
            self.assertEqual(calls, [(600, False), (10, False)] + ([(10, True)] if flag else []))
            self.assertTrue((dest / "comparison.csv").exists())
            self.assertEqual((dest / "spacing.csv").exists(), bool(flag))

    def test_delivery_across_right_edge_and_midnight(self):
        header = "hill,year,day,end_s,m3,k1,k2,k3,k4,k5\n"
        coarse = self.root / "coarse.csv"
        fine = self.root / "fine.csv"
        coarse.write_text(header + "1,2024,60,86400,9,1,2,3,4,5\n1,2024,61,600,1,0,0,0,0,0\n")
        rows = ("1,2024,60,86390,6,1,2,0,4,0\n1,2024,60,86400,3,0,0,3,0,5\n"
                "1,2024,61,10,1,0,0,0,0,0\n")
        fine.write_text(header + rows)
        self.assertEqual(storm.check_delivery(coarse, fine, 10), [0.]*6)
        for altered in (rows.replace(",0,5\n", ",5,0\n"), rows.replace(",10,", ",610,"),
                        rows.split("1,2024,61")[0], rows.replace(",6,", ",nan,")):
            fine.write_text(header + altered)
            with self.assertRaises(ValueError):
                storm.check_delivery(coarse, fine, 10)

    def test_daily_join_rejects_unmatched_dates(self):
        for step, day in [(600, 60), (10, 61)]:
            folder = self.root / str(step)
            folder.mkdir()
            (folder / "peaks.csv").write_text(f"year,day,peak_s\n2024,{day},0\n")
        with self.assertRaisesRegex(ValueError, "calendars"):
            storm.compare(self.root, 10)
        (self.root / "10/peaks.csv").write_text("year,day,peak_s\n2024,60,10\n")
        storm.compare(self.root, 10)
        with (self.root / "comparison.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream)), [
                ["year", "day", "peak_s_600s", "peak_s_10s"], ["2024", "60", "0", "10"]])


if __name__ == "__main__":
    unittest.main()
