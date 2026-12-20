"""Verify native run outputs for omitted tracing against both routing controls."""
import argparse
import hashlib
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def files(run):
    result = {p.name: digest(p) for p in (run / "output/interchange").iterdir()}
    result["terminal diagnostics"] = digest(run / "stderr")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    reference = files(args.root / "main-0")
    writer = files(args.root / "writer-0")
    channel = "sediment.channel.daily.parquet"
    assert set(writer) - set(reference) == {channel}
    assert reference == {name: value for name, value in writer.items() if name != channel}
    assert "sediment_delivery.hill.parquet" not in writer
    for path in sorted(args.root.iterdir()):
        if path.is_dir():
            expected = reference if path.name.startswith("main-") else writer
            assert files(path) == expected, path
            print(f"{path.name} matched {len(expected)-1} interchange files and terminal diagnostics")
