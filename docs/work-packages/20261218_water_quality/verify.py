"""Manual qualification from the two current-CLI replay_wq.py trees. See package.md."""

import math
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date, timedelta
from functools import cache
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, str(Path("tools").resolve()))
from check_wq_rotation import DECKS, check_transfers
from check_wq_rotation import budget as rotation_budget
from convert_run import render
from replay_wq import audit, read_rows

SIX = "runoff_n sediment_n vertical_n runoff_p sediment_p vertical_p".split()
KEYS = "wepp_id date level area_ha ofe_id ofe_area_ha soil_layer bottom_mm".split()
TYPES = [
    pa.int32(),
    pa.date32(),
    pa.string(),
    pa.float64(),
    pa.int16(),
    pa.float64(),
    pa.int16(),
    pa.float64(),
]
FILE = "interchange/H.wq.daily.parquet"
SPECIES = {"n": 1, "p": 2, "pesticide_1": 3, "pesticide_2": 4}
NAMES = {
    "vertical": "bottom",
    "lateral": "lateral_out",
    "routed": "routed_dissolved",
    "pending_dissolved": "pending_dissolved_kg",
    "pending_attached": "pending_attached_kg",
}
PENDING = ["pending_dissolved", "pending_attached"]
POOLS = ["mobile", "ammonium", "organic", "fixed", "sorbed"]
EXTRA = """uptake_n uptake_p mineralized_p mineralized_n immobilized_n stress_n stress_p
fixation_n denitrification_n nitrified_n volatilization_n sorption_p ammonium_n
organic_n organic_p sorbed_p fixed_p decay_pesticide_1 washoff_pesticide_1""".split()


def fields(processes, species=("n", "p", "pesticide_1")):
    return [f"{p}_{s}" for p in processes.split() for s in species]


@cache
def split(name):
    suffix = next(s for s in SPECIES if name.endswith("_" + s))
    return name.removesuffix("_" + suffix), SPECIES[suffix]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def paired(parent, candidate):
    # Aggregate hashes use sorted relative paths and raw file digests.
    files = ["daily.csv", "ledger.csv", "layers.csv"]

    def paths(tree):
        return sorted(p.relative_to(tree) for f in files for p in tree.glob("*/" + f))

    assert paths(parent) == paths(candidate) and len(paths(parent)) == 48
    for path in paths(parent):
        assert digest(parent / path) == digest(candidate / path), path
    for case, (_, _, count) in DECKS.items():
        species = defaultdict(list)
        for record in read_rows(candidate / case / "ledger.csv"):
            rows = species[record["species"]]
            check_transfers(case, record, rows[-1] if rows else None)
            rows.append(record)
        assert len(species) == count
        print(
            "rotation residuals kg/ha",
            case,
            *(rotation_budget(rows, False)["residual"] for rows in species.values()),
        )
    for folder in sorted(p.parent for p in parent.glob("*/ledger.csv")):
        hashes = []
        for path in sorted((folder / "runs").iterdir()):
            if path.is_file() and not path.name.endswith(".toml"):
                assert digest(path) == digest(candidate / path.relative_to(parent))
                hashes.append(f"{digest(path)}  {path.name}\n")
        print("inputs", folder.name, sha256("".join(hashes).encode()).hexdigest())
    print(
        "paired files",
        len(paths(parent)),
        sha256("".join(f"{digest(parent / p)}  {p}\n" for p in paths(parent)).encode()).hexdigest(),
    )


def edit(path, old, new):
    text = path.read_text()
    assert old in text, (path, old)
    path.write_text(text.replace(old, new, 1))


