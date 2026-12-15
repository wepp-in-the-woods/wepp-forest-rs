"""Exercise direct writers on Forest M4 and P11 using WEPPpy as the consumer."""

from convert_run import stage_control
import argparse
import csv
import shutil
import subprocess
from importlib import import_module
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from outlet_compare import series
from replay_p1 import BINARY, PIN, ROOT
from run_m4 import assemble, fixture
from wepppy.wepp.interchange.hill_wat_interchange import load_hill_wat_dataframe
from wepppy.wepp.interchange.versioning import (
    INTERCHANGE_VERSION,
    read_version_manifest,
)
from wepppy.wepp.interchange.watershed_loss import Loss


def check_tables(output, watershed):
    folder = output / "interchange"
    assert read_version_manifest(folder) == INTERCHANGE_VERSION
    reports = {
        f"H.{n}": f"hill_{n}" for n in ("wat", "soil", "element", "pass", "ebe", "loss")
    }
    if watershed:
        reports.update(
            {
                "chan.out": "watershed_chan_peak",
                "chanwb": "watershed_chanwb",
                "chnwb": "watershed_chnwb",
                "ebe_pw0": "watershed_ebe",
                "soil_pw0": "watershed_soil",
                "tc_out": "watershed_tc_out",
            }
        )
    tables = {}
    for name, key in reports.items():
        schema = import_module(f"wepppy.wepp.interchange.{key}_interchange").SCHEMA
        table = pq.read_table(folder / f"{name}.parquet")
        assert table.schema.equals(schema, check_metadata=True), name
        for field, col in zip(schema, table.columns):
            if pa.types.is_floating(field.type):
                assert np.isfinite(col.drop_null().to_numpy()).all(), (name, field.name)
        print(name, table.num_rows)
        tables[name] = table
    # These non-contoured decks start with no incoming sediment. Signed
    # load increments telescope across the 100 routing cells per OFE.
    events = tables["H.ebe"]
    det = events["Av-det"].to_numpy() * events["Det-Len"].to_numpy()
    dep = events["Av-dep"].to_numpy() * events["Dep-Len"].to_numpy()
    delivery = events["Sed.Del"].to_numpy()
    cells = 100 * max(tables["H.wat"]["ofe_id"].to_numpy())
    error = abs(det + dep - delivery)
    assert (error <= cells * np.finfo(float).eps * (det - dep + delivery)).all()
    print("largest sediment closure residual kg/m", error.max())
    return tables


def compare_pass(output, direct, module):
    # Load the requested WEPPpyo3 build independently of WEPPpy's bundled extension.
    native = import_module(module)
    path = output.parent / "reference.parquet"
    native.hillslope_pass_files_to_parquet(
        [str(p) for p in sorted(output.glob("H*.hbp"))],
        str(path),
        1,
        2,
        pass_family="hbp",
        compression="snappy",
    )
    reference = pq.read_table(path)
    assert reference.schema.equals(direct.schema, check_metadata=True)
    assert len(reference) == len(direct), (
        "use WEPPpyo3 with wepp-gregorian-v1 padding support"
    )
    scaled = {
        "runoff",
        "runvol",
        "sbrunf",
        "sbrunv",
        "drainq",
        "drrunv",
        "tdet",
        "tdep",
        "gwbfv",
        "gwdsv",
    }
    for name in direct.column_names:
        a, b = direct[name], reference[name]
        if name not in scaled:
            assert a.equals(b), name
            continue
        # HBP rounds scaled fields to the nearest 1e-9, then decodes in f64.
        delta = abs(a.to_numpy() - b.to_numpy())
        assert (delta <= 0.5e-9 + 2 * np.spacing(abs(a.to_numpy()))).all(), name
        if delta.max():
            i = int(delta.argmax())
            print(
                name,
                "max",
                delta[i],
                "hill/year/julian",
                *(direct[k][i].as_py() for k in ("wepp_id", "year", "julian")),
                "direct/HBP",
                a[i].as_py(),
                b[i].as_py(),
                "sums",
                a.to_numpy().sum(),
                b.to_numpy().sum(),
            )


