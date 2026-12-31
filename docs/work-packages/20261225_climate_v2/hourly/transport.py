"""Independent Arrow rewrites and shorter-run prefix check for the CLIGEN handoff."""

from pathlib import Path
import subprocess
import sys
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare import run


def check(root, binary):
    site = Path("tests/fixtures/climate-v3/site.cli.parquet")
    climate = pq.read_table(site)
    field = climate.schema.field(23)
    metadata = pq.read_metadata(site).metadata.copy()
    del metadata[b"ARROW:schema"]
    climate = climate.replace_schema_metadata(metadata)
    original = climate.column(23).to_pylist()
    case = root / "check.cli.parquet"
    for label, typ in [
        ("control", field.type),
        ("variable", pa.list_(field.type.value_field)),
        ("nullable", pa.list_(pa.field("element", pa.float64(), True), 24)),
        ("narrow", pa.list_(pa.field("element", pa.float32(), False), 24)),
        ("short", pa.list_(field.type.value_field, 23)),
        ("long", pa.list_(field.type.value_field, 25)),
        ("nulls", field.type),
    ]:
        width = typ.list_size if pa.types.is_fixed_size_list(typ) else 24
        values = pa.array([(row + [row[-1]])[:width] for row in original], type=typ)
        t = climate.set_column(
            23, field.with_type(typ).with_nullable(label == "nulls"), values
        )
        pq.write_table(t, case, compression="zstd", row_group_size=17)
        r = subprocess.run([binary, "forcing", case], capture_output=True, text=True)
        if label == "control":
            assert r.returncode == 0 and len(r.stdout.splitlines()) == 732, r.stderr
        else:
            assert r.returncode != 0 and not r.stdout and "hourly_air_c" in r.stderr, (
                r.stderr
            )
        print(label, "accepted" if r.returncode == 0 else "rejected")
    for years in [1, 2]:
        path = run(root / str(years), binary, site, "hp", True, years=years)
        if years == 1:
            prefix = path
            continue
        for name in ["H.wat", "chnwb"]:
            file = f"interchange/{name}.parquet"
            first = pq.read_table(prefix / file)
            both = pq.read_table(path / file)
            assert len(first) == 365 and len(both) == 731
            assert first.equals(both.slice(0, 365))
            print(name, "365 daily rows matched")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        check(Path(scratch), Path(sys.argv[1]).resolve())