def fixture(src, out, case):
    deck = {
        "coupled": "indian_spray",
        "spray": "indian_spray",
        "storm": "annual",
        "mixed": "mixed",
        "indian": "indian",
        "daily": "daily",
        "pullman": "pullman-soiln",
    }.get(case, "multi")
    runs = out / "runs"
    shutil.copytree(src / deck / "runs", runs)
    stem = {"multi": "p11", "indian_spray": "p2", "indian": "p2", "pullman-soiln": "p2"}.get(deck, "p1")
    control = render(runs / f"{stem}.run", write_pass=True)
    if case == "equal":
        edit(runs / "p11.slp", "5 7.20", "5 3.60")
    if case == "depth":
        edit(runs / "p11.sol", "700\t", "900\t")
        edit(
            runs / "p11.wq",
            'soil_chemistry = "up.chm"\nburied_residue_fractions = [1,0,0,0,0]',
            'soil_chemistry = "up.chm"\nburied_residue_fractions = [1,0,0,0,0,0]',
        )
        path = runs / "up.chm"
        path.write_text(path.read_text().replace("[1, 1, 1, 1, 1]", "[1, 1, 1, 1, 1, 1]"))
    if case == "tile":
        man = runs / "p11.man"
        edit(man, "0 # ndrain", "1 # ndrain\nTile\nFree drainage\n-\n-\n1\n0.35 0.02 0.10 5.0")
        man.write_text(man.read_text().replace("0 \t# Drainage Scenario index (drset)", "1"))
        edit(runs / "up.chm", "foliage_kg_ha = 1", "foliage_kg_ha = 0")
        edit(runs / "up.chm", "soil_kg_ha = [1, 1, 1, 1, 1]", "soil_kg_ha = [0, 0, 0, 0, 0]")
    if case in ("late", "storm"):
        if case == "storm":
            manage = runs / "manage"
            manage.write_text(manage.read_text().replace("2007 2 28 ", "2005 8 25 "))
        day, start, depth = (180, 82800, 72) if case == "late" else (236, 84600, 80)
        control += (
            f"\n[[inputs.rain_events]]\nstart_day={day}\nstart_s={start}\nduration_s=3600\ndepth_mm={depth}\n"
        )
    return runs, stem, control


def simulate(binary, folder, case, selection, src):
    runs, stem, text = fixture(src, folder, case)
    manifest = runs / f"{stem}.wq"
    if case == "coupled":
        original = manifest.read_text()
        manifest.write_text(
            original.split("[denitrification]")[0]
            + Path("examples/wq/coupled.toml").read_text()
            + "\n[[ofe]]"
            + original.split("[[ofe]]")[1]
        )
    if selection:
        measures, ofes, layers = selection
        with manifest.open("a") as f:
            print(
                f"\n[outputs]\nmeasures={measures!r}\nofes={str(ofes).lower()}\nsoil_layers={str(layers).lower()}",
                file=f,
            )
    env = dict(os.environ, WEPP_WQ_CONFIG="stale", WEPP_WQ_BUDGET_FILE="obsolete")
    for mode in ("run", "harvest", "batch"):
        control = runs / f"{mode}.toml"
        view = text.replace("[outputs]", '[outputs]\ncsv_view="harvest"') if mode == "harvest" else text
        view += f'\n[water_quality]\nconfig="{stem}.wq"\nbudget="../{mode}.csv"\n'
        if mode == "batch":
            if case == "coupled":
                view += 'surface="../surface.csv"\ncarbon="../carbon.csv"\n'
            view += 'layers="../layers.csv"\n'
        control.write_text(view)
        command = ["hillslopes", folder / "output"] if mode == "batch" else ["run"]
        start = perf_counter()
        result = subprocess.run(
            [binary, *command, control], stdout=subprocess.PIPE, check=True, cwd=runs, env=env
        )
        elapsed = perf_counter() - start
        assert digest(folder / f"{mode}.csv") == digest(folder / "run.csv")
        if mode == "batch":
            assert not result.stdout
        else:
            (folder / ("daily.csv" if mode == "run" else "yields.csv")).write_bytes(result.stdout)
    (folder / "batch.csv").rename(folder / "ledger.csv")
    assert not (runs / "obsolete").exists()
    return elapsed


def compare(a, b):
    for path in [*a.glob("*.csv"), *a.glob("output/*.hbp"), *a.glob("output/interchange/*")]:
        other = b / path.relative_to(a)
        assert digest(path) == digest(other), other


def close(a, b):
    # Positive weighted reductions and signed diagnostics, printed at 17 digits.
    assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-13), (a, b)


def value(r, key):
    if key == "organic":
        return math.fsum(r[k] for k in ("fresh", "active_organic", "stable_organic"))
    return r[NAMES.get(key, key)]


def budget(rows, previous):
    # kg. Cancel internal OFE departures/receipts. Pending belongs to the
    # downstream link. Closing already includes routed and suspended stocks.
    terms = []
    for r in rows:
        terms.extend(
            [r["area_ha"] * r[k] for k in ("opening", "applied", "wet", "dry", "fixation", "residue_added")]
        )
        terms.extend(
            [
                -r["area_ha"] * r.get(k, 0)
                for k in ("closing", "residue_removed", "bottom", "tile", "gas", "decay", "harvest", "grazed")
            ]
        )
        if r["outlet"]:
            terms.extend(-r["area_ha"] * r[k] for k in ("runoff", "sediment", "lateral_out"))
    pending = math.fsum(r.get(NAMES[k], 0) for r in rows for k in PENDING)
    error = abs(math.fsum([*terms, previous, -pending]))
    assert error <= 1e-10 * sum(r["area_ha"] for r in rows), error
    return pending, error