def check_timing(reference, tables, module):
    path = reference / "tc_out.parquet"
    import_module(module).watershed_tc_out_to_parquet(
        str(reference / "runs/tc_out.txt"), str(path), 1, 2, start_year=1
    )
    timing = tables["tc_out"]
    native = pq.read_table(path)
    assert timing.schema.equals(native.schema, check_metadata=True)
    events = tables["ebe_pw0"].to_pandas()
    direct = timing.to_pandas()
    selected = events.runoff_volume > np.float32(0.005)
    for key in ("year", "julian", "sim_day_index"):
        assert np.array_equal(direct[key], events.loc[selected, key])
    assert np.array_equal(direct.day, direct.julian)
    # Compare on common dates only. The two routers select different days.
    direct = direct.set_index(["year", "julian"])
    printed = native.to_pandas().set_index(["year", "julian"])
    print(
        "tc_out Rust only",
        direct.index.difference(printed.index).tolist(),
        "Forest only",
        printed.index.difference(direct.index).tolist(),
    )
    for field in timing.column_names[4:]:
        diff = (direct[field] - printed[field]).abs().dropna()
        key = diff.idxmax()
        print(
            field,
            "max",
            diff.loc[key],
            "year/day",
            *key,
            "Rust/Forest",
            direct.loc[key, field],
            printed.loc[key, field],
            "common dates",
            len(diff),
        )


