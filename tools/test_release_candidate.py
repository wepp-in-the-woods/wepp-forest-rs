"""Suspended sediment in the one-year connected candidate check."""
import unittest

from release_candidate import check_sediment


def storm():
    return [
        dict(year=1, day=1, hills_kg=4., detached_kg=2., released_kg=1.,
             deposited_kg=2., outlet_kg=3., residual_kg=0.,
             opening_suspended_kg=0., closing_suspended_kg=2.),
        dict(year=1, day=2, hills_kg=0., detached_kg=0., released_kg=0.,
             deposited_kg=0., outlet_kg=1.5, residual_kg=0.,
             opening_suspended_kg=2., closing_suspended_kg=0.5),
    ]


class CandidateSediment(unittest.TestCase):
    def test_carry_is_neither_new_supply_nor_terminal_export(self):
        self.assertEqual(check_sediment(storm()), {
            "hills_kg": 4., "detached_kg": 2., "released_kg": 1.,
            "deposited_kg": 2., "outlet_kg": 4.5,
        })

    def test_locally_balanced_days_cannot_lose_mass_at_midnight(self):
        rows = storm()
        rows[1].update(opening_suspended_kg=1., outlet_kg=0.5)
        with self.assertRaisesRegex(ValueError, "discontinuity on day 2"):
            check_sediment(rows)

    def test_check_reported_and_independent_balances(self):
        for field in ("residual_kg", "closing_suspended_kg", "outlet_kg"):
            rows = storm()
            rows[0][field] += 0.001
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "budget on day 1"):
                check_sediment(rows)
