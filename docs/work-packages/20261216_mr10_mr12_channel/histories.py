"""Check the retained five-deck comparison and read each converted run back as hill 1."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"20261216_mr05_mr06_pass"))
from replay import compare, replay

work = Path(sys.argv[1]).resolve()
binary = Path("target/release/wepp-forest-rs").resolve()
histories = work/"histories"
folders = sorted(histories.glob("*/results"))
assert len(folders) == 5
ofe_days = 0
for folder in folders:
    for view in ("daily", "element", "outlet", "boundary"):
        assert (folder/f"new.{view}").read_bytes() == (folder/f"old.{view}").read_bytes()
    ofe_days += len((folder/"new.daily").read_text().splitlines())-1
    a, b = [(folder/f"{prefix}.hbp").read_bytes() for prefix in ("old", "new")]
    if folder.parent.name == "runs":
        assert a == b
    else:
        assert a[10:12] == b"\x01\x00" and b[10:12] == b"\x02\x00"
    print(folder.parent.name, len(a), len(b))
assert ofe_days == 25567
for name, deck, geometry in [
    ("SI", histories/"runs/runs/p1.run.toml", (2, 2020, 731, 10., 10.)),
    ("rotation", next(histories.glob("corn-*/runs/p2.run.toml")), (1, 1, 2556, 894., 135.9)),
    ("sprinkler", histories/"sprinkler-both/runs/p2.run.toml", (1, 1, 365, 894., 135.9)),
]:
    folder = work/name
    folder.mkdir()
    replay(binary, folder, deck)
    assert compare(folder, *geometry) == 0