def check(folder, case, selection):
    names, ofes, layers = selection or (SIX, False, False)
    path = folder / "output" / FILE
    table = pq.read_table(path)
    schema = table.schema
    assert schema.metadata[b"wq_schema"] == b"wepp-forest-wq-daily-v2"
    assert schema.metadata[b"schema_version"] == b"2"
    assert schema.names == KEYS + [k for k in SIX if k in names] + sorted(set(names) - set(SIX))
    assert schema.types == TYPES + [pa.float64()] * len(names)
    assert all(f.metadata[b"description"] and f.nullable == (i >= 4) for i, f in enumerate(schema))
    for name in names:
        key, s = split(name)
        unit = "kg " + {1: "N", 2: "P"}.get(s, "a.i.")
        expected = "1" if key == "stress" else unit if key in PENDING else unit + "/ha"
        assert schema.field(name).metadata[b"units"].decode() == expected
    for k, unit in [("area_ha", b"ha"), ("ofe_area_ha", b"ha"), ("bottom_mm", b"mm")]:
        assert schema.field(k).metadata[b"units"] == unit
    ident = int(next(folder.glob("output/*.hbp")).stem[1:])
    first, years, n, count = {
        11: (2000, 3, 3, 3),
        1: (2005, 3, 1, 4 if case == "mixed" else 3),
        2: (2017, 1, 1, 3 if case in ("spray", "coupled") else 2),
    }[ident]
    if case == "pullman":
        first, years = 1, 30
    data = audit(folder, first, years, n, count)
    if case == "late":
        # MR-13 solubility bound at 1 mg/L. Water depth is f32.
        for host in read_rows(folder / "daily.csv"):
            j = host["julian_day"]
            if host["ofe"] == 2 and host["simulation_year"] == 1 and j in (180, 181):
                receiver = data[2, 2000, j, 3]
                assert 0 < receiver["surface_in"] <= host["surface_runon_mm"] * 0.01 * (1 + 2 * 2**-23)
                assert (receiver["pending_dissolved_kg"] > 0) == (j == 180)
                assert (receiver["pending_attached_kg"] > 0) == (j == 180)
    if case == "multi":
        source, receiver = (data[o, 2001, 350, 3] for o in (1, 2))
        assert source["runoff"] > 0 and receiver["surface_in"] > 0 and receiver["runoff"] > 0
        print(
            "OFE 2 through and local kg",
            *(receiver[k] * receiver["area_ha"] for k in ("surface_in", "runoff")),
        )
    if case == "storm":
        assert "1,1,237,1,grain,0.02842667" in (folder / "yields.csv").read_text()
        assert [data[1, 2005, 237, s]["applied"] for s in (1, 2, 3)] == [4, 1, 1]
    records = iter(table.to_pylist())
    pools = iter(read_rows(folder / "layers.csv"))
    ndays = (date(first + years, 1, 1) - date(first, 1, 1)).days
    annual = defaultdict(list)
    link = defaultdict(float)
    peak = defaultdict(float)
    largest = (0.0, "")
    for i in range(ndays):
        dt = date(first, 1, 1) + timedelta(days=i)
        j = dt.timetuple().tm_yday

        def ledger(ofe, species, dt=dt, j=j):
            return data[ofe, dt.year, j, species]

        areas = [ledger(o, 1)["area_ha"] for o in range(1, n + 1)]
        if n == 3:
            assert all(
                math.isclose(a, b, rel_tol=1e-14)
                for a, b in zip(areas, [(0.012168 if case == "equal" else 0.024336), 0.012168, 0.012168])
            )
        total = math.fsum(areas)

        def row(level, ofe=None, layer=None, *, dt=dt, total=total, areas=areas):
            r = next(records)
            assert (r["wepp_id"], r["date"], r["level"], r["ofe_id"], r["soil_layer"]) == (
                ident,
                dt,
                level,
                ofe,
                layer,
            )
            close(r["area_ha"], total)
            assert r["ofe_area_ha"] == (areas[ofe - 1] if ofe else None)
            assert (r["bottom_mm"] is None) == (layer is None)
            return r

        summary = row("hillslope")
        for s in range(1, count + 1):
            sites = [ledger(o, s) for o in range(1, n + 1)]
            link[s], error = budget(sites, link[s])
            peak[s] = max(peak[s], error)
        for name in names:
            key, species = split(name)
            if key in [*PENDING, "stress", "up", "down"]:
                assert summary[name] is None
                continue
            ref = math.fsum(a * value(ledger(o, species), key) for o, a in enumerate(areas, 1)) / total
            close(summary[name], ref)
            if name in SIX:
                annual[dt.year, name, "summary"].append(summary[name])
                annual[dt.year, name, "budget"].append(ref)
                largest = max(
                    largest, (abs(summary[name] - ref), f"{dt} {name} {summary[name]:.17g} {ref:.17g}")
                )
            if case == "late" and j in (180, 181) and dt.year == 2000 and name == "runoff_pesticide_1":
                for o, a in enumerate(areas, 1):
                    r = ledger(o, 3)
                    print(
                        "link kg",
                        dt,
                        o,
                        *(
                            r[k] * a
                            for k in (
                                "surface_in",
                                "runoff",
                                "sediment_in",
                                "sediment",
                                "routed_dissolved",
                                "suspended",
                            )
                        ),
                        r["pending_dissolved_kg"],
                        r["pending_attached_kg"],
                    )
        for o, a in enumerate(areas, 1):
            if ofes:
                detail = row("ofe", o)
                for name in names:
                    key, s = split(name)
                    if key in ("up", "down") or (key in PENDING and o == 1):
                        assert detail[name] is None
                    else:
                        close(detail[name], value(ledger(o, s), key))
            if not layers:
                continue
            depth = (6 if case == "depth" and o == 1 else 5) if n == 3 else (10 if ident == 2 else 3)
            observed = [row("soil_layer", o, l) for l in range(1, depth + 1)]
            for s in range(1, count + 1):
                for l, layer in enumerate(observed, 1):
                    p = next(pools)
                    assert (p["year"], p["julian_day"], p["ofe"], p["species"], p["layer"]) == (
                        dt.year,
                        j,
                        o,
                        s,
                        l,
                    )
                    close(layer["bottom_mm"], p["bottom_mm"])
                    for name in names:
                        key, species = split(name)
                        if s != species:
                            continue
                        if key in POOLS:
                            close(layer[name], value(p, key))
                        elif (l == 1 and key in ("runoff", "sediment")) or (l == depth and key == "vertical"):
                            close(layer[name], value(ledger(o, s), key))
                            if name in SIX:
                                annual[dt.year, name, "detail"].append(layer[name] * layer["ofe_area_ha"])
                        elif (
                            key in ("tile", "lateral")
                            or (key == "down" and l < depth)
                            or (key == "up" and l > 1)
                        ):
                            assert layer[name] >= 0
                        else:
                            assert layer[name] is None, (dt, o, l, name)
            for name in names:
                key, s = split(name)
                if key in ("tile", "lateral", *POOLS):
                    close(math.fsum(layer[name] for layer in observed), value(ledger(o, s), key))
                if key == "down":
                    up = name.replace("down_", "up_")
                    close(
                        math.fsum(layer[k] or 0 for layer in observed for k in (name, up)),
                        ledger(o, s)["vertical"],
                    )
    assert next(records, None) is None
    if layers:
        assert next(pools, None) is None
    for year in range(first, first + years):
        result = []
        for name in SIX:
            if name not in names:
                continue
            flux = math.fsum(annual[year, name, "summary"])
            close(flux, math.fsum(annual[year, name, "budget"]))
            if layers:
                close(flux, math.fsum(annual[year, name, "detail"]) / math.fsum(areas))
            result.append(flux)
        if case in ("multi", "indian", "late", "spray", "tile"):
            print("annual", case, year, *result)
    print(
        "checked",
        folder.name,
        table.num_rows,
        path.stat().st_size,
        "peak kg",
        dict(peak),
        "largest daily",
        largest,
    )
    if case == "tile":
        for s in (1, 2, 3):
            tile = math.fsum(r["tile"] * r["area_ha"] for k, r in data.items() if k[-1] == s)
            assert tile > 0
            print("tile kg", s, tile)
    if set(SIX) <= set(names):
        costs = []
        for _ in range(11):
            start = perf_counter()
            t = pq.read_table(path, columns=SIX, filters=[("level", "=", "hillslope")])
            sums = [pc.sum(c).as_py() for c in t.columns]
            costs.append((perf_counter() - start) * 1000)
        assert t.num_rows == ndays
        print("query ms", folder.name, round(median(costs[1:]), 3), "period", *sums)