def check_loss(forest, runs, tables, module):
    """Check the wire format with Forest, and the values with the Rust daily series."""
    dest = runs.parent
    output = dest / "output"
    reference = dest / "forest"
    native_runs = assemble(runs, reference)
    (native_runs / "tc.txt").touch()
    for path in output.glob("H*.hbp"):
        shutil.copyfile(path, reference / "output" / path.name)
    binary = reference / BINARY.removesuffix("_hill")
    binary.write_bytes(
        subprocess.check_output(
            ["git", "-C", forest, "show", f"{PIN}:release/{binary.name}"]
        )
    )
    binary.chmod(0o755)
    with (
        (native_runs / "pw0.run").open() as control,
        (reference / "log").open("w") as log,
    ):
        subprocess.run(
            [binary],
            stdin=control,
            cwd=native_runs,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=90,
        )
    assert (
        "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" in (reference / "log").read_text()
    )
    import_module(module).watershed_loss_to_parquet(
        str(reference / "output/loss_pw0.txt"), str(reference), 1, 2
    )

    check_timing(reference, tables, module)
    frames = {}
    for period in ("all_years.", ""):
        for kind in ("hill", "chn", "out", "class_data"):
            key = period + kind
            name = f"loss_pw0.{key}.parquet"
            ref = pq.read_table(reference / name)
            direct = pq.read_table(output / "interchange" / name)
            assert direct.schema.equals(ref.schema, check_metadata=True), name
            assert direct.num_rows == ref.num_rows, name
            for col in ("year", "key", "units", "Type", "wepp_id", "chn_enum", "Class"):
                if col in ref.column_names:
                    assert direct[col].equals(ref[col]), (name, col)
            if kind == "class_data":
                # ANNCHN and ENDCHN print the composition and delivered fractions
                # with different precision for each quantity on this deck.
                for field, digits in [
                    ("Diameter", 3),
                    ("Specific Gravity", 2),
                    ("Pct Sand", 1),
                    ("Pct Silt", 1),
                    ("Pct Clay", 1),
                    ("Pct OM", 1),
                    ("Fraction In Flow Exiting", 3),
                ]:
                    assert np.array_equal(
                        np.round(direct[field].to_numpy(), digits),
                        ref[field].to_numpy(),
                    ), (key, field)
            frames[key] = direct.to_pandas()
            print(name, direct.num_rows)
    assert not (output / "loss_pw0.txt").exists()
    loss = Loss(output / "loss_pw0.txt")
    assert (
        len(loss.hill_tbl),
        len(loss.chn_tbl),
        len(loss.out_tbl),
        len(loss.class_data),
    ) == (3, 1, 11, 5)
    assert loss.wsarea == loss.chn_tbl[0]["Contributing Area"] > 0.0
    assert 0.0 < loss.outlet_fraction_under() < 1.0

    # The HBP reader includes fixed-point storage rounding. All three hills
    # use one daily record per physical date, including no-event baseflow.
    passes = pq.read_table(dest / "reference.parquet").to_pandas()
    passes["sub"] = passes.sbrunv + passes.drrunv
    passes["yield_kg"] = passes.runvol * passes[
        [f"sedcon_{i}" for i in range(1, 6)]
    ].sum(axis=1)
    passes["deposit"] = abs(passes.tdep)
    events = tables["ebe_pw0"].to_pandas()
    water = tables["chnwb"].to_pandas()

    # The two routers can differ with identical HBP forcing. Record the
    # difference at Forest EBE precision separately from writer correctness.
    native = series(reference / "output/ebe_pw0.txt", "event")
    keys = list(zip(events.year, events.julian, events.element_id, strict=True))
    assert set(keys) == native.keys() and len(keys) == len(native)
    for name, index in [("runoff_volume", 0), ("sediment_yield", 2)]:
        printed = np.array([native[key][index] for key in keys])
        direct = events[name].to_numpy()
        delta = abs(printed - direct)
        i = delta.argmax()
        print(
            name,
            "Rust/Forest max",
            delta[i],
            "year/day/element",
            *keys[i],
            "values",
            direct[i],
            printed[i],
            "totals",
            direct.sum(),
            printed.sum(),
        )

    # Sequential f64 summation versus independent grouped sums of nonnegative fluxes.
    def check(a, b):
        np.testing.assert_allclose(a, b, rtol=len(events) * np.finfo(float).eps, atol=0)

    for prefix, years in [("all_years.", [1, 2, 3]), ("", [None])]:
        for year in years:

            def select(df, year=year):
                return df if year is None else df[df.year == year]

            def report(kind, prefix=prefix):
                return select(frames[prefix + kind])

            divisor = 3 if year is None else 1
            grouped = select(passes).groupby("wepp_id").sum(numeric_only=True)
            hills = report("hill").set_index("wepp_id")
            for name, field in [
                ("Runoff Volume", "runvol"),
                ("Subrunoff Volume", "sub"),
                ("Baseflow Volume", "gwbfv"),
                ("Soil Loss", "tdet"),
                ("Sediment Deposition", "deposit"),
                ("Sediment Yield", "yield_kg"),
            ]:
                check(hills[name], grouped[field] / divisor)
            channel = report("chn").iloc[0]
            discharge = select(events).runoff_volume.sum() / divisor
            sediment = select(events).sediment_yield.sum() / divisor / 1000
            check(channel["Discharge Volume"], discharge)
            check(channel["Sediment Yield"], sediment)
            plane = select(water)
            for name, field in [
                ("Upland Charge", "UpStrmQ (mm)"),
                ("Subsuface Flow Volume", "latqcc (mm)"),
            ]:
                check(
                    channel[name],
                    (plane[field] * plane["Area (m^2)"]).sum() / 1000 / divisor,
                )
            rain = plane["P (mm)"].sum() * 10 * loss.wsarea / divisor
            hill_loss = hills["Soil Loss"].sum() / 1000
            channel_loss = channel["Soil Loss"] / 1000
            check(
                report("out").value.iloc[:9],
                [
                    loss.wsarea,
                    rain,
                    0,
                    discharge,
                    hill_loss,
                    channel_loss,
                    sediment,
                    sediment / loss.wsarea,
                    sediment / (hill_loss + channel_loss),
                ],
            )
            check(report("class_data")["Fraction In Flow Exiting"].sum(), 1)
    weights = frames["all_years.chn"]["Sediment Yield"]
    fractions = (
        frames["all_years.class_data"]["Fraction In Flow Exiting"]
        .to_numpy()
        .reshape(-1, 5)
    )
    check(
        frames["class_data"]["Fraction In Flow Exiting"],
        np.average(fractions, axis=0, weights=weights),
    )
    print(
        "WEPPpy LOSS area ha, average annual discharge m3, export tonnes",
        loss.wsarea,
        discharge,
        sediment,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--native", default="wepppyo3.wepp_interchange", help="WEPPpyo3 module name"
    )
    args = parser.parse_args()
    binary = ROOT / "target/release/wepp-forest-rs"
    dest = args.destination.resolve()
    runs = fixture(args.forest, dest, 23)
    (runs / "tc.txt").touch()
    output = dest / "output"
    subprocess.run(
        [
            binary,
            "hillslopes",
            output,
            "--write-pass",
            "3",
            stage_control(runs / "p3.run"),
            "1",
            stage_control(runs / "p1.run"),
            "2",
            stage_control(runs / "p2.run"),
        ],
        check=True,
    )
    subprocess.run(
        [binary, "watershed", stage_control(runs / "pw0.run"), output, "--parquet"], check=True
    )
    tables = check_tables(output, True)
    compare_pass(output, tables["H.pass"], args.native)
    check_loss(args.forest, runs, tables, args.native)
    text = dest / "text"
    subprocess.run([binary, "watershed", stage_control(runs / "pw0.run"), text], check=True)
    events = tables["ebe_pw0"]
    with (text / "water_events.csv").open() as stream:
        for row, event in zip(csv.DictReader(stream), events.to_pylist(), strict=True):
            for field, key in [
                ("year", "year"),
                ("day", "julian"),
                ("element", "element_id"),
            ]:
                assert int(row[field]) == event[key]
            assert float(np.float32(row["volume_m3"])) == event["runoff_volume"]
            assert float(np.float32(row["peak_m3_s"])) == event["peak_runoff"]
            assert float(row["outlet_sediment_kg"]) == event["sediment_yield"]
    print(
        "outlet totals m3, kg",
        *(events[k].to_numpy().sum() for k in ("runoff_volume", "sediment_yield")),
    )
    # Compare every discharge sample at the text writer's three significant digits.
    samples = tables["chan.out"]
    with (text / "chan.out").open() as stream:
        next(stream)
        columns = [
            samples[name].to_numpy()
            for name in (
                "year",
                "julian",
                "Elmt_ID",
                "Chan_ID",
                "Time (s)",
                "Peak_Discharge (m^3/s)",
            )
        ]
        for line, (*key, q) in zip(stream, zip(*columns), strict=True):
            *ids, value = line.split()
            assert list(map(int, ids)) == key and float(value) == float(f"{q:.2e}"), (
                line
            )

    source = "tests/fixtures/mofe_coefficient_ownership/default"
    multi = dest / "multi"
    multi.mkdir()
    for name in (
        "p11.run",
        "p11.cli",
        "p11.man",
        "p11.slp",
        "p11.sol",
        "pmetpara.txt",
        "wepp_ui.txt",
        "snow.txt",
        "gwcoeff.txt",
        "tc.txt",
        "chan.inp",
    ):
        (multi / name).write_bytes(
            subprocess.check_output(
                ["git", "-C", args.forest, "show", f"{PIN}:{source}/{name}"]
            )
        )
    deck = stage_control(multi / "p11.run")
    subprocess.run([binary, "run", deck, "--parquet", multi, "11"], check=True)
    check_tables(multi, False)
    raw = load_hill_wat_dataframe(multi, 11, collapse=None)
    daily = load_hill_wat_dataframe(multi, 11)
    assert len(raw) == 3 * len(daily) == 17532
    assert np.array_equal(daily.Q.to_numpy(), raw[raw.ofe_id == 3].Q.to_numpy())
    rows = csv.DictReader(
        subprocess.check_output([binary, "run", deck], text=True).splitlines()
    )
    for row, (year, julian, ofe, q) in zip(
        rows, raw[["year", "julian", "ofe_id", "Q"]].values, strict=True
    ):
        assert (
            int(row["simulation_year"]) + 1999,
            int(row["julian_day"]),
            int(row["ofe"]),
        ) == (year, julian, ofe)
        assert float(np.float32(row["runoff_mm"])) == q
    print("P11 terminal runoff mm", daily.Q.sum())


if __name__ == "__main__":
    main()
