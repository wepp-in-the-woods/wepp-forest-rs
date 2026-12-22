"""Reconcile hill 45 sources, internal transfers and toe loads for all trials."""

import csv
import json
import math
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from run import CASES

WIDTH = 342
LENGTH = 300
AREA = WIDTH * LENGTH
HOURS = {208: 2, 314: 5}
BALANCE = 1e-7  # relative event budget requirement


def reports(site):
    path = site / "out/interchange"
    days = pq.read_table(path / "H.pass.parquet").to_pylist()
    assert [(r["year"], r["julian"]) for r in days] == [
        (2060, i) for i in range(1, 367)
    ]
    for r in days:
        if r["julian"] not in HOURS:
            assert r["runvol"] == r["tdet"] == r["tdep"] == 0
    events = pq.read_table(path / "H.ebe.parquet").to_pylist()
    assert [r["julian"] for r in events] == list(HOURS)
    return {e["julian"]: (days[e["julian"] - 1], e) for e in events}


def check_report(pair, water, raw, det, dep, export):
    daily, event = pair
    # The pass uses single precision for depth, volume per width and volume.
    depth = np.float32(water / AREA)
    assert daily["runvol"] == float(depth * np.float32(LENGTH) * np.float32(WIDTH)), (
        daily["runvol"],
        water,
    )
    for measured, stored in [
        (raw, event["IR-det"] * AREA),
        (det, daily["tdet"]),
        (dep, daily["tdep"]),
        (export, event["Sed.Del"] * WIDTH),
    ]:
        assert math.isclose(measured, stored, rel_tol=BALANCE), (measured, stored)


def hourly(root):
    site = root / "0-1"
    data = reports(site)
    lines = (site / "log").read_text().splitlines()
    std = [s.split()[1:] for s in lines if s.startswith("STD ")]
    hours = [s.split()[1:] for s in lines if s.startswith("HOUR ")]
    for day, a, b in zip(HOURS, std, hours, strict=True):
        ki, ratio, rain, duration, depth, rate, width, spacing, _, _, _, length = map(
            float, a
        )
        h, _, det, dep, export, inter = map(float, b)
        assert h == HOURS[day] and length == LENGTH
        water = float(np.float32(depth)) * AREA
        raw = rate * duration * width / spacing * AREA
        assert math.isclose(raw, ki * ratio * rain * water)
        assert math.isclose(raw, inter * AREA)
        check_report(data[day], water, raw, det, dep, export)
        yield {
            "julian": day,
            "hour": int(h),
            "ki": ki,
            "delivery": ratio,
            "hourly_mm_h": rain * 3.6e6,
            "standard_toe_m3": water,
            "standard_supply_kg": raw,
            "standard_det_kg": det,
            "standard_dep_kg": dep,
            "standard_export_kg": export,
        }


def split(faces):
    change = np.diff(faces)
    return change.clip(min=0).sum(), -change.clip(max=0).sum()


