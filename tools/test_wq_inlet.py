import unittest
from wq_inlet import loads


class Inlet(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(year=2016, month=2, day=29, julian_day=60, ofe=i, outlet=int(i == 2),
                 area_ha=2 if i == 1 else 0.5, species=s, bottom=99, tile=88,
                 surface_in=4*(i-1), sediment_in=8*(i-1), lateral_in=12*(i-1),
                 runoff=1, sediment=2, lateral_out=3)
            for i in (1, 2) for s in (1, 2, 5)
        ]

    def test_only_terminal_mass(self):
        self.assertEqual(list(loads(self.rows)),
                         [(2016, 60, s, 0.5, 1., 1.5) for s in (1, 2, 5)])

    def test_midnight_unequal_areas_and_dry_recovery(self):
        first = [dict(r, surface_in=0, sediment_in=0, pending_dissolved_kg=2,
                      pending_attached_kg=4) if r["ofe"]==2 else r for r in self.rows]
        dry = [dict(r, month=3, day=1, julian_day=61, runoff=0, sediment=0) for r in self.rows]
        self.assertEqual(list(loads(first + dry)), list(loads(self.rows)) +
                         [(2016, 61, s, 0., 0., 1.5) for s in (1, 2, 5)])
        for field in ("pending_dissolved_kg", "pending_attached_kg"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(loads(first + dry[:-1] + [dict(dry[-1], **{field: 1})]))

    def test_broken_delivery(self):
        for key, value in (("surface_in", 0), ("outlet", 0), ("sediment", float("nan"))):
            with self.subTest(key=key), self.assertRaises(ValueError):
                list(loads([*self.rows[:-1], dict(self.rows[-1], **{key: value})]))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            list(loads(self.rows*2))
