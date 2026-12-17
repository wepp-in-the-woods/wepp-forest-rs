"""Exercise the separate diagnostic CLI with a complete one-year McKenzie input."""
import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import subhourly

ROOT = subhourly.ROOT
DECK = ROOT / "diagnostics/hillslopes/disturbed/p4-one-year/p4.run"


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


class Subhourly(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def probe(self, minutes, name, deck=DECK, success=True):
        out = self.work / name
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "tools/subhourly.py", deck,
             "--minutes", str(minutes), "-o", out],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return out, result.stderr

    def test_reaggregate_and_preserve_history(self):
        deck = subhourly.control(DECK, self.work)
        baseline = subprocess.check_output(
            ["cargo", "run", "--quiet", "--release", "--locked", "--bin",
             "wepp-forest-rs", "--", "run", deck], cwd=ROOT
        )
        peaks = []
        for minutes in [60, 15, 5, 1]:
            out, _ = self.probe(minutes, str(minutes), deck if minutes == 60 else DECK)
            self.assertEqual((out / "hourly.csv").read_bytes(), baseline)
            days = rows(out / "comparison.csv")
            self.assertEqual(len(days), 366)
            (storm,) = [d for d in days if d["method"] == "refined"]
            self.assertEqual((storm["year"], storm["julian_day"]), ("2000", "261"))
            intervals = rows(out / "intervals.csv")
            self.assertEqual([int(r["start_min"]) for r in intervals], list(range(0, 1440, minutes)))
            rates = [float(r["rate_mm_h"]) for r in intervals]
            peaks.append(max(rates))
            self.assertEqual(peaks[-1], float(storm["peak_mm_h"]))
            mass = math.fsum(float(r["export_kg_m"]) for r in intervals)
            net = math.fsum(float(r["detachment_kg_m"]) - float(r["deposition_kg_m"])
                            for r in intervals)
            tolerance = len(intervals) * sys.float_info.epsilon
            for actual, expected in [(mass, net), (mass, float(storm["export_kg_m"])),
                                     (math.fsum(rates)*minutes/60, float(storm["runoff_mm"]))]:
                self.assertTrue(math.isclose(actual, expected, rel_tol=tolerance))
            if minutes == 60:
                self.assertEqual(storm["export_kg_m"], storm["hourly_export_kg_m"])
        self.assertEqual(peaks, sorted(peaks))
        self.assertGreater(peaks[2], peaks[0])

    def test_bad_step_and_existing_destination(self):
        output, _ = self.probe(7, "out", success=False)
        self.assertFalse(output.exists())
        output.mkdir()
        sentinel = output / "keep"
        sentinel.write_text("existing")
        self.probe(5, "out", success=False)
        self.assertEqual(sentinel.read_text(), "existing")

    def test_daily_balance_is_rejected_without_partial_results(self):
        deck = subhourly.control(DECK, self.work)
        deck.write_text(deck.read_text().replace('water_balance = "hourly"', 'water_balance = "daily"'))
        out, msg = self.probe(5, "daily", deck, success=False)
        self.assertIn("hourly balance", msg)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
