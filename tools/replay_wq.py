"""Stage pinned WQ controls, optionally compare native ledgers."""
from convert_run import stage_control
import argparse
import csv
import math
import os
from pathlib import Path
import shutil
import subprocess
from datetime import date, timedelta

ROOT = Path(__file__).resolve().parents[1]
FOREST = "4c46152ccd91a7de8a55fc417b9dbc20814c527e"


# Grand Lake with wet deposition disabled. Surface nitrate (mg N/kg)
# and crop residue decomposition coefficient, including the original pair.
TURNOVER = {
    "no_wet": (1, 0),
    "no_wet_decay": (1, 0.05),
    "no_wet_rich": (20, 0),
    "no_wet_rich_decay": (20, 0.05),
}


def stage(work, forest):
    work.mkdir(parents=True)
    fixtures = work / "tests/fixtures"
    archive = subprocess.check_output(["git", "-C", forest, "archive", FOREST,
        "tests/fixtures/delicate_game_pw0/runs", "tests/fixtures/wepp_wq_hillslope",
        "tests/fixtures/mofe_coefficient_ownership/default", "tests/fixtures/wepp_wq_annual_harvest",
        "tests/fixtures/wepp_wq_indian_head"])
    subprocess.run(["tar", "-xC", work], input=archive, check=True)
    shutil.copytree(fixtures / "wepp_wq_indian_head", work / "indian/runs")
    # Synthetic wheat treatment, separate from the original field control.
    # The stock database delivers 75% of nominal mass. June 9 has 10.2 mm rain.
    treated = work / "indian_spray"
    shutil.copytree(work / "indian", treated)
    (treated / "output").mkdir()
    schedule = treated / "runs/p2.chmmgt"
    lines = schedule.read_text().splitlines()
    assert lines[6] == "2"
    lines[6] = "3"
    lines.append("2017 6 8 0 4 0 0 1 0 0 1 0 0 0 0")
    schedule.write_text("\n".join(lines) + "\n")
    runs = work / "control/runs"
    runs.mkdir(parents=True)
    for src in (fixtures / "delicate_game_pw0/runs").iterdir():
        if src.name in ("chan.inp", "chntyp.txt", "gwcoeff.txt", "pmetpara.txt",
                        "snow.txt", "wepp_ui.txt", "tc.txt") or src.name in {
                            "p1." + ext for ext in ("run", "cli", "man", "sol", "slp")}:
            shutil.copy(src, runs)
    deck = runs / "p1.run"
    deck.write_text(deck.read_text().replace(".pass.dat", ".hbp"))
    shutil.copytree(fixtures / "wepp_wq_hillslope", runs, dirs_exist_ok=True)
    cli = runs / "p1.cli"
    lines = cli.read_text().splitlines()
    for i in [4, *range(15, len(lines))]:
        row = lines[i].split()
        if i == 4:
            row[4] = "2005"
        else:
            row[2] = str(int(row[2]) + 2004)
        lines[i] = " ".join(row)
    cli.write_text("\n".join(lines) + "\n")
    air = runs / "air"
    lines = air.read_text().splitlines()
    lines[9], lines[14], lines[15], lines[16], lines[18] = "1", "2", "1", "3", "1 2 3"
    air.write_text("\n".join(lines) + "\n")
    for case in ("split", "control"):
        dest = work / case / "runs"
        if case == "split":
            shutil.copytree(runs, dest)
        path = dest / "manage"
        lines = path.read_text().splitlines()
        for i in range(10, 13):
            row = lines[i].split()
            row[0] = "2007"
            if case == "control":
                row[2] = "28"
            lines[i] = " ".join(row)
        path.write_text("\n".join(lines) + "\n")
    for case in ("indian", "control", "split"):
        (work / case / "output").mkdir()

    shutil.copytree(work / "control", work / "zero_organic_n")
    soil = work / "zero_organic_n/runs/p1.chm"
    text = soil.read_text()
    assert "organic_n = [1, 1, 1]" in text
    soil.write_text(text.replace("organic_n = [1, 1, 1]", "organic_n = [0, 1, 1]"))

    shutil.copytree(work / "control", work / "no_wet")
    air = work / "no_wet/runs/air"
    lines = air.read_text().splitlines()
    lines[9] = "0"
    air.write_text("\n".join(lines) + "\n")

    for case, (nitrate, decay) in TURNOVER.items():
        if case == "no_wet":
            continue
        dest = work / case
        shutil.copytree(work / "no_wet", dest)
        soil = dest / "runs/p1.chm"
        text = soil.read_text()
        assert "nitrate_n = [1, 1, 1]" in text
        soil.write_text(text.replace("nitrate_n = [1, 1, 1]", f"nitrate_n = [{nitrate}, 1, 1]"))
        crop = dest / "runs/crop"
        lines = crop.read_text().splitlines()
        row = lines[10].split()
        assert row[:2] == ["1", "crop"] and row[31] == "0"
        row[31] = str(decay)  # rsdco_pl follows the ID, name and 29 numeric fields.
        lines[10] = " ".join(row)
        crop.write_text("\n".join(lines) + "\n")

    # INFILE reads root mass then buried residue (smrm1) in kg/m².
    shutil.copytree(work / "no_wet", work / "no_wet_unburied")
    management = work / "no_wet_unburied/runs/p1.man"
    lines = management.read_text().splitlines()
    assert lines[40].split() == ["0.10000", "0.10000"]
    lines[40] = "0.10000 0.00000"
    management.write_text("\n".join(lines) + "\n")

    for case in ("annual", "silage"):
        dest = work / case / "runs"
        shutil.copytree(runs, dest)
        shutil.copytree(fixtures / "wepp_wq_annual_harvest", dest, dirs_exist_ok=True)
        if case == "silage":
            man = dest / "p1.man"
            man.write_text(man.read_text().replace("6 \t# Residue management option (resmgt)", "3\n236", 1))

    # Use P11's three real soil profiles, with unequal lengths and chemistry
    # confined to the first element. Only one upstream spray is scheduled.
    dest = work / "multi/runs"
    shutil.copytree(fixtures / "mofe_coefficient_ownership/default", dest)
    shutil.copytree(fixtures / "wepp_wq_hillslope", dest, dirs_exist_ok=True)
    slope = dest / "p11.slp"
    slope.write_text(slope.read_text().replace("5 3.60", "5 7.20", 1))
    (dest / "cropReferenceNumbers.dat").write_text("Tah_4899 1\nOFE2_Tah 1\nOFE3_Tah 1\n")
    deck = dest / "p11.run"
    deck.write_text(deck.read_text().replace("\n16\n0", "\n3\n0"))
    manage = (dest / "manage").read_text().splitlines()
    (dest / "quiet").write_text("\n".join(manage[:6]+["0"]+manage[7:10])+"\n")
    (dest / "manage").write_text("\n".join(manage[:10]+["2000"+s[1:] for s in manage[10:]])+"\n")
    soil = (dest / "p1.chm").read_text().replace("[1, 1, 1]", "[1, 1, 1, 1, 1]")
    (dest / "up.chm").write_text(soil)
    (dest / "down.chm").write_text(soil.split("[[pesticide]]")[0])
    # Persistent tracer makes sediment and dissolved pesticide observable.
    pest = dest / "pest"
    pest.write_text(pest.read_text().replace("1 test 1 1 1 1 1 1 1", "1 test 500 1 50 500 1 1 1"))
    header, table = (dest / "p1.wq").read_text().split("[[ofe]]")
    tables = []
    for i in (3, 1, 2):
        t = table.replace("id = 1", f"id = {i}").replace("[1, 0, 0]", "[1,0,0,0,0]")
        t = t.replace("p1.chm", "up.chm" if i == 1 else "down.chm")
        if i != 1:
            t = t.replace('"manage"', '"quiet"')
        tables.append("[[ofe]]" + t)
    (dest / "p11.wq").write_text(header + "".join(tables))

    for case in ("unfertilized", "limited", "p_limited"):
        dest = work / case / "runs"
        shutil.copytree(work / "indian/runs", dest)
        manage = dest / "p2.chmmgt"
        lines = manage.read_text().splitlines()
        manage.write_text("\n".join(lines[:6]+["0"]+lines[7:10])+"\n")
        if case != "unfertilized":
            names = ("nitrate_n", "ammonium_n", "organic_n") if case == "limited" else ("labile_p", "organic_p")
            with (dest / "p2.chm").open("a") as out:
                print("\n[initial]", file=out)
                for name in names:
                    print(name, "=", [0]*10, file=out)


    # Mixed inline compost and a second parent compound on the first day.
    mixed = work/"mixed/runs"
    shutil.copytree(runs, mixed)
    with (mixed/"pest").open("a") as out:
        print("\n2 trace 500 0.4 3 30 0.75 5 0", file=out)
    manage = mixed/"manage"
    lines = manage.read_text().splitlines()[:10]
    lines[6] = "2"
    lines.extend(["2005 1 1 0 4 0 0 2 0 0 2 0 0 0 0",
                  "2005 1 1 0 3 0.25 0 10 10 5 0 30 10 50 1"])
    manage.write_text("\n".join(lines)+"\n")
    daily = work / "daily/runs"
    shutil.copytree(runs, daily)
    (daily / "wepp_ui.txt").unlink()
    dest = work / "rescue/runs"
    shutil.copytree(work/"limited/runs", dest)
    shutil.copy(work/"indian/runs/p2.chmmgt", dest)


