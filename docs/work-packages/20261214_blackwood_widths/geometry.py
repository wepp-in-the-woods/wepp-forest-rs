"""Check the WBT correction independently and map Peridot widths to WEPP IDs."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

archive = Path(sys.argv[1])


def state(name):
    return json.loads((archive / f"{name}.nodb").read_text())["py/state"]


assert state("watershed")["_bieger2015_widths"]
floor = state("wepp")["_minimum_channel_width_m"]
assert floor == 0.305
old = pd.read_csv(archive / "dem/wbt/netw.tsv", sep="\t").set_index("topaz_id")
new = pd.read_csv("dem/wbt/netw.tsv", sep="\t").set_index("topaz_id").loc[old.index]
assert old.drop(columns="areaup").equals(new.drop(columns="areaup"))
with rasterio.open("dem/wbt/floaccum.tif") as f:
    # WBT TSV us_x is row, us_y is column. TOPAZ excludes the node itself.
    expected = (f.read(1)[new.us_x, new.us_y] - 1) * np.prod(f.res)
    assert np.array_equal(expected, new.areaup)
with (
    rasterio.open("dem/wbt/subwta.tif") as a,
    rasterio.open(archive / "dem/wbt/subwta.tif") as b,
):
    assert a.transform == b.transform and np.array_equal(a.read(1), b.read(1))
original = (
    pd.read_parquet(archive / "watershed/channels.parquet")
    .set_index("topaz_id")
    .sort_values("wepp_id")
)
current = (
    pd.read_parquet("watershed/channels.parquet")
    .set_index("topaz_id")
    .loc[original.index]
)
assert original.index.is_unique and original.index.size == len(new) == 306
assert np.array_equal(original.wepp_id, np.arange(587, 893))
assert np.array_equal(original.order, current.order)


def widths(folder, metadata, areas, minimum):
    # Rocky Mountain Bieger relationship. Peridot lower bounds differ by vintage.
    raw = 1.24 * (areas.loc[metadata.index] / 1e6) ** 0.435
    np.testing.assert_allclose(
        metadata.width, np.maximum(minimum, raw), rtol=16 * np.finfo(float).eps, atol=0
    )
    lines = (folder / "watershed/slope_files/channels.slp").read_text().splitlines()
    assert np.array_equal(
        [int(line.split()[3]) for line in lines[2::3]], metadata.order
    )
    np.testing.assert_allclose(
        [float(line.split()[1]) for line in lines[3::3]],
        metadata.length,
        atol=0.05,
        rtol=0,
    )
    routed = np.maximum(floor, [float(line.split()[1]) for line in lines[2::3]])
    # The exported file stores tenths of a metre. Neither Peridot minimum affects WEPP here.
    assert np.array_equal(routed, np.maximum(floor, raw.round(1)))
    return routed


before = widths(archive, original, old.areaup, 0.01)
after = widths(Path.cwd(), current, new.areaup, 0.324017)
deck = (archive / "wepp/runs/pw0.slp").read_text().splitlines()
assert np.array_equal(before, [float(line.split()[1]) for line in deck[2::3]])
results = original[["wepp_id", "order"]].rename(columns={"order": "strahler_order"})
results["archived_areaup_m2"] = old.areaup
results["fixed_areaup_m2"] = new.areaup
results["archived_peridot_m"] = original.width
results["rebuilt_peridot_m"] = current.width
results["archived_wepp_m"] = before
results["rebuilt_wepp_m"] = after
results.to_csv("blackwood_widths.csv", float_format="%.10g")
print("Routed channel area (m²)", before @ original.length, after @ original.length)