class Storm:
    def __init__(self, n):
        self.n = n
        self.faces = np.zeros(n + 1)
        self.change = np.zeros(n)
        self.steps = []
        self.spill = self.source = self.water = 0.0
        self.coeffs = set()

    def cell(self, fields):
        _, _, i, rain, spill, mobile, out, det, dep, load, ki, ratio, area = map(
            float, fields
        )
        assert (
            area * self.n == AREA
            and mobile >= out >= 0
            and min(spill, det, dep, load) >= 0
        )
        self.coeffs.add((ki, ratio))
        self.spill += spill * area
        if out > 0:
            self.source += ki * ratio * rain * spill * area
        self.faces[int(i)] += load
        self.change[int(i) - 1] += det - dep
        if i == self.n:
            self.water += out * area

    def results(self, dx, div, day, pair):
        steps = np.array(self.steps)
        end, dt, inter, rill, settled, out, mobile, shear, critical, _capacity = steps[
            :, :10
        ].T
        classes = steps[:, 10:]
        last = np.flatnonzero(inter)[-1]
        assert classes.shape[1] == 5
        assert np.allclose(classes.sum(axis=1), out, rtol=BALANCE, atol=0)
        assert np.allclose(
            mobile[:-1] + inter[1:],
            settled[1:] + out[1:] + mobile[1:],
            rtol=BALANCE,
            atol=0,
        )
        assert np.all(np.ceil(end / 3600) == HOURS[day])
        assert np.all(steps >= 0) and np.all(dt > 0) and np.all(shear < critical)
        assert np.all(rill == 0) and mobile[-1] == 0
        det, dep, export = map(math.fsum, (inter, settled, out))
        check_report(pair, self.water, self.source, det, dep, export)
        residual = max(
            abs(det - dep - export),
            abs(self.source - det),
            abs(self.faces[-1] - export),
            abs(self.change - np.diff(self.faces)).max(),
        )
        assert residual / det < BALANCE
        ((ki, ratio),) = self.coeffs
        native, _ = split(self.faces)
        stations = np.interp(
            np.arange(0, LENGTH + 1, 3), np.arange(self.n + 1) * dx, self.faces
        )
        pos, neg = split(stations)
        assert abs(pos - neg - export) / det < BALANCE
        return {
            "dx_m": dx,
            "divisor": div,
            "julian": day,
            "steps": len(dt),
            "max_dt_s": dt.max(),
            "spill_m3": self.spill,
            "toe_m3": self.water,
            "ki": ki,
            "delivery": ratio,
            "weighted_mm_h": 3.6e6 * self.source / (ki * ratio * self.spill),
            "peak_shear_pa": shear.max(),
            "critical_pa": critical.min(),
            "gross_kg": det,
            "deposited_kg": dep,
            "last_supply_s": end[last],
            "mobile_at_last_supply_kg": mobile[last],
            "settled_after_supply_kg": math.fsum(settled[last + 1 :]),
            "export_after_supply_kg": math.fsum(out[last + 1 :]),
            "peak_mobile_kg": mobile.max(),
            "native_positive_kg": native,
            "station_positive_kg": pos,
            "station_negative_kg": neg,
            "export_kg": export,
            "peak_export_kg_s": (out / dt).max(),
            **{
                f"export_class_{i + 1}_kg": math.fsum(values)
                for i, values in enumerate(classes.T)
            },
            "max_error_kg": residual,
        }


def trial(site):
    dx, div = map(float, site.name.split("-"))
    storms = {day: Storm(int(LENGTH / dx)) for day in HOURS}
    with (site / "log").open() as f:
        for line in f:
            if line.startswith("CELL "):
                _, day, *fields = line.split()
                storms[int(day)].cell(fields)
            elif line.startswith("STEP "):
                _, day, *fields, classes = line.split(maxsplit=12)
                storms[int(day)].steps.append(
                    [*map(float, fields), *json.loads(classes)]
                )
    data = reports(site)
    return [s.results(dx, div, day, data[day]) for day, s in storms.items()]


def compare(root, rows):
    for a in hourly(root):
        day = a["julian"]
        b = next(
            r for r in rows if (r["dx_m"], r["divisor"], r["julian"]) == (2, 1, day)
        )
        assert (a["ki"], a["delivery"]) == (b["ki"], b["delivery"])
        trace = (root / f"trace{day}").read_text()
        match = re.search(
            r"accepted_m3=0 transit_m3=0 reinfiltration_m=(\S+) capture_m=0 ", trace
        )
        recovered = float(match[1]) * AREA
        assert math.isclose(b["spill_m3"], recovered + b["toe_m3"], rel_tol=BALANCE)
        factor = a["ki"] * a["delivery"] * a["hourly_mm_h"] / 3.6e6
        yield dict(
            **a,
            spill_m3=b["spill_m3"],
            reinfiltrated_m3=recovered,
            toe_m3=b["toe_m3"],
            hourly_at_distributed_toe_kg=factor * b["toe_m3"],
            hourly_at_local_spill_kg=factor * b["spill_m3"],
            weighted_mm_h=b["weighted_mm_h"],
            distributed_supply_kg=b["gross_kg"],
            distributed_dep_kg=b["deposited_kg"],
            station_positive_kg=b["station_positive_kg"],
            station_negative_kg=b["station_negative_kg"],
            distributed_export_kg=b["export_kg"],
        )


def write(path, rows):
    with path.open("w") as f:
        table = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        table.writeheader()
        for row in rows:
            table.writerow({k: format(v, ".12g") for k, v in row.items()})


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(6) as pool:
        cases = [root / f"{dx}-{d}" for dx, d in CASES if dx]
        rows = [r for trial_rows in pool.map(trial, cases) for r in trial_rows]
    write(root / "refinement.csv", rows)
    write(root / "comparison.csv", list(compare(root, rows)))
