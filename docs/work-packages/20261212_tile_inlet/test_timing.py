from itertools import product
import unittest

from timing import overlap


def exhaustive(demands, supplies, lag):
    """Try leaving each unit unused or assigning it to any eligible demand."""
    if not supplies or not demands:
        return 0
    first, *rest = supplies
    best = exhaustive(demands, rest, lag)
    for i, day in enumerate(demands):
        if abs(day - first) <= lag:
            best = max(best, 1 + exhaustive(demands[:i] + demands[i+1:], rest, lag))
    return best


class Timing(unittest.TestCase):
    def test_single_supply_cannot_be_reused(self):
        self.assertEqual(overlap([4, 0, 4], [0, 5, 0], 1), 5)
        self.assertEqual(overlap([4, 0, 4], [0, 5, 0], 0), 0)

    def test_against_exhaustive_assignment(self):
        calendars = {v: [day for day, n in enumerate(v) for _ in range(n)]
                     for v in product(range(3), repeat=3) if sum(v) <= 4}
        for obs, sim in product(calendars, repeat=2):
            for lag in range(3):
                self.assertEqual(overlap(obs, sim, lag),
                                 exhaustive(calendars[obs], calendars[sim], lag),
                                 (obs, sim, lag))
