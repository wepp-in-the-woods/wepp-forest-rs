from datetime import date, timedelta
from decimal import Decimal
from itertools import product
import unittest

from outlets import budget, summarize


def exhaustive_unmet(demands, rate, storage):
    """Minimize unmet flow over all possible deliveries and closing stocks."""
    cost = {storage: 0}
    for q in demands:
        following = {}
        for stock, prior in cost.items():
            available = stock + rate
            for delivered in range(min(available, q)+1):
                for closing in range(min(storage, available-delivered)+1):
                    loss = prior + q - delivered
                    following[closing] = min(loss, following.get(closing, loss))
        cost = following
    return min(cost.values())


class OutletTests(unittest.TestCase):
    def test_all_windows_and_schedules(self):
        for demands in product(range(4), repeat=4):
            intervals = [sum(demands[i:j]) - (j-i) for i in range(4) for j in range(i+1, 5)]
            for storage in range(3):
                largest, window, unmet = budget(demands, 1, storage)
                self.assertEqual(largest, max(0, *intervals))
                self.assertEqual(unmet, exhaustive_unmet(demands, 1, storage))
                self.assertEqual(window is None, largest == 0)
                if window:
                    i, j = window
                    self.assertEqual(sum(demands[i:j+1]) - (j-i+1), largest)

    def test_partial_recharge_does_not_restart_storage(self):
        self.assertEqual(budget([5, 1, 5], 2, 2), (5, (0, 2), 3))

    def test_threshold_is_strict_and_other_outlet_is_separate(self):
        days = [date(2017, 1, 1) + timedelta(days=i) for i in range(3)]
        rows = [(d, Decimal(0), Decimal(q), Decimal(r)) for d, q, r in
                zip(days, ["2.605", "4", "0"], ["9", "1", "0"], strict=True)]
        summary = summarize("example", rows)
        self.assertEqual(summary[7:10], [1, 0, days[1]])
        self.assertEqual(summary[-3:], [Decimal("1.395"), Decimal(".609"), 0])
