"""Exercise direct writers on Forest M4 and P11 using WEPPpy as the consumer."""

import argparse
import csv
import subprocess
from importlib import import_module
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from replay_p1 import PIN, ROOT
from run_m4 import fixture
from wepppy.wepp.interchange.hill_wat_interchange import load_hill_wat_dataframe
from wepppy.wepp.interchange.versioning import (
    INTERCHANGE_VERSION,
    read_version_manifest,
)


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
    output = dest / "output"
    subprocess.run(
        [
            binary,
            "hillslopes",
            output,
            "--write-pass",
            "3",
            runs / "p3.run",
            "1",
            runs / "p1.run",
            "2",
            runs / "p2.run",
        ],
        check=True,
    )
    subprocess.run(
        [binary, "watershed", runs / "pw0.run", output, "--parquet"], check=True
    )
    tables = check_tables(output, True)
    compare_pass(output, tables["H.pass"], args.native)
    text = dest / "text"
    subprocess.run([binary, "watershed", runs / "pw0.run", text], check=True)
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
    deck = multi / "p11.run"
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
