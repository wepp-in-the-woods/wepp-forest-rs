"""Check untouched Forest bytes with both catalog builders and the Ash reader."""
import hashlib
from pathlib import Path
import sys

import duckdb
import pyarrow.parquet as pq
from wepppy.query_engine.activate import _build_catalog, _build_catalog_subset
from wepppy.wepp.interchange.hill_wat_interchange import load_hill_wat_dataframe
from wepppy.nodb.mods.ash_transport.water_provenance import bind_model_source, model_input_proof
import wepppyo3.wepp_interchange as pin


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


print("extension", sha(Path(pin.__file__).with_name("wepp_interchange_rust.so")))
errors = []
seen = set()
db = duckdb.connect()
for arg in sys.argv[1:]:
    base = Path(arg).resolve()
    files = sorted(base.rglob("*.parquet"))
    assert files
    full = {e["path"]: e for e in _build_catalog(base)}
    refresh = {e["path"]: e for e in _build_catalog_subset(base, base)}
    counts = [0, 0]
    fields = units = 0
    for path in files:
        name = path.relative_to(base).as_posix()
        data = pq.ParquetFile(path)
        schema = data.schema_arrow
        assert schema.metadata[b"field_definitions_version"] == b"1"
        assert schema.metadata[b"schema_version"]
        assert db.execute("select count(*) from read_parquet(?)", [str(path)]).fetchone()[0] == data.metadata.num_rows
        expected = []
        for f in schema:
            annotations = {k.decode(): v.decode() for k,v in f.metadata.items()}
            assert annotations["description"].strip()
            if str(f.type) == "double" and f.name != "value":
                assert annotations["units"].strip(), (path,f)
            fields += 1
            units += "units" in annotations
            expected.append(dict(name=f.name,type=str(f.type),**annotations))
        for i,entries in enumerate((full,refresh)):
            if entries.get(name,{}).get("schema",{}).get("fields") != expected:
                errors.append((i,name))
            else:
                counts[i] += 1
        if path.name not in seen:
            print(path.name, data.metadata.num_rows, len(schema), schema.metadata[b"schema_version"].decode())
            seen.add(path.name)
    print(base, len(files), fields, units, "full/refresh", counts)
    output = base / "output"
    if (output / "interchange/totalwatsed3.parquet").exists():
        total = output / "interchange/totalwatsed3.parquet"
        before = sha(total)
        cache = {}
        frame = load_hill_wat_dataframe(output, 1, collapse="daily", _source_fingerprint_cache=cache)
        bind_model_source(frame,cache)
        assert model_input_proof(frame)["wat_sha256"] == sha(output / "interchange/H.wat.parquet")
        assert before == sha(total)
        print("physical water", frame.shape, frame["Q"].iloc[0])
if errors:
    raise SystemExit(f"catalog mismatch (0 full, 1 refresh): {len(errors)} failures, first {errors[0]}")
