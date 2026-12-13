import unittest

from check_wq_rotation import budget, check_transfers, INPUTS, OUTPUTS, INTERNAL


class Rotation(unittest.TestCase):
    def setUp(self):
        self.row = dict.fromkeys([*INPUTS, *OUTPUTS, *INTERNAL, "residue_added",
                                  "residue_removed", "grazed", "ammonium", "snow"], 0.)
        self.row.update(ofe=1, year=2, month=4, day=5, species=1,
                        opening=10., closing=10., mobile=2., plant=1.)
        self.prior = dict(self.row)

    def test_internal_transfers_do_not_enter_external_budget(self):
        self.row.update(burial=1., mineralized=1., immobilized=0.5,
                        uptake=0.25, plant=1.25, mobile=2.25)
        check_transfers("pullman-stock", self.row, self.prior)
        report = budget([self.row], native=False)
        self.assertEqual((report["inputs"], report["outputs"], report["residual"]), (0., 0., 0.))

    def test_total_alone_cannot_detect_missing_transfers(self):
        for field, message in [("returned", "plant"), ("immobilized", "mineral N")]:
            row = self.row | {field: 0.5}
            self.assertEqual(budget([row], native=False)["residual"], 0.)
            with self.assertRaisesRegex(AssertionError, message):
                check_transfers("pullman-soiln", row, self.prior)

    def test_two_daily_errors_cannot_cancel(self):
        rows = [self.row | {"closing": 9.}, self.row | {"opening": 9., "day": 6}]
        for native in (True, False):
            with self.assertRaisesRegex(AssertionError, "daily"):
                budget(rows, native)

    def test_fixation_credits_plant_and_snow_retains_deposition(self):
        self.row.update(fixation=2., plant=3., wet=0.5, snow=0.5, closing=12.5)
        check_transfers("pullman-stock", self.row, self.prior)
        self.assertEqual(budget([self.row], native=False)["inputs"], 2.5)
        self.row["closing"] = 12.
        with self.assertRaises(AssertionError):
            budget([self.row], native=False)
