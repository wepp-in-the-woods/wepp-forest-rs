"""Compare daily outlet histories and check water and sediment accounting."""
import argparse
import csv
from datetime import date, timedelta
from math import fsum, isfinite
from pathlib import Path
import sys

from replay import HEIGHT_CONTROLS, ROOT, PROJECTS, digest, variant

sys.path.insert(0, str(ROOT / "tools"))
from peak_series import comparison, rows


def read_side(base, element, hills, days):
    mass = {}
    with (base / "side.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[k]) for k in ("year", "day", "hill"))
            if key in mass or key[2] not in hills or int(row["element"]) != element:
                raise ValueError(f"unexpected lateral input {key}")
            mass[key] = float(row["sediment_kg"])
    if len(mass) != len(hills) * days:
        raise ValueError("incomplete side-hill series")
    return mass


def table(folder, name, header, records):
    with (folder / name).open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header.split())
        for row in records:
            writer.writerow([format(x, ".12g") if isinstance(x, float) else x for x in row])


def compare(work, project, inventory, gaps, checks, *, head_lb_per_kg=2.2064):
    base = work / ("new-" + variant(project))
    native = work / ("f-" + variant(project))
    rust = base / "release"
    runs = base / "runs"
    control = (runs / "pw0.run").read_text().splitlines()
    hills, years = int(control[4]), int(control[-1])
    channel = int((runs / "pw0.chn").read_text().split()[1])
    element = hills + channel
    climate = (runs / "pw0.cli").read_text().splitlines()
    first = int(climate[4].split()[4])
    start, stop = date(first, 1, 1), date(first + years, 1, 1)
    # Checks the complete calendar, element and channel keys including native EBE dates.
    report = comparison(rust, native, start, stop, element, channel)
    days = report["days"]
    station = climate[2].split("CLIGEN")[0].split(":", 1)[-1].strip()
    adjustments = "original"
    if project in HEIGHT_CONTROLS:
        adjustments = "hmax"
    if project == "apochromatic-eelgrass":
        adjustments += "+slope_metadata"
    inventory.append([project, station, hills, channel, element, first, years, days, adjustments,
                      digest(base / "hills.sha256"), digest(base / "inputs.sha256")])
    sides = set(map(int, (runs / "pw0.str").read_text().splitlines()[-1].split()[1:3])) - {0}
    side = read_side(base, element, sides, days)
    with (rust / "water_events.csv").open() as stream:
        events = list(csv.DictReader(stream))
    water = [rows(p / "chanwb.out") for p in (native / "runs", rust)]
    peaks = [rows(p / "chan.out") for p in (native / "runs", rust)]
    for series in water + peaks:
        if not all(isfinite(float(x)) for row in series for x in row):
            raise ValueError(f"nonfinite output in {project}")
    for idx, key in enumerate(("inflow_m3", "outflow_m3", "storage_m3",
                               "baseflow_m3", "loss_m3", "balance_m3"), 4):
        series = [[float(r[idx]) for r in data] for data in water]
        period = "final" if idx == 6 else "sum"
        totals = [s[-1] if period == "final" else fsum(s) for s in series]
        record(gaps, project, key, report[key], period, totals)
    for idx, key in enumerate(("peak_time_s", "peak_m3_s"), 4):
        maxima = [max(float(r[idx]) for r in data) for data in peaks]
        record(gaps, project, key, report[key], "max" if idx == 5 else "",
               maxima if idx == 5 else ["", ""])
    record(gaps, project, "export_kg", report["daily_export_kg"], "sum",
           [report["forest_printed_export_kg"], report["rust_printed_export_kg"]])

    def residual(label, values, offset=0):
        if not all(map(isfinite, values)):
            raise ValueError(f"nonfinite residual in {project}")
        i = max(range(len(values)), key=lambda j: abs(values[j]))
        day = start + timedelta(days=i + offset)
        checks.append([project, label, len(values), fsum(values), fsum(map(abs, values)),
                       day.year, day.timetuple().tm_yday, values[i]])

    for name, data in zip(("forest", "rust"), water):
        # Initial storage is not printed. Start with the second day.
        balance = []
        for old, row in zip(data, data[1:]):
            inflow, outflow, storage, _, loss, _ = map(float, row[4:])
            balance.append(inflow - outflow - loss - (storage - float(old[6])))
        residual(name + "_water_m3", [round(v, 2) for v in balance], 1)
    direct, converted = [], []
    for row in events:
        if not all(isfinite(float(v)) for v in row.values()):
            raise ValueError(f"nonfinite event in {project}")
        y, j = int(row["year"]), int(row["day"])
        lateral = fsum(side[y, j, h] for h in sides)
        inlet, export, erosion, deposition = (float(row[k]) for k in (
            "inlet_sediment_kg", "outlet_sediment_kg", "detached_kg", "deposited_kg"))
        if min(inlet, export, erosion, deposition, float(row["volume_m3"]), float(row["peak_m3_s"])) < 0:
            raise ValueError(f"negative flow or sediment in {project} on {y}/{j}")
        direct.append(inlet + erosion - deposition - export)
        # Isolate the effect of CHNRT's different inlet conversion constants.
        supplied = ((inlet - lateral) * head_lb_per_kg + lateral * 35.31984 * 0.06241818) * 0.4536
        converted.append(supplied + erosion - deposition - export)
    residual("rust_sediment_kg", direct)
    residual("rust_after_conversion_kg", converted)


def record(gaps, project, name, metric, period, totals):
    day = date.fromisoformat(metric["worst_date"])
    f, r = metric["forest"], metric["rust"]
    gap = abs(f - r)
    if name.endswith(("_kg", "_m3")):
        gap = round(gap, 2)
    gaps.append([project, name, period, *totals, metric["differing"], day.year,
                 day.timetuple().tm_yday, f, r, gap])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("reports", type=Path)
    parser.add_argument("--head-lb-per-kg", type=float, choices=(2.2064, 2.2046), default=2.2064,
                        help="CHNRT conversion for the diagnostic residual only (default is historical)")
    args = parser.parse_args()
    inventory, gaps, checks = [], [], []
    for project in PROJECTS:
        compare(args.work, project, inventory, gaps, checks, head_lb_per_kg=args.head_lb_per_kg)
    args.reports.mkdir(parents=True, exist_ok=True)
    table(args.reports, "networks.csv",
          "project station hills channels outlet first_year years days channel_inputs hill_manifest_sha256 routed_manifest_sha256", inventory)
    table(args.reports, "comparison.csv",
          "project quantity period_stat forest_period rust_period days_different peak_year julian_day forest_day rust_day max_abs_gap", gaps)
    table(args.reports, "balances.csv",
          "project residual days signed_sum absolute_sum peak_year julian_day signed_at_max_abs", checks)
