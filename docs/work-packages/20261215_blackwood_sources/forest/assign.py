"""Build the Blackwood forest reference from a calibrated, uncorrected-width deck."""

import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CAL = HERE.parents[1] / "20261215_blackwood_calibration"
PROJECT = Path("/wc1/runs/th/throbbing-sylvan")
src, dest = (Path(x).resolve() for x in sys.argv[1:])
land = pd.read_parquet(PROJECT / "landuse/landuse.parquet").set_index("wepp_id")
soil = pd.read_parquet(PROJECT / "soils/soils.parquet").set_index("wepp_id")
rock = soil[soil.mukey.str.startswith("1652136-")]
group = land.loc[rock.index].sort_index()
assert group.topaz_id.equals(rock.topaz_id.sort_index())
bare = group[group.key.astype(str) == "31"]
forest = group[group.key.astype(str) == "42"]
assert list(bare.index) == [334, 535, 547, 550, 556]
assert len(forest) == 7 and len(group) == 12
assert (
    forest.disturbed_class.eq("forest").all() and bare.disturbed_class.eq("bare").all()
)
assert forest.man_fn.eq("UnDisturbed/Old_Forest.man").all()
runs = src / "runs"
for ext in ["man", "sol"]:
    for subset in [forest, bare]:
        assert len({(runs / f"p{i}.{ext}").read_bytes() for i in subset.index}) == 1
for h in group.index:
    lines = (runs / f"p{h}.sol").read_text().splitlines()
    assert "# Mukey: 1652136" in lines and lines[-1].split() == [
        "1",
        "10000.0",
        "0.0025",
    ]
    assert f"'{group.loc[h, 'disturbed_class']}'" in lines[-5]
# PMET lookup is by plant name. The calibrated file already contains the forest plant.
plant = (runs / "p534.man").read_text().splitlines()[8]
pm = (runs / "pmetpara.txt").read_text().splitlines()[1:]
assert {tuple(r.split(",")[1:3]) for r in pm if r.startswith(plant + ",")} == {
    ("0.65", "0.8")
}

dest.mkdir()
subprocess.run(
    [sys.executable, "-B", CAL / "widths.py", src, dest / "widths"], check=True
)
shutil.copytree(runs, dest / "runs")
(dest / "output").mkdir()
shutil.copyfile(dest / "widths/runs/pw0.slp", dest / "runs/pw0.slp")
shutil.rmtree(dest / "widths")
for h in bare.index:
    for ext in ["man", "sol"]:
        shutil.copyfile(runs / ("p534." + ext), dest / f"runs/p{h}.{ext}")
bare[["topaz_id", "key"]].rename(columns={"key": "original_key"}).assign(
    assigned_key=42, mukey=1652136, donor=534
).to_csv(dest / "assignment.csv")
