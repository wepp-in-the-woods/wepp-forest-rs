"""Check observed histories against clean products, operations and paired scores."""

import csv
import io
import shutil
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from statistics import median

from study import CASES, modes, numbers, signals, suffix, writer

# isort: split
# study installs the W06 package path.
import consumers
from consumers import DEVELOPMENT, checks, digest, folder, harvest, same_daily, work

TIMED = ("native", "plain", "fixed", "mesh-2", "mesh-profile")


def clean(m):
    return "fixed" if m == "fixed" else "mesh-" + m


def compare(root, dest, out):
    runs = {}
    for path in sorted(root.glob("*.runs")):
        for line in path.read_text().splitlines():
            i, name, sha, *stats = line.split()
            assert digest(root, name) == sha and stats[-2:] == ["0", "True"]
            assert (int(i), name) not in runs
            runs[int(i), name] = [sha, *stats]
    assert len(runs) == 183 and sum(name.startswith("pulse") for _, name in runs) == 27
    contacts = {}
    with (dest / "contact.csv").open() as f:
        for r in csv.DictReader(f):
            contacts[int(r["id"]), r["mode"], int(r["day"]), int(r["ofe"])] = r
    for (i, name), stats in sorted(runs.items()):
        out["diagnostics"].writerow([i, name, *stats])
    for i in CASES:
        hist = root / "hist" / str(i)
        work.compare(hist / "plain", hist / "control")
        series = "daily" if i in DEVELOPMENT else "check"
        same_daily(folder(root, series, i, "plain"), folder(root, series, i, "control"))
        for m in modes(i):
            src = hist / clean(m)
            observed = "probe" + suffix(m)
            assert (i, clean(m)) in runs and (i, observed) in runs
            work.compare(src, hist / observed)
            pulse = "pulse" + suffix(m)
            if (i, pulse) in runs:
                work.compare(src, hist / pulse)
                for line in signals(hist / pulse, "PULSE "):
                    serial, j, start, direct, toe, v = numbers(line)
                    key = (i, m, int(serial), int(j))
                    if key in contacts:
                        r = contacts[key]
                        out["pulse"].writerow(
                            [i, m, r["date"], int(j), r["strip"], start, direct, toe, v]
                        )
        print("products", i, flush=True)


def chemistry(root, out):
    with tempfile.TemporaryDirectory() as tmp:
        checks.evidence.work = Path(tmp)
        for i in (1617, 1660):
            p = Path(tmp) / str(i)
            p.mkdir()
            keys = None
            for m in modes(i):
                budget = root / "hist" / str(i) / clean(m) / "budget.csv"
                current = []
                with budget.open() as f:
                    reader = csv.DictReader(f)
                    assert ("tile" in reader.fieldnames) == (i == 1617)
                    for r in reader:
                        current.append(
                            tuple(
                                r[k]
                                for k in (
                                    "year",
                                    "julian_day",
                                    "ofe",
                                    "species",
                                    "operations",
                                )
                            )
                        )
                        if (r["year"], r["julian_day"]) == ("2001", "348"):
                            out["tile"].writerow(
                                [
                                    i,
                                    m,
                                    "2001/348",
                                    r["ofe"],
                                    r["species"],
                                    r["operations"],
                                    *(
                                        float(r["area_ha"]) * float(r[k])
                                        for k in (
                                            "surface_in",
                                            "sediment_in",
                                            "runoff",
                                            "sediment",
                                            "lateral_out",
                                        )
                                    ),
                                    float(r["area_ha"]) * float(r["tile"])
                                    if i == 1617
                                    else "",
                                ]
                            )
                if keys is None:
                    keys = current
                assert keys == current
                link = p / ("trial.wq.csv")
                link.unlink(missing_ok=True)
                link.symlink_to(budget)
                if m == "fixed":
                    (p / "control.wq.csv").symlink_to(budget)
                buf = io.StringIO()
                checks.evidence.chemistry(i, csv.writer(buf))
                for row in csv.reader(buf.getvalue().splitlines()):
                    if row[1] == "trial":
                        out["chemistry"].writerow([i, m, *row[2:]])


def scores(root, dest, out):
    for series, ids in (("final", DEVELOPMENT), ("common", (1617, 1660))):
        raw = root / series / "raw.csv"
        shutil.copyfile(raw, dest / (series + ".csv"))
        with raw.open() as f:
            rows = list(csv.DictReader(f))
        obs = {(int(r["id"]), r["mode"], int(r["rep"])): r for r in rows}
        assert len(obs) == len(rows) == len(ids) * 4 * len(TIMED)
        for (i, name, rep), r in obs.items():
            assert (
                r["complete"] == "True"
                and r["exit"] == "0"
                and r["sha256"] == digest(root, name)
            )
            assert int(r["order"]) == (TIMED if rep % 2 else TIMED[::-1]).index(name)
            if name != "native":
                ref = (
                    root / "hist" / str(i) / name
                    if series == "final"
                    else folder(root, series, i, name)
                )
                work.compare(ref, folder(root, series, i, name, rep))
        for name in TIMED:
            for ref in TIMED[:3]:
                if ref == name:
                    continue
                ratios = []
                all_x = []
                all_y = []
                for i in ids:

                    def samples(mode, field="wall_s", obs=obs, i=i):
                        return [float(obs[i, mode, r][field]) for r in range(1, 4)]

                    x, y = samples(name), samples(ref)
                    pairs = [a / b for a, b in zip(x, y)]
                    ratios.append(median(pairs))
                    all_x.extend(x)
                    all_y.extend(y)
                    out["scores"].writerow(
                        [
                            series,
                            name,
                            ref,
                            i,
                            ratios[-1],
                            "",
                            max(pairs),
                            sum(x) / sum(y),
                            min(x),
                            median(x),
                            max(x),
                            median(samples(name, "cpu_s")),
                            int(max(samples(name, "rss_kib"))),
                        ]
                    )
                out["scores"].writerow(
                    [
                        series,
                        name,
                        ref,
                        "all",
                        median(ratios),
                        max(ratios),
                        max(a / b for a, b in zip(all_x, all_y)),
                        sum(all_x) / sum(all_y),
                        "",
                        "",
                        "",
                        "",
                        "",
                    ]
                )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    root, dest = (Path(x).resolve() for x in sys.argv[1:3])
    with ExitStack() as stack:
        fields = {
            "diagnostics": "id,mode,sha256,wall_s,cpu_s,rss_kib,exit,complete",
            "pulse": "id,mode,date,ofe,strip,start_s,direct_m3,toe_m3,first_strip_m3",
            "tile": "id,mode,date,ofe,species,operations,dissolved_in_kg,attached_in_kg,dissolved_kg,attached_kg,lateral_kg,tile_kg",
            "chemistry": "id,mode,species,opening_kg,net_external_supply_kg,dissolved_kg,attached_kg,lateral_kg,closing_kg,pending_kg,residual_kg,max_abs_local_kg,max_abs_link_kg",
            "scores": "series,mode,reference,id,median_ratio,p95_decks,worst_pair,pooled,min_s,median_s,max_s,cpu_s,rss_kib",
        }
        out = {k: writer(stack, dest, k + ".csv", h) for k, h in fields.items()}
        compare(root, dest, out)
        scores(root, dest, out)
        chemistry(root, out)
    consumers.PAIRS = [tuple(clean(m) for m in modes(1))]
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        for name in ("fixed", "mesh"):
            (Path(tmp) / name).symlink_to(root / name)
        harvest(Path(tmp), dest)
