"""Exercise the actual release CLI. Run against fresh scratch generations."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile


root = Path(sys.argv[1]).resolve()
exe = root / "candidate"
legacy = root / "baseline"
dry = root / "decks/102"
deck = dry / "v2.run.toml"


def reject(*args):
    p = subprocess.run(args, capture_output=True)
    assert p.returncode > 0 and p.stderr and not p.stdout, (args, p.returncode, p.stderr[:500])
    assert b"panicked" not in p.stderr


valid = deck.read_text()
layout = 'pass_layout = "interval_recharge"'
variants = [
    (layout, ""), (layout, 'pass_layout = "standard"'),
    (layout, 'pass_layout = "forest_sources"'), (layout, layout + "\n" + layout),
    ("runfile-v2", "runfile-v1"), ("runfile-v2", "runfile-v3"),
    ("distributed_hydrology = true", "distributed_hydrology = false"),
    ('water_balance = "hourly"', 'water_balance = "daily"'),
    ('pass = "H102.hbp"', ""), ("H102.hbp", "H101.hbp"),
    ("[inputs]", '[inputs]\ngwcoeff = "gwcoeff.txt"'),
    ("[inputs]", '[inputs]\npollutants = "absent"'),
    ("[inputs]", '[water_quality]\nconfig = "absent"\n[inputs]'),
    ("totalwatsed3 = false", "totalwatsed3 = true"),
    ('format = "parquet"', 'format = "csv"'),
    ("[outputs]", "[outputs]\nrecharge = true"),
]
bad = dry / "negative.run.toml"
for original, replacement in variants:
    assert original in valid
    bad.write_text(valid.replace(original, replacement))
    reject(exe, "write-pass", bad)
bad.unlink()
reject(legacy, "write-pass", deck)
reject(exe, "run", deck)
reject(exe, "write-pass", deck, "--pass-layout", "standard")
cap = json.loads(subprocess.check_output([exe, "capabilities", "--json"]))
assert not {"hbp_write_profiles", "hbp_read_profiles"} & cap.keys()
for v in ("v1", "v2"):
    payload = subprocess.check_output([exe, "write-pass", dry / f"{v}.run.toml"],
                                     env=dict(os.environ, WEPP_PASS_LAYOUT="forest_sources",
                                              WEPP_GWCOEFF="gwcoeff.txt"))
    assert payload == (root / f"{v}-102.hbp").read_bytes()

with tempfile.TemporaryDirectory(dir=root) as scratch:
    dest = Path(scratch)
    reject(exe, "hillslopes", dest, deck, root / "decks/101/v1.run.toml")
    reject(exe, "hillslopes", dest, deck, deck)
    assert not list(dest.rglob("*.hbp")) and not list(dest.rglob("*.parquet"))
    standalone = dest / "standalone"
    subprocess.run([exe, "hillslopes", standalone, root / "decks/2/v2.run.toml"], check=True)
    for name in ("H2.hbp", "interchange/H2.recharge.parquet"):
        assert (standalone / name).read_bytes() == (root / "multi" / name).read_bytes()
    for name, version in (("H.pass.parquet", 2), ("H.reporting.json", 2),
                          ("H102.recharge.parquet", 1)):
        old = dest / name / "interchange" / name
        old.parent.mkdir(parents=True)
        old.write_bytes(b"preserve")
        reject(exe, "hillslopes", old.parent.parent, dry / f"v{version}.run.toml")
        assert old.read_bytes() == b"preserve"
        assert not list(old.parent.parent.rglob("*.hbp"))

# Compare the four adapted histories to the frozen producer. H581 uses the archive.
for hill in (2, 3, 101, 102):
    prior = subprocess.check_output([legacy, "write-pass", root / f"decks/{hill}/v1.run.toml"])
    assert prior == (root / f"v1-{hill}.hbp").read_bytes()
print("Control rejection, legacy parity, stale generation, environment and capability checks passed.")