def read_rows(path):
    with path.open() as stream:
        for row in csv.DictReader(stream):
            # A rolling peak can be unavailable on a wet day.
            values = {k: float(v) for k, v in row.items()
                      if not (k == "peak_5min_mm_h" and v == "")}
            assert all(map(math.isfinite, values.values())), row
            yield values


def key(r):
    dt = date(*[int(r[k]) for k in ("year", "month", "day")])
    return int(r["ofe"]), dt.year, dt.timetuple().tm_yday, int(r["species"])


def audit(folder, first, years, planes, species):
    data = {}
    daily = list(read_rows(folder / "daily.csv"))
    expected = (date(first+years, 1, 1)-date(first, 1, 1)).days * planes
    assert len(daily) == expected
    for r in read_rows(folder / "ledger.csv"):
        idx = key(r)
        assert idx not in data and r["julian_day"] == idx[2], idx
        data[idx] = r
    assert len(data) == expected * species
    prior = {}
    pending = {}
    snow_n = {}
    for i, host in enumerate(daily):
        dt = date(first, 1, 1)+timedelta(days=i//planes)
        plane = i % planes + 1
        j = dt.timetuple().tm_yday
        assert (host["ofe"], host["simulation_year"], host["julian_day"]) == (plane, dt.year-first+1, j)
        for s in range(1, species+1):
            r = data[plane, dt.year, j, s]
            if s == 1:
                # Reconstruct the mixed snow stock independently from WAT depths.
                # Retained N follows the remaining snow water, including at New Year.
                swe, liquid = host["snow_water_mm"], host["liquid_input_mm"]
                available = snow_n.get(plane, 0.) + r["wet"] + r["dry"]
                held = available * swe / (swe + liquid) if swe > 0 else 0.
                assert math.isclose(r["snow"], held, rel_tol=2e-7, abs_tol=1e-10), (dt, plane, r["snow"], held)
                snow_n[plane] = r["snow"]
                if folder.name in ("annual", "silage"):
                    # 2 mg nitrate N/L on all new precipitation, even on melt days.
                    expected_wet = host["precipitation_mm"] * 0.02
                    assert math.isclose(r["wet"], expected_wet, rel_tol=1e-7), (dt, r["wet"], expected_wet)
            assert r["outlet"] == int(plane == planes)
            assert r["opening"] == prior.get((plane, s), r["opening"])
            prior[plane, s] = r["closing"]
            pools = "plant surface snow mobile ammonium fresh active_organic stable_organic sorbed fixed".split()
            pools.extend(k for k in ("suspended", "routed_dissolved") if k in r)
            assert all(r[k] >= 0 for k in pools)
            assert math.isclose(math.fsum(r[k] for k in pools), r["closing"], rel_tol=1e-12, abs_tol=1e-13)
            sources = "applied wet dry fixation residue_added surface_in sediment_in lateral_in".split()
            sinks = "residue_removed runoff sediment lateral_out bottom gas decay harvest grazed".split()
            if "tile" in r:
                sinks.append("tile")
                assert host["tile_mm"] > 0 or r["tile"] == 0
            assert all(r[k] >= 0 for k in sources+sinks)
            residual = math.fsum([r["opening"], -r["closing"]]+[r[k] for k in sources]+[-r[k] for k in sinks])
            assert abs(residual) < 1e-10 and abs(r["scaled_residual"]) < 1e-12, (dt, r)
            assert math.isclose(r["gas"], r["denitrification"]+r["volatilization"])
            assert 0 <= r["stress"] <= 1
            for mass, carrier in [("runoff", "qofe_mm"), ("sediment", "sed_leave_kg_m"),
                                  ("lateral_out", "lateral_flow_mm"), ("bottom", "deep_percolation_mm")]:
                assert host[carrier] > 0 or r[mass] == 0, (dt, mass, r[mass])
            if plane > 1:
                up = data[plane-1, dt.year, j, s]
                for src, dst, stock in [("runoff", "surface_in", "pending_dissolved_kg"),
                                        ("sediment", "sediment_in", "pending_attached_kg"),
                                        ("lateral_out", "lateral_in", None)]:
                    opening = pending.get((plane, s, src), 0.)
                    closing = r.get(stock, 0.)
                    assert closing >= 0
                    assert math.isclose(up[src]*up["area_ha"] + opening, r[dst]*r["area_ha"] + closing,
                                        rel_tol=1e-12, abs_tol=1e-15)
                    pending[plane, s, src] = closing
    print(folder.name, len(data), "max residual kg/ha, scaled",
          *(max(abs(r[k]) for r in data.values()) for k in ("residual", "scaled_residual")))
    return data


def compare(writer, case, data, reference, first_writer=None):
    native = {}
    for row in read_rows(reference):
        idx = key(row)
        assert idx not in native, (case, "duplicate Forest row", idx)
        native[idx] = row
    assert data.keys() == native.keys(), (case, "unpaired", sorted(data.keys() ^ native.keys())[:5])
    groups = {}
    for idx in sorted(data):
        r, f = data[idx], native[idx]
        assert math.isclose(r["area_ha"], f["area_ha"], rel_tol=2e-6), (case, idx, r["area_ha"], f["area_ha"])
        groups.setdefault((idx[0], idx[3]), []).append(idx)
    for (plane, species), keys in groups.items():
        for field in ("opening closing applied wet dry fixation gas decay harvest runoff sediment "
                      "lateral_out bottom burial lateral_in tile").split():
            def value(model, k):
                # Rust omits the tile column on undrained histories.
                return model[k].get(field, 0.) if field == "tile" and model is data else model[k][field]

            def summary(model):
                if field == "opening":
                    return value(model, keys[0])
                if field == "closing":
                    return value(model, keys[-1])
                return math.fsum(value(model, k) for k in keys)

            def gap(k):
                return abs(value(data, k) - value(native, k))

            peak = max(keys, key=gap)
            writer.writerow([case, species, field, summary(native), summary(data), *peak[:3],
                             value(native, peak), value(data, peak), gap(peak)])
            if first_writer is not None:
                # Screen out mixed-precision noise. Keep every peak and total above.
                misses = [k for k in keys if not math.isclose(value(data, k), value(native, k),
                                                              abs_tol=1e-6, rel_tol=1e-6)]
                if misses:
                    k = misses[0]
                    first_writer.writerow([case, plane, species, field, len(keys), len(misses),
                                           *k[1:3], value(native, k), value(data, k)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--binary", type=Path, default=ROOT/"target/release/wepp-forest-rs")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--washington", action="store_true")
    args = parser.parse_args()
    work = args.destination.resolve()
    stage(work, args.forest)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    cases = dict(indian=("p2", 2017, 1, 1, 2), control=("p1", 2005, 3, 1, 3),
                 multi=("p11", 2000, 3, 3, 3))
    controls = ("split", "annual", "silage", "daily", *TURNOVER, "no_wet_unburied", "zero_organic_n")
    cases.update({k: cases["control"] for k in controls})
    cases.update({k: cases["indian"] for k in ("unfertilized", "limited", "p_limited")})
    cases["rescue"] = cases["indian"]
    cases["indian_spray"] = ("p2", 2017, 1, 1, 3)
    cases["mixed"] = ("p1", 2005, 3, 1, 4)
    if args.washington:
        import zipfile
        archive = work/"washington.zip"
        archive.write_bytes(subprocess.check_output(["git", "-C", args.forest, "show",
            FOREST+":docs/release-notes/wepp_261210_wqbeta6/washington-decks.zip"]))
        with zipfile.ZipFile(archive) as z:
            z.extractall(work)
        cases.update({"pullman-soiln": ("p2", 1, 30, 1, 2), "pullman-stock": ("p2", 1, 30, 1, 2),
                      "wilke-season": ("p2", 2023, 2, 1, 2)})
    binary = args.binary.resolve()
    biomass = {}
    with (work/"comparison.csv").open("w", newline="") as stream, (work/"first.csv").open("w", newline="") as firsts:
        first_writer = csv.writer(firsts, lineterminator="\n")
        first_writer.writerow("deck ofe species field days outside year julian_day forest_day rust_day".split())
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("deck species field forest_period rust_period ofe year julian_day forest_day rust_day max_abs_gap".split())
        for case, (stem, first, years, planes, species) in cases.items():
            folder = work/case
            runs = folder/"runs"
            deck = stem+".run"
            manifest = stem+".wq"
            cmd = [binary, "run", stage_control(runs/deck)]
            if args.native:
                copy = work/(case+"-native")
                shutil.copytree(folder, copy)
                (copy/"output").mkdir(exist_ok=True)
                native_env = dict(env, WEPP_WQ_CONFIG=str(copy/"runs"/manifest),
                                  WEPP_WQ_BUDGET_FILE=str(copy/"ledger.csv"))
                log = subprocess.check_output([args.native.resolve()], cwd=copy/"runs", env=native_env,
                                              input=(copy/"runs"/deck).read_bytes())
                (copy/"native.log").write_bytes(log)
                assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
            if args.baseline and case in ("indian", "control", "multi", "annual", "silage"):
                for view in ("daily", "harvest"):
                    # Only the historical executable takes the legacy view flag.
                    flags = [] if view == "daily" else ["--output", view]
                    old = subprocess.check_output([args.baseline.resolve(), *cmd[1:], *flags], env=env, cwd=runs)
                    current = stage_control(runs/deck, csv_view=view)
                    assert old == subprocess.check_output([binary, "run", current], cwd=runs)
            wq = dict(config=manifest, budget=folder/"ledger.csv")
            if case in ("indian", "control", "multi", "zero_organic_n"):
                wq["layers"] = folder/"layers.csv"
            current = stage_control(runs/deck, water_quality=wq)
            with (folder/"daily.csv").open("wb") as out:
                subprocess.run([binary, "run", current], cwd=runs, stdout=out, check=True)
            data = audit(folder, first, years, planes, species)
            if "layers" in wq:
                layers = {"indian": 10, "control": 3, "multi": 5, "zero_organic_n": 3}[case]
                pools = "mobile ammonium fresh active_organic stable_organic sorbed fixed".split()
                rows = read_rows(folder/"layers.csv")
                for idx, record in data.items():
                    sums = dict.fromkeys(pools, 0.)
                    for layer in range(1, layers+1):
                        row = next(rows)
                        assert key(row) == idx and row["layer"] == layer
                        for k in pools:
                            sums[k] += row[k]
                    assert all(math.isclose(record[k], sums[k], abs_tol=1e-12) for k in pools)
                assert next(rows, None) is None
            if args.native:
                compare(writer, case, data, work/(case+"-native")/"ledger.csv", first_writer)
            def total(field, s):
                return math.fsum(r[field] for k, r in data.items() if k[3] == s)
            if case in ("control", "split"):
                for s in (1, 2, 3):
                    day = 59 if case == "control" else (44 if s == 3 else 43)
                    events = [(k, r["applied"], r["operations"]) for k, r in data.items() if k[3] == s and r["operations"]]
                    assert events == [((1, 2007, day, s), [4, 1, 1][s-1], 1 if s == 3 else 2)]
                assert data[1, 2005, 1, 3]["opening"] == 4
                assert total("decay", 3) > 0 and total("denitrification", 1) > 0
            if case == "zero_organic_n":
                # Grand Lake thaw, 2005-03-02. The surface humus N donor is empty.
                assert data[1, 2005, 60, 1]["top_temp_c"] <= 0 < data[1, 2005, 61, 1]["top_temp_c"]
                surface = {key(r): r for r in read_rows(folder/"layers.csv")
                           if r["layer"] == 1 and r["year"] == 2005 and r["julian_day"] in (60, 61)}
                n = surface[1, 2005, 60, 1]
                assert n["active_organic"] == n["stable_organic"] == 0
                # Only surface residue decomposes here. Active P receives the
                # retained fifth plus immobilization, with no humus P loss.
                before, after = (surface[1, 2005, j, 2] for j in (60, 61))
                retained = 0.2 * (before["fresh"] - after["fresh"])
                expected = before["active_organic"] + retained + data[1, 2005, 61, 2]["immobilized"]
                assert math.isclose(after["active_organic"], expected, rel_tol=1e-12)
                assert data[1, 2007, 59, 3]["applied"] == 1
            if case in TURNOVER:
                # Grand Lake has a single buried cohort and no residue inputs.
                # At thaw nitrate is abundant enough to meet the carbon deficit.
                cold, thaw = (data[1, 2005, j, 1] for j in (60, 61))
                assert cold["top_temp_c"] <= 0 < thaw["top_temp_c"]
                assert cold["immobilized"] == 0
                released = cold["fresh"] - thaw["fresh"]
                fraction = released / cold["fresh"]
                carbon = cold["fresh"] / 0.0015 * 0.58
                expected = fraction * carbon / 25 - released
                assert math.isclose(thaw["immobilized"], expected, rel_tol=1e-10)
                if case == "no_wet_rich_decay":
                    assert fraction > 0.001
                else:
                    assert math.isclose(fraction, 0.0001)
                if case != "no_wet":
                    assert (folder/"daily.csv").read_bytes() == (work/"no_wet/daily.csv").read_bytes()
                    if args.native:
                        water = "output/H1.wat.dat"
                        assert (copy/water).read_bytes() == (work/"no_wet-native"/water).read_bytes()
            if case in TURNOVER or case == "no_wet_unburied":
                assert total("wet", 1) == 0
                if args.native:
                    assert all(r["wet"] == 0 for r in read_rows(work/(case+"-native")/"ledger.csv"))
            if case == "no_wet_unburied":
                assert data[1, 2005, 1, 1]["fresh"] == 0
                assert total("immobilized", 1) == 0
                # First thaw, all three layers. Equal organic N and P concentrations,
                # 2% active P and no fresh residue. Use N before mineralization.
                assert data[1, 2005, 60, 2]["mineralized"] == 0
                expected_p = 3 * 1.4 * 0.0003 * 0.02
                assert math.isclose(data[1, 2005, 61, 2]["mineralized"], expected_p, rel_tol=1e-12)
            if case == "control":
                first_n = data[1, 2005, 1, 1]
                assert math.isclose(first_n["wet"], 4.3 * 2 * 0.01, abs_tol=1e-8)
                assert first_n["snow"] == first_n["wet"]
            if case == "indian_spray":
                # Isolate the application from initial stocks and nutrient inputs.
                assert (folder/"daily.csv").read_bytes() == (work/"indian/daily.csv").read_bytes()
                spray = [data[1, 2017, j, 3] for j in range(1, 366)]
                assert all(r["closing"] == 0 for r in spray[:158])
                assert spray[158]["opening"] == 0 and spray[158]["applied"] == 0.75
                assert total("operations", 3) == 1 and total("applied", 3) == 0.75
                assert spray[158]["plant"] > 0 and spray[158]["mobile"] > 0
                assert spray[159]["washoff"] > 0 and total("runoff", 3) > 0
                if args.native:
                    native = [r for r in read_rows(work/"indian_spray-native/ledger.csv")
                              if r["species"] == 3]
                    assert [(key(r), r["applied"]) for r in native if r["applied"]] == [
                        ((1, 2017, 159, 3), 0.75)]
                    assert native[158]["opening"] == 0
            if case == "mixed":
                for s, amount in enumerate((4, 1.5, 0, 1.5), 1):
                    assert math.isclose(total("applied", s), amount)
                assert total("decay", 4) > 0
            if case == "indian":
                n = data[1, 2017, 125, 1]
                assert math.isclose(n["applied"], 150, abs_tol=1e-5) and n["operations"] == 2
                assert data[1, 2017, 125, 2]["applied"] == 13.092
                assert total("applied", 1) == n["applied"]
                temp = sum(data[1, 2017, j, 1]["top_temp_c"] for j in range(125, 242))/117
                print("May 5 through Aug 29 mean C", temp)
                assert abs(temp-17.87) < 3
                assert all(total(k, 1)>0 for k in ("denitrification", "nitrified", "volatilization", "uptake"))
                for s in (1, 2):
                    assert data[1, 2017, 241, s]["harvest"] > 0 and data[1, 2017, 241, s]["plant"] == 0
            if case in ("annual", "silage"):
                assert math.isclose(data[1, 2005, 1, 1]["snow"], 0.086, rel_tol=1e-7)
                assert math.isclose(data[1, 2005, 44, 1]["wet"], 0.046, rel_tol=1e-7)
                assert data[1, 2005, 44, 1]["snow"] == 0
                # Day 288 starts winter wheat after the summer harvest.
                # Preserve the live crop's N limitation across the year boundary.
                for year, day in [(2005, 297), (2005, 365), (2006, 1)]:
                    wheat = data[1, year, day, 1]
                    assert 0 < wheat["plant"] < wheat["demand"]
                    assert 0 <= wheat["stress"] < 1, (case, year, day, wheat)
                for year in (2005, 2007):
                    for s in (1, 2):
                        assert data[1, year, 236 if case=="silage" else 237, s]["harvest"] > 0
                assert total("fixation", 1) > 0
            if case == "multi":
                assert len({r["area_ha"] for r in data.values()}) > 1
                assert total("lateral_in", 3)>0 and total("surface_in", 3)>0
            if case in ("unfertilized", "limited", "p_limited"):
                assert total("applied", 1) == total("applied", 2) == 0
            if case.startswith("pullman"):
                assert total("sediment", 2) > 0 and total("harvest", 1) > 0
            biomass[case] = max(r["biomass_kg_ha"] for r in data.values())
    print("Peak biomass kg/ha", biomass)
    assert biomass["unfertilized"] > max(biomass["limited"], biomass["p_limited"])
    assert biomass["rescue"] > biomass["limited"]
    for name, old, new in [("manage", "2007 2 28", "2007 2 30"), ("manage", "0 3 0.5", "0 11 0.5"),
                           ("p1.wq", "stock_rate = 0.8", "stock_rate = nan"),
                           ("p1.chm", "ubn =", "typo ="), ("p1.chm", "nitrate_n = [1, 1, 1]", "nitrate_n = [1]"),
                           ("cropReferenceNumbers.dat", "2823", "9999"), ("pest", "1 test", "2 test"),
                           ("air", "1 2 3", "1 2 oops")]:
        runs = work/"control/runs"
        path = runs/name
        text = path.read_text()
        assert old in text
        path.write_text(text.replace(old, new, 1))
        invalid = dict(config="p1.wq", budget=work/(name+new.replace("/", "_")+".bad"))
        result = subprocess.run([binary, "run", stage_control(runs/"p1.run", water_quality=invalid)], cwd=runs, capture_output=True)
        path.write_text(text)
        assert result.returncode and b"panic" not in result.stderr and not result.stdout, (name, result.stderr)
    print("WQ histories and invalid inputs verified")


if __name__ == "__main__":
    main()
