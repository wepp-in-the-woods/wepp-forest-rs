"""Build paired run files in fresh scratch directories, never in the archive."""
from pathlib import Path
import re
import shutil
import sys
import tomllib

archive, root = map(Path, sys.argv[1:])
for hill, source, years in [(2, "map", 2), (3, "map", 2), (101, "blackwood", 2),
                            (581, "blackwood", 46)]:
    runs = archive / source / "runs"
    prefix = f"p{2 if hill == 3 else hill}"
    deck = (runs / f"{prefix}.run.toml").read_text()
    dest = root / "decks" / str(hill)
    dest.mkdir(parents=True)
    for name in tomllib.loads(deck)["inputs"].values():
        if isinstance(name, str):
            shutil.copyfile(runs / name, dest / name)
    deck = re.sub(r"years = \d+", f"years = {years}", deck)
    if hill == 2:
        slope = dest / "p2.slp"
        lines = slope.read_text().splitlines()
        for i, length in zip((3, 5, 7), ("66.00", "89.00", "44.50")):
            lines[i] = lines[i].replace("66.50", length)
        slope.write_text("\n".join(lines) + "\n")
        (dest / "gwcoeff.txt").write_text("10.0\n0.04\n0.005\n1.0\n")
    if hill == 3:
        deck = deck.replace("hillslope_id = 2", "hillslope_id = 3").replace("H2.hbp", "H3.hbp")
        man = dest / "p2.man"
        man.write_text(man.read_text().replace(
            "0 # ndrain", "1 # ndrain\nTile\nFree drainage\n-\n-\n1\n0.35 0.02 0.10 5.0"
        ).replace("0 \t# Drainage Scenario index (drset)", "1"))
    if hill == 101:
        cli = dest / "p101.cli"
        lines = cli.read_text().splitlines()
        with cli.open("w") as out:
            print(*lines[:15], sep="\n", file=out)
            for row in lines[15:]:
                if row.strip():
                    fields = row.split()
                    assert len(fields) == 13
                    fields[3:7] = ["0.0"] * 4
                    print(*fields, file=out)
        sol = dest / "p101.sol"
        sol.write_text(sol.read_text().replace("\t 0.75\t", "\t 0.01\t"))
    (dest / "v1.run.toml").write_text(deck)
    deck = re.sub(r'^gwcoeff = .*\n', '', deck, flags=re.M)
    deck = deck.replace("runfile-v1", "runfile-v2").replace(
        "[outputs]", '[outputs]\npass_layout = "interval_recharge"')
    (dest / "v2.run.toml").write_text(deck)

# Uniform horizons remove the inherited SCON saturation floor contrast.
dest = root / "decks" / "102"
shutil.copytree(root / "decks" / "101", dest)
for path in dest.glob("*.toml"):
    path.write_text(path.read_text().replace("hillslope_id = 101", "hillslope_id = 102")
                    .replace("H101.hbp", "H102.hbp"))
soil = dest / "p101.sol"
lines = soil.read_text().splitlines()
for j in range(10, 15):
    lines[j] = " ".join(lines[j].split()[:1] + lines[10].split()[1:])
soil.write_text("\n".join(lines) + "\n")
