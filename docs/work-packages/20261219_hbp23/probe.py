"""Exercise the pinned groundwater control, its interval candidate or the prototype."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys
import tempfile

import pyarrow.parquet as pq
import wepppyo3
from wepppyo3 import wepp_interchange as reader
from wepppy.wepp.interchange import hill_pass_interchange as converter
from wepppy.wepp.interchange._rust_interchange import WeppInterchangeExecutionError


# Distinguish an old reader rejecting the minor from a new reader retiring the prototype.
CASES = {
    "interval": (2, b"wepp-forest-rs/interval-v1", None),
    "candidate": (3, b"wepp-forest-rs/interval-pollutants-v1", None),
    "parent-prototype": (3, b"wepp-forest-rs/pollutants-v1", "unsupported schema minor"),
    "prototype": (3, b"wepp-forest-rs/pollutants-v1", "regenerate"),
}


def reject(call, message, error=ValueError):
    try:
        call()
    except error as exc:
        if message not in str(exc).lower():
            raise
        return
    raise AssertionError(f"Expected rejection containing {message!r}")


def check(root, data, case):
    minor, producer, failure = CASES[case]
    # Fixture identity only. The native reader must validate the entire file.
    # Producer follows magic, version, byte order, header size, digest and role.
    tag = len(producer).to_bytes(4, "little") + producer
    offset = struct.calcsize("<8sHHBI32sB")
    if data[:12] != b"WFPHBP01" + bytes((2, 0, minor, 0)) or not data.startswith(tag, offset):
        raise ValueError(f"wrong file version or producer for {case}")
    reference = None
    for family in ("auto", "hbp"):
        directory = root / family
        directory.mkdir(parents=True)
        path = directory / "H1.hbp"
        path.write_bytes(data)
        direct = directory / "direct.parquet"

        def columns():
            return reader.hillslope_pass_to_columns(str(path), 1, 2, pass_family=family)

        def parquet():
            return reader.hillslope_pass_files_to_parquet(
                [str(path)], str(direct), 1, 2, pass_family=family
            )

        def convert():
            return converter.run_wepp_hillslope_pass_interchange(
                directory, expected_hillslopes=1, pass_family=family
            )

        if failure:
            reject(columns, failure)
            reject(parquet, failure)
            reject(convert, failure, WeppInterchangeExecutionError)
            assert not direct.exists() and not (directory / "interchange/H.pass.parquet").exists()
        else:
            values = columns()
            parquet()
            table = pq.read_table(direct)
            converted = pq.read_table(convert())
            assert table.schema.equals(converter.SCHEMA, check_metadata=True)
            assert table.to_pydict() == values
            assert table.equals(converted, check_metadata=True)
            assert values["julian"] == list(range(1, 366))
            assert set(values["year"]) == {1} and set(values["wepp_id"]) == {1}
            # Fixed 2.2 midnight control. The last two operands follow all interval values.
            assert values["runvol"][58:60] == [364.82244873, 2744.9587402340003]
            assert values["gwbfv"][58:60] == [20.772708893, 19.552820206]
            assert values["gwdsv"][58:60] == [10.386354446, 9.776410103]
            if reference is not None:
                assert reference == values
            reference = values
        assert path.read_bytes() == data

    reason = failure or "weighted routing requires daily or source-component"
    path = root / "H1.hbp"
    path.write_bytes(data)
    weighted = root / "H2.hbp"
    reject(lambda: reader.ag_fields_hbp_header(str(path)), reason)
    reject(lambda: reader.combine_weighted_hillslope_pass_files(
        [("hill", str(path), 1.0)], str(weighted), 1.0, "p2.cli"
    ), reason)
    assert not weighted.exists() and path.read_bytes() == data
    print(case, hashlib.sha256(data).hexdigest(), failure or "365 rows agree", "routing refused")
    return reference


def main():
    if not __debug__:
        raise RuntimeError("Run the probe with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_root", type=Path)
    parser.add_argument("wepppy_root", type=Path)
    parser.add_argument("pass_file", type=Path)
    parser.add_argument("--case", choices=CASES, required=True)
    parser.add_argument("--control", type=Path, help="matching 2.2 groundwater control")
    args = parser.parse_args()
    if (args.case == "candidate") != bool(args.control):
        parser.error("supply --control exactly for the candidate case")
    print("Python", sys.version.split()[0])
    for module in (wepppyo3, reader, reader.wepp_interchange_rust, converter):
        source = Path(module.__file__).resolve()
        origin = args.wepppy_root if module is converter else args.release_root
        if not source.is_relative_to(origin.resolve()):
            raise ValueError(f"unexpected import {source}")
        print(source, hashlib.sha256(source.read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        result = check(root / args.case, args.pass_file.read_bytes(), args.case)
        if args.control:
            expected = check(root / "interval", args.control.read_bytes(), "interval")
            assert result == expected, "daily columns differ between matched 2.2 and 2.3 passes"


if __name__ == "__main__":
    main()
