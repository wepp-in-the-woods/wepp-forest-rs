"""Bounded checks for the paired routing diagnostic. Full grid runs stay manual."""
import csv
import io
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
        with self.assertRaisesRegex(ValueError, "changed hillslope"):
            storm.compare(self.root, 10, spacing=True)

    def test_launcher_uses_validated_watershed_settings(self):
        watershed = self.root / "pw0.run.toml"
        watershed.touch()
        hill = storm.ROOT / "examples/run-files/p1.run.toml"
        args = ["short_storm.py", str(watershed), str(hill)]
        for seconds, spacing, output in [(10, False, "short_storm"), (30, True, "extra run")]:
            dest = self.root / output
            calls = []

            def build(revision, step, *, spacing):
                calls.append((step, spacing))
                return f"diagnostic{step}", "key"

            def read(command, **kwargs):
                if command[0] == "git":
                    return "HEAD"
                self.assertEqual(command, ["diagnostic600", watershed.resolve()])
                return f"{seconds}\0{str(spacing).lower()}\0{output}".encode()

            def run(command, *, cwd, env, stdout, check):
                self.assertEqual(command[1:], [watershed.resolve(), hill.resolve()])
                stdout.write("year,day,peak_s\n2024,1,0\n")
                (cwd / "arrivals.csv").write_text("header\n")

            with patch("sys.argv", args), patch("sys.stdout", new_callable=io.StringIO), \
                    patch.object(storm, "build", build), \
                    patch.object(storm.subprocess, "check_output", read), \
                    patch.object(storm.subprocess, "run", run):
                storm.main()
            expected = [(600, False), (seconds, False)]
            if spacing:
                expected.append((seconds, True))
            self.assertEqual(calls, expected)
            self.assertTrue((dest / "comparison.csv").exists())
            self.assertEqual((dest / "spacing.csv").exists(), spacing)
            self.assertIn(f"seconds={seconds} check_spacing={str(spacing).lower()}",
                          (dest / "run.txt").read_text())

    def test_flags_cannot_override_the_watershed(self):
        for option in (["--seconds", "5"], ["--check-spacing"], ["--no-check-spacing"],
                       ["-o", "old"], ["--output", "old"]):
            args = ["short_storm.py", "pw0.run.toml", "p1.run.toml", *option]
            with self.subTest(option=option), patch("sys.argv", args), \
                    patch("sys.stderr", new_callable=io.StringIO) as stderr, \
                    self.assertRaises(SystemExit) as error:
                storm.main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn("unrecognized arguments", stderr.getvalue())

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
