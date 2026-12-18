"""Small numerical controls. No terrain, model build or private deck needed."""

import unittest

import numpy as np
from audit import simplify
from profiles import mean, real, rebuild


class GeometryTests(unittest.TestCase):
    def test_integral(self):
        x = np.array([0.0, 0.25, 1.0])
        s = np.array([0.0, 0.25, 0.0])
        self.assertEqual(32 * mean(x, s), 4)
        self.assertEqual(32 * real(x, s), 4)

    def test_print_boundary(self):
        # The nearest binary64 value to 0.00005 lies just above the decimal tie.
        for slope, printed in [
            (np.nextafter(0.00005, 0), 0.0),
            (0.00005, 0.0001),
            (np.nextafter(0.00005, 1), 0.0001),
        ]:
            self.assertEqual(30 * float(f"{slope:.4f}"), 30 * printed)

    def test_junctions(self):
        # Baseline main path elevations 107, 104, 104, 100. Join at 104
        # from two independently fixed source elevations of 109 and 110.
        original = {1: 3, 2: 0, 3: 4, 4: 5, 5: 6}
        parents = {2: {1, 4}, 3: {2, 5}}
        new = rebuild(original, parents, [1, 2, 3], [14, 10, 6, 0])
        self.assertEqual(new, {1: 2, 2: 2, 3: 3, 4: 4, 5: 7})
        self.assertEqual(109 - new[4], 107 - new[1])
        self.assertEqual(110 - new[5], 100 + new[3])
        with self.assertRaises(AssertionError):
            rebuild(original, parents, [1, 2, 3], [14, 10, 10, 0])

    def test_simplification_can_change_fall(self):
        x = np.array([0.0, 0.25, 0.5, 1.0])
        for v, count in [
            (np.nextafter(0.01, 0), 2),
            (0.01, 2),
            (np.nextafter(0.01, 1), 3),
        ]:
            s = np.array([0.0, 0.0, v, 0.0])
            keep = simplify(x, s, 0, 3)
            self.assertEqual(len(keep), count)
            self.assertEqual(mean(x[keep], s[keep]), v / 2 if count == 3 else 0)


if __name__ == "__main__":
    unittest.main()
