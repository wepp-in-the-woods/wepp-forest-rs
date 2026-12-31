"""Score one alternating GW5 series and verify all native outputs against GW0."""
import csv
import hashlib
from pathlib import Path
import statistics
import sys
import tomllib

bench, gw0 = map(Path, sys.argv[1:])


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(run):
    files = sorted(f for f in (run / "output").rglob("*") if f.is_file())
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(run).as_posix().encode() + b"\0" + bytes.fromhex(digest(f)))
    return len(files), sum(f.stat().st_size for f in files), h.hexdigest(), digest(run / "stderr")


deck = gw0 / "scale/runs/gw.toml"
inputs = tomllib.loads(deck.read_text())["inputs"]
passes = [h["pass_file"] for h in inputs["hillslopes_block"]]
# The snow table contains enums rather than file names. Hash the deck
# first, then the relative name, NUL and binary digest of each input.
key = hashlib.sha256(bytes.fromhex(digest(deck)))
for name in sorted(passes + [v for v in inputs.values() if isinstance(v, str)]):
    key.update(name.encode() + b"\0" + bytes.fromhex(digest(deck.parent / name)))
assert key.hexdigest() == "6bb9a40dbbfd68971d4a8c65ad3c32513b8ca2f6442328dbdcc8c62bdf1391a2"
print("deck and inputs", key.hexdigest())
assert len(passes) == 1000
print("pass bytes", sum((deck.parent / p).stat().st_size for p in passes))
reference = fingerprint(gw0 / "bench/gw0-baseline-2")
print("files, output bytes, output digest, stderr digest", *reference)
rows = list(csv.DictReader((bench / "gw5.csv").read_text().splitlines()))
assert len(rows) == 12
ratios = []
for i in range(1, 7):
    pair = rows[2*i-2:2*i]
    assert pair[0]["model"] == ("candidate" if i % 2 == 0 else "baseline")
    times = {}
    for r in pair:
        assert int(r["repeat"]) == i
        assert (r["threads"], r["cpus"], r["pass_mib"]) == ("8", "16-23", "512")
        assert fingerprint(bench / f'gw5-{r["model"]}-{i}') == reference
        times[r["model"]] = float(r["wall_s"])
    ratios.append(times["candidate"] / times["baseline"])
print("ratios including warmup", *ratios)
score = statistics.median(ratios[1:])
print("median", score, "worst", max(ratios[1:]))
assert score <= 1.05