def batches(parent, candidate, base, binary, dest):
    """Mixed union vs isolated completed generations, in both request orders."""
    env = dict(os.environ, WEPP_WQ_CONFIG="stale", WEPP_WQ_LAYER_FILE="obsolete")

    def batch(label, exe, inputs):
        target = dest / label
        paths = []
        for case in inputs:
            src = parent if exe == base else candidate
            runs, stem, text = fixture(src, target / case, case)
            (runs / "phosphorus.txt").write_text("unrelated stale settings")
            if case == "off":
                text = render(runs / "p11.run", hill_id=90, write_pass=True)
                (runs / "p11.wq").write_text("stale")
            else:
                text += f'\n[water_quality]\nconfig="{stem}.wq"\n'
                if case == "mixed" and exe == binary:
                    with (runs / "p1.wq").open("a") as f:
                        print("\n[outputs]\nmeasures=['decay_pesticide_2','runoff_n']\nofes=true", file=f)
            path = runs / "batch.toml"
            path.write_text(text)
            paths.append(path)
        result = subprocess.run(
            [exe, "hillslopes", target / "output", *paths], check=True, env=env, capture_output=True
        )
        assert not result.stdout
        assert not list(target.glob("off/runs/*.wq.csv"))
        return target

    cases = ["mixed", "indian", "off"]
    before = batch("baseline", base, cases)
    joint = batch("joint", binary, cases)
    reverse = batch("reverse", binary, cases[::-1])
    compare(before, joint)
    compare(joint, reverse)
    for ledger in before.glob("*/runs/*.wq.csv"):
        assert (
            digest(ledger)
            == digest(joint / ledger.relative_to(before))
            == digest(reverse / ledger.relative_to(before))
        )
    table = pq.read_table(joint / "output" / FILE)
    assert table.schema.names == KEYS + SIX + ["decay_pesticide_2"]
    assert table.num_rows == 2 * 1095 + 365
    for hill, case in [(1, "mixed"), (2, "indian")]:
        single = batch(f"solo-{hill}", binary, [case])
        ref = pq.read_table(single / "output" / FILE)
        rows = table.filter(pc.equal(table["wepp_id"], hill))
        assert rows.select(ref.schema.names).equals(ref, check_metadata=True)
        if case == "mixed":
            # The reviewed parent must fail on the manifest itself.
            rejected = subprocess.run(
                [base, "run", single / "mixed/runs/batch.toml"], check=False, capture_output=True
            )
            assert rejected.returncode and b"unknown field `outputs`" in rejected.stderr
        for omitted in set(table.schema.names) - set(ref.schema.names):
            assert rows[omitted].null_count == rows.num_rows
    off = batch("disabled", binary, ["off"])
    compare(batch("disabled-parent", base, ["off"]), off)
    assert not (off / "output" / FILE).exists()
    existing = joint / "output" / FILE
    saved = digest(existing)
    failure = subprocess.run(
        [binary, "hillslopes", joint / "output", off / "off/runs/batch.toml"],
        capture_output=True,
        check=False,
    )
    assert failure.returncode and digest(existing) == saved
    print("Mixed, reversed, all-off, isolated and existing destinations passed")


