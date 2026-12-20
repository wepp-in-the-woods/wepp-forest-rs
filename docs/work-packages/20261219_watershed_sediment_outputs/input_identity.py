"""Hash every named input in a watershed deck, preserving the deck's relative paths."""
import hashlib
from pathlib import Path
import sys
import tomllib


def files(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for v in value:
            yield from files(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from files(v)


for filename in sys.argv[1:]:
    path = Path(filename)
    inputs = tomllib.loads(path.read_text())["inputs"]
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        digest.update(hashlib.file_digest(stream,"sha256").digest())
    names = sorted(set(files(inputs)) - {inputs.get("pass_layout")})
    for name in names:
        digest.update(name.encode()+b"\x00")
        with (path.parent / name).open("rb") as stream:
            digest.update(hashlib.file_digest(stream,"sha256").digest())
    print(digest.hexdigest(), len(names), path, flush=True)
