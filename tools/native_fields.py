"""Check the ordered Forest field contract independently of legacy annotations."""
import hashlib
import json
from pathlib import Path


def fingerprint(schema):
    fields = []
    for field in schema:
        meta = {k.decode(): v.decode() for k, v in (field.metadata or {}).items()}
        assert meta["description"].strip(), field
        if str(field.type) == "double" and field.name != "value":
            assert meta["units"].strip(), field
        fields.append([field.name, str(field.type), field.nullable, meta])
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def check_schema(name, native, legacy):
    # Same wire format and table versions. Only the Forest field definitions
    # are independent, including the corrections to PASS and ELEMENT units.
    assert native.equals(legacy), name
    assert native.metadata == {**legacy.metadata, b"field_definitions_version": b"1"}, name
    expected = json.loads(Path(__file__).with_suffix(".json").read_text())
    assert fingerprint(native) == expected[name], name