def main(parent, candidate, base, binary, dest):
    paired(parent, candidate)
    dest.mkdir()
    print("binaries", digest(base), digest(binary), "PyArrow", pa.__version__)
    batches(parent, candidate, base, binary, dest)
    extra = (
        SIX
        + fields("runoff sediment vertical", ["pesticide_1"])
        + EXTRA
        + fields(
            "down up lateral mobile applied opening closing plant surface_in sediment_in lateral_in harvest residual"
        )
    )
    timed = extra + fields("suspended routed pending_dissolved pending_attached")
    tests = {
        "multi": [
            None,
            (SIX, False, False),
            (["sediment_p"], False, False),
            (SIX, True, False),
            (SIX, False, True),
            (SIX, True, True),
            (extra, True, True),
        ],
        "late": [(timed, True, True)],
        "tile": [(extra + fields("tile"), True, True)],
        "depth": [(SIX, True, True)],
        "equal": [(SIX, False, True)],
        "coupled": [(extra, True, True)],
        "storm": [(extra, True, True)],
        "spray": [(extra, True, True)],
        "mixed": [(extra + fields("runoff sediment vertical decay mobile", ["pesticide_2"]), True, True)],
        "indian": [None],
        "daily": [None],
        "pullman": [None],
    }
    for case, variants in tests.items():
        ref = dest / (case + "-parent")
        print("batch seconds", ref.name, simulate(base, ref, case, None, parent))
        assert not (ref / "output" / FILE).exists()
        for i, selection in enumerate(variants):
            test = dest / f"{case}-{i}"
            print("batch seconds", test.name, simulate(binary, test, case, selection, candidate))
            compare(ref, test)
            check(test, case, selection)


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
