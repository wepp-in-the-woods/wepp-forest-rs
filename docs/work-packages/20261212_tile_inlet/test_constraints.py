import unittest

from constraints import full_rate, interior, score


class Constraints(unittest.TestCase):
    def test_rates_match_native_saturated_column(self):
        for depth, spacing, native in [(1., 10., 2.60414463), (.9, 15.2, 1.06178795)]:
            with self.subTest(depth=depth):
                self.assertAlmostEqual(full_rate(1.55581844, depth, spacing), native, places=5)

    def test_buffer_excludes_edges_and_both_sides_of_operation(self):
        states = ["closed"]*3 + ["change"] + ["closed"]*4
        self.assertEqual(list(interior(states, "closed", 1)), [1, 5, 6])
        self.assertEqual(list(interior(states, "change", 0)), [3])
        self.assertEqual(list(interior(states, "closed", 2)), [])

    def test_inclusive_band_and_false_positive(self):
        rows = [dict(ofe=1, simulation_year=1, julian_day=i, precipitation_mm=0, tile_mm=q)
                for i, q in enumerate([1., .5, 1.5, 0., 1.6], start=1)]
        targets = [dict(date=f"2014-01-0{i}", precip_mm=0, tile_mm=q)
                   for i, q in enumerate([0., 1., 1., 4., 1.], start=1)]
        result, = score(rows, targets, {"all": range(5)}, 2.)
        self.assertEqual(result[:11], ["all", 5, 7., 4.6, 4, 1, 2, 1, 1, 1, 0])
        self.assertEqual(result[11:], ["2014-01-01", 0., 1., "2014-01-04", 4., 0.])
