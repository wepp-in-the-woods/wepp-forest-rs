import csv
import io
from pathlib import Path
import tempfile
import unittest

from replay_wq import compare, key


class PairedLedgers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "native.csv"
        fields = ("applied wet dry fixation gas decay harvest sediment lateral_out "
                  "bottom burial lateral_in tile").split()
        self.native = [
            dict.fromkeys(fields, 0) | dict(
                ofe=plane, year=2000, month=2, day=day, species=1, area_ha=plane,
                opening=20.*plane-day, closing=20.*plane-day-1, runoff=plane)
            for plane in (2, 3) for day in (29, 28)
        ]
        self.rust = {key(row): dict(row, runoff=row["runoff"]+1) for row in self.native}
        for row in self.rust.values():
            del row["tile"]

    def report(self):
        with self.path.open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.native[0])
            writer.writeheader()
            writer.writerows(self.native)
        peaks, first = io.StringIO(), io.StringIO()
        compare(csv.writer(peaks), "example", self.rust, self.path, csv.writer(first))
        return {(r[5], r[2]): r for r in csv.reader(peaks.getvalue().splitlines())}, list(
            csv.reader(first.getvalue().splitlines()))

    def test_local_totals_endpoints_and_earliest_ties(self):
        peaks, first = self.report()
        self.assertEqual(peaks["2", "runoff"][3:8], ["4.0", "6.0", "2", "2000", "59"])
        self.assertEqual(peaks["3", "runoff"][3:5], ["6.0", "8.0"])
        self.assertEqual(peaks["3", "opening"][3:5], ["32.0", "32.0"])
        self.assertEqual(peaks["3", "closing"][3:5], ["30.0", "30.0"])
        self.assertEqual(len(first), 2)
        self.assertEqual(first[0][3:8], ["runoff", "2", "2", "2000", "59"])

    def test_small_gaps_remain_in_peaks_and_leap_day_is_paired(self):
        self.rust[2, 2000, 59, 1]["dry"] = 1e-7
        self.rust[2, 2000, 60, 1]["tile"] = 0.01
        peaks, first = self.report()
        self.assertEqual(float(peaks["2", "dry"][-1]), 1e-7)
        self.assertFalse(any(row[3] == "dry" for row in first))
        tile, = (row for row in first if row[3] == "tile")
        self.assertEqual(tile[4:8], ["2", "1", "2000", "60"])

    def test_duplicate_missing_and_wrong_area(self):
        self.native.append(self.native[0])
        with self.assertRaisesRegex(AssertionError, "duplicate"):
            self.report()
        self.native.pop()
        self.native[0]["area_ha"] = 10
        with self.assertRaises(AssertionError):
            self.report()
        self.native.pop()
        with self.assertRaisesRegex(AssertionError, "unpaired"):
            self.report()
