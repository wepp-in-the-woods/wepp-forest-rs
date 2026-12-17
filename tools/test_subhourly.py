"""Check the diagnostic CLI on the first year and full history of McKenzie P4."""
import csv
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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
        binary = os.environ.get("WEPP_FOREST_TEST_BIN")
        command = [binary] if binary else [
            "cargo", "run", "--quiet", "--release", "--locked", "--bin", "wepp-forest-rs", "--"
        ]
        baseline = subprocess.check_output(
            [*command, "run", deck], cwd=ROOT, env=subhourly.model_environment()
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

    def test_full_hourly_control_and_mixed_event(self):
        full = DECK.parents[1] / "p4/p4.run"
        out, _ = self.probe(60, "control", full)
        days = rows(out / "comparison.csv")
        self.assertEqual(len(days), 36525)
        # Reaggregating one-minute depths changed the f32 hydraulic
        # input on this mixed event and perturbed the control export.
        (event,) = [r for r in days if (r["year"], r["julian_day"]) == ("2092", "102")]
        self.assertEqual(event["method"], "refined")
        self.assertGreater(float(event["export_kg_m"]), 0)
        for row in days:
            self.assertEqual(row["peak_mm_h"], row["hourly_peak_mm_h"])
            self.assertEqual(row["export_kg_m"], row["hourly_export_kg_m"])

        def mixed_day(directory):
            with (directory / "intervals.csv").open(newline="") as stream:
                return [r for r in csv.DictReader(stream)
                        if (r["year"], r["julian_day"]) == ("2092", "102")]

        refined, _ = self.probe(5, "five", full)
        hours, bins = mixed_day(out), mixed_day(refined)
        self.assertEqual((len(hours), len(bins)), (24, 288))
        self.assertTrue(any(float(r["direct_mm"]) > 0 and float(r["return_mm"]) > 0
                            for r in bins))
        # Both components must close separately, including the return-only tail.
        for h, hour in enumerate(hours):
            block = bins[12*h:12*(h+1)]
            self.assertEqual(len({r["return_mm"] for r in block}), 1)
            for field in ("direct_mm", "return_mm", "net_rain_mm"):
                total = math.fsum(float(r[field]) for r in block)
                self.assertTrue(math.isclose(total, float(hour[field]),
                                             rel_tol=60 * sys.float_info.epsilon), (h, field))

    def test_modified_cache_is_rejected(self):
        with patch.object(subhourly, "BUILD", self.work):
            def stage(name):
                tree = self.work / name
                tree.mkdir()
                (tree / "model.rs").write_text("original")
                return subhourly.cache_source(tree)

            cached = stage("first")
            self.assertEqual(stage("repeat"), cached)
            (cached / "model.rs").write_text("modified")
            with self.assertRaisesRegex(ValueError, "cache changed"):
                stage("altered")
            (cached / "model.rs").write_text("original")
            (cached / "build.rs").write_text("extra")
            with self.assertRaisesRegex(ValueError, "cache changed"):
                stage("extra")

    def test_unset_production_chemistry(self):
        with patch.dict(os.environ, {"WEPP_WQ_CONFIG": "missing", "WEPP_WQ_BUDGET_FILE": "unused"}):
            self.assertFalse(any(k.startswith("WEPP_WQ_") for k in subhourly.model_environment()))
            self.probe(5, "no-chemistry")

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
