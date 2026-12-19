"""Check daily reporting and refusal of lossy routing on a scratch copy of H1.hbp."""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile

import pyarrow.parquet as pq
from wepppyo3 import wepp_interchange as reader
from wepppy.wepp.interchange._rust_interchange import WeppInterchangeExecutionError
from wepppy.wepp.interchange.hill_pass_interchange import run_wepp_hillslope_pass_interchange


def reject(call, message, error=ValueError):
    try:
        call()
    except error as exc:
        if message not in str(exc):
            raise
        return
    raise AssertionError(f"Expected rejection containing {message!r}")


def check(root, data, unsupported):
    path = root / "H1.hbp"
    path.write_bytes(data)
    failure = "unsupported schema minor"
    reference = None
    for family in ("auto", "hbp"):
        direct = root / f"direct-{family}.parquet"

        def columns():
            return reader.hillslope_pass_to_columns(str(path), 1, 2, pass_family=family)

        def parquet():
            return reader.hillslope_pass_files_to_parquet(
                [str(path)], str(direct), 1, 2, pass_family=family
            )

        def convert():
            return run_wepp_hillslope_pass_interchange(
                root, expected_hillslopes=1, pass_family=family
            )

        if unsupported:
            reject(columns, failure)
            reject(parquet, failure)
            reject(convert, failure, WeppInterchangeExecutionError)
            assert not direct.exists() and not (root / "interchange/H.pass.parquet").exists()
        else:
            values = columns()
            parquet()
            table = pq.read_table(direct)
            assert table.to_pydict() == values
            assert table.equals(pq.read_table(convert()), check_metadata=True)
            assert values["julian"] == list(range(1, 366))
            assert set(values["wepp_id"]) == {1}
            if reference is not None:
                assert reference == values
            reference = values

    reason = failure if unsupported else "weighted routing requires daily or source-component"
    weighted = root / "H2.hbp"
    reject(lambda: reader.ag_fields_hbp_header(str(path)), reason)
    reject(lambda: reader.combine_weighted_hillslope_pass_files(
        [("hill", str(path), 1.0)], str(weighted), 1.0, "p2.cli"
    ), reason)
    assert not weighted.exists() and path.read_bytes() == data
    print("auto and hbp, both APIs and WEPPpy:", failure if unsupported else "365 rows agree")
    print("AgFields header and composition rejected:", reason)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_root", type=Path)
    parser.add_argument("pass_file", type=Path, help="one common year, hill 1")
    parser.add_argument("--expect-unsupported", action="store_true")
    args = parser.parse_args()
    extension = Path(reader.wepp_interchange_rust.__file__).resolve()
    if not extension.is_relative_to(args.release_root.resolve()):
        raise ValueError(f"unexpected extension {extension}")
    print(sys.version.split()[0], extension, hashlib.sha256(extension.read_bytes()).hexdigest())
    data = args.pass_file.read_bytes()
    print(args.pass_file, data[:12].hex(), hashlib.sha256(data).hexdigest())
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), data, args.expect_unsupported)
