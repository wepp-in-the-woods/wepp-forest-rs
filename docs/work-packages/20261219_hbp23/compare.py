"""Run the pinned daily comparison including fractions and all paired shards."""
import hashlib
import importlib.util
import shutil
import tempfile
from pathlib import Path
import subprocess
import sys

import pyarrow.parquet as pq
from wepppyo3 import wepp_interchange as reader
from wepppy.wepp.interchange import hill_pass_interchange as converter

here = Path(__file__).resolve().parent
root, parent = map(Path, sys.argv[1:])
if not __debug__:
    raise RuntimeError("qualification requires assertions")
# The original comparison lives at 09e1354 in the archived interval tree.
spec = importlib.util.spec_from_file_location("historical", parent / "compare.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
subprocess.run(["rustc", "--edition=2024", "-L", "dependency=target/release/deps",
                "--extern", "wepp_forest_input_contract=target/release/libwepp_forest_input_contract.rlib",
                here / "reference.rs", "-o", root / "reference"], check=True)
print(reader.wepp_interchange_rust.__file__)
for manifest in [parent / "fixtures.sha256", here / "paired.sha256"]:
    subprocess.run(["sha256sum", "--quiet", "-c", manifest.resolve()], cwd=root, check=True)

schema = None
total = paired = 0
for minor, name in old.CASES + [(2, "dry/H1.hbp")]:
    path = root / name
    assert path.read_bytes()[10] == minor
    reference = old.reference(root, path)
    if not name.startswith("dry"):
        total += len(reference)
    for label in [""] + (["pair"] if minor == 2 else []) + (
            ["single", "hundred", "changed"] if name.startswith("groundwater") else []):
        shard = root / label / name
        rows = old.reference(root, shard) if label else reference
        assert rows == reference
        if label:
            paired += len(rows)
        for family in ("auto", "hbp"):
            table = old.compare(reader, shard, rows, False, family)
            if schema is None:
                schema = table.schema
            assert schema.equals(table.schema, check_metadata=True)
            if not label and family == "auto":
                control = table
            assert control.equals(table, check_metadata=True)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            copy = directory / shard.name
            shutil.copyfile(shard, copy)
            result = converter.run_wepp_hillslope_pass_interchange(
                directory, expected_hillslopes=1, pass_family="auto")
            converted = pq.read_table(result)
            assert converter.SCHEMA.equals(converted.schema, check_metadata=True)
            assert converted.equals(control)
            assert copy.read_bytes() == shard.read_bytes()
        print(shard.relative_to(root), len(rows), hashlib.sha256(shard.read_bytes()).hexdigest())
assert (total, paired) == (10590, 6574 + 4 * 365)
print(total, "historical rows + 365 dry,", paired, "configured rows")
