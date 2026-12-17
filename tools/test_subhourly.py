"""Check untimed McKenzie P4 and timed Grand Lake outlet diagnostics."""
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

    def baseline(self, deck):
        binary = os.environ.get("WEPP_FOREST_TEST_BIN")
        command = [binary] if binary else [
            "cargo", "run", "--quiet", "--release", "--locked", "--bin", "wepp-forest-rs", "--"
        ]
        return subprocess.check_output(
            [*command, "run", deck], cwd=ROOT, env=subhourly.model_environment()
        )

    def test_reaggregate_and_preserve_history(self):
        deck = subhourly.control(DECK, self.work)
        baseline = self.baseline(deck)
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

    def test_breakpoint_recession_carries_water_and_sediment(self):
        # Same late 25 mm storm as tests/timed_rain.rs, with a dated
        # breakpoint file instead of an explicit rain_events table.
        src = ROOT / "examples/delicate-game"
        deck = self.work / "hill.toml"
        deck.write_text((ROOT / "examples/run-files/p1.run.toml").read_text()
                        .replace("../delicate-game/", str(src) + "/"))
        header = (ROOT / "tests/fixtures/climate/midnight.cli").read_text().splitlines()[:15]
        with (self.work / "p1.cli").open("w") as f:
            print(*header, sep="\n", file=f)
            for i, line in enumerate((src / "p1.cli").read_text().splitlines()[15:380], 1):
                points = {59: ["23.5 0", "24 25"],
                          70: ["1 0", "1.1 10", "2 10", "2.25 25"]}.get(i, [])
                print(*line.split()[:3], len(points), "11 1 180 2 170 -2", file=f)
                for point in points:
                    print(point, file=f)
        reference = self.baseline(deck)
        # Budget::check counts 16 operations per strip. Give the independent
        # CSV sums the same precision scale across 32 strips per source minute.
        hourly_tol = 16 * 32 * 60 * sys.float_info.epsilon
        reports = {}
        for step in (60, 5, 1):
            out, _ = self.probe(step, f"bp{step}", deck)
            self.assertEqual((out / "hourly.csv").read_bytes(), reference)
            days = rows(out / "comparison.csv")
            if step == 60:
                controls = days
            first, dry = days[58:60]
            self.assertEqual((first["method"], dry["method"]), ("routed", "routed"))
            for unit in ("mm", "kg_m"):
                self.assertGreater(float(first[f"closing_mobile_{unit}"]), 0)
                self.assertEqual(first[f"closing_mobile_{unit}"], dry[f"opening_mobile_{unit}"])
            by_day = {}
            for r in rows(out / "intervals.csv"):
                by_day.setdefault(int(r["julian_day"]), []).append(r)
            reports[step] = by_day
            self.assertTrue(all(float(r["net_rain_mm"]) == 0 for r in by_day[60]))
            self.assertGreater(float(dry["export_kg_m"]), 0)
            for day, bins in by_day.items():
                row = days[day-1]
                self.assertEqual(len(bins), 1440 // step)
                self.assertEqual(row["export_kg_m"], row["hourly_export_kg_m"])
                self.assertEqual(max(float(r["rate_mm_h"]) for r in bins), float(row["peak_mm_h"]))
                self.assertEqual(row["hourly_direct_peak_mm_h"],
                                 controls[day-1]["direct_peak_mm_h"])
                self.assertEqual(float(row["direct_peak_mm_h"]),
                                 max(float(r["direct_rate_mm_h"]) for r in bins))
                if step == 60:
                    self.assertEqual(row["peak_mm_h"], row["hourly_peak_mm_h"])
                for r in bins:
                    if (int(r["start_min"]) + step) % 60:
                        self.assertEqual(float(r["return_mm"]), 0)
                    supply = float(r["opening_mobile_kg_m"]) + float(r["detachment_kg_m"])
                    spent = sum(float(r[k]) for k in
                                ("closing_mobile_kg_m", "deposition_kg_m", "export_kg_m"))
                    self.assertTrue(math.isclose(supply, spent, rel_tol=hourly_tol))
        for day, hours in reports[60].items():
            for h, hour in enumerate(hours):
                for step in (5, 1):
                    n = 60 // step
                    block = reports[step][day][h*n:(h+1)*n]
                    for field in ("net_rain_mm", "direct_mm", "return_mm", "export_kg_m",
                                  "detachment_kg_m", "deposition_kg_m"):
                        actual = math.fsum(float(b[field]) for b in block)
                        self.assertTrue(math.isclose(actual, float(hour[field]), rel_tol=hourly_tol),
                                        (day, h, step, field, actual, hour[field]))
        self.assertTrue(all(float(r["net_rain_mm"]) == 0 for r in reports[5][70]
                            if 70 <= int(r["start_min"]) < 120))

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
