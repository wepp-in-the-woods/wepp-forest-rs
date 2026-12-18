"""Small checks of the held-out interval design without USDA data."""
import unittest

import numpy as np
import pandas as pd

import plots


class PlotCheck(unittest.TestCase):
    def test_onset_and_later_runoff_and_velocity_never_set_parameters(self):
        data = pd.DataFrame({
            "Run-on": ["0"] * 6,
            "Time": [0, 3, 5, 6, 8, 9],
            "Precipitation": [80, 80, 120, 120, 0, 0],
            "Runoff": [0, 30, 40, 60, 70, 10],
            "Velocity mean": [np.nan, .05, .1, .2, .2, np.nan],
        })
        original = plots.prepare(data)[0]
        self.assertEqual(original[2:], (50/plots.MM_H, 30/plots.MM_H, 120/plots.MM_H, 180, 240))
        data.loc[2:, ["Runoff", "Velocity mean"]] = 0
        self.assertEqual(plots.prepare(data)[0], original)
        data.loc[1, "Velocity mean"] = np.nan
        self.assertEqual(plots.prepare(data), "no_prior_velocity")
        data.loc[1, "Run-on"] = "rate1"
        self.assertEqual(plots.prepare(data), "runon_or_unknown")

    def test_partial_bin_and_intervals_crossing_bins_conserve_depth(self):
        t = np.array([0, 4, 10, 12, 24, 25])
        curve = np.array([[0, 10, 20, 25], [0, 1, 3, 3]])
        rates = plots.regroup(*curve, 10, t)
        np.testing.assert_allclose(rates, [360, 360, 720, 480, 0])
        self.assertEqual(rates @ np.diff(t) / 3600, 3)

    def test_plateau_keeps_first_tie_and_separate_rounding_sensitivity(self):
        t = np.array([0, 5, 10, 20])
        case = ((10, 20), t, np.array([20, 21, 20, 20]), 0, 1)
        curve = np.array([[0, 10, 20], [0, 20*10/3600, 40.1*10/3600]])
        row = plots.score(("Site", "N", 1, 2011, 1, 1), case, curve)
        self.assertEqual(row["obs_s"], 5)
        self.assertEqual(row["dt600_s"], 5)
        self.assertEqual(row["dt10_s"], 20)
        self.assertEqual(row["dt10_rounded_s"], 5)
        self.assertAlmostEqual(row["dt600_mm"], row["dt10_mm"])


if __name__ == "__main__":
    unittest.main()
