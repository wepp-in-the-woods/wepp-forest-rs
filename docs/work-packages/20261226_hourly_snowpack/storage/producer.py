"""Reconcile retained SSURGO horizons with archived project soil files and SDA."""

import hashlib
import math
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
inputs = pd.read_csv(HERE.parent / "conductivity/inputs.csv")
FIELDS = [
    "compname",
    "hzname",
    "hzdept_r",
    "hzdepb_r",
    "dbthirdbar_r",
    "fraggt10_r",
    "frag3to10_r",
    "sieveno10_r",
    "wthirdbar_r",
    "wfifteenbar_r",
]


def extract(basin, directory):
    file = next(directory.glob("ssurgo_tabular_cache*.sqlite"))
    with sqlite3.connect(f"file:{file}?mode=ro", uri=True) as db:
        x = pd.read_sql(
            "select c.mukey,c.compname,h.*,f.fragvol_r as cached_fragment from component c join chorizon h using(cokey) left join chfrags f using(chkey)",
            db,
        ).set_index("chkey")
    sub = inputs[inputs.basin == basin]
    for key, group in sub.groupby(sub.mapping.str.split("-").str[0]):
        src = directory / (key + ".sol")
        assert set(group.sha256) == {hashlib.sha256(src.read_bytes()).hexdigest()}
        text = src.read_text()
        core = int(re.search(r"Major Component: (\d+)", text)[1])
        head = text.split("Any comments:")[0]
        name = re.search(r"Restricting Layer:.*?type: ([^\n]+)", head, re.DOTALL)[
            1
        ].strip()
        rowids = [
            int(k) for k in re.findall(r"^# +(\d+) +\S+ +\d+\.", head, re.MULTILINE)
        ]
        soil = text.split("Any comments:")[1].strip().splitlines()
        layers = np.asarray([list(map(float, s.split())) for s in soil[2:-1]])
        # The source utility may split a horizon at 200 mm. Keep the original bottom.
        last = rowids[-1]
        for k in rowids:
            a = x.loc[k]
            assert a.mukey == int(key) and a.cokey == core
            z = a.hzdepb_r * 10
            end = 200 * math.ceil(max(210, z) / 200) if k == last else z
            (layer,) = layers[layers[:, 0] == end]
            _, bd, _, _, fc, wp, *_, mass = layer
            if pd.isna(a.sieveno10_r) or str(a.desgnmaster).startswith("O"):
                rock = np.nan
            else:
                large = np.nansum([a.fraggt10_r, a.frag3to10_r])
                rock = large + (100 - large) * (100 - a.sieveno10_r) / 100
                assert abs(mass - rock) < 0.00501, (key, k, mass, rock)
            if pd.notna(a.dbthirdbar_r):
                assert abs(bd - a.dbthirdbar_r) < 0.00501
            scale = 1 - min(rock, 50) / 100
            expected = np.array([a.wthirdbar_r, a.wfifteenbar_r], float) / 100 / scale
            matches = np.allclose([fc, wp], expected, atol=0.000051, rtol=0)
            cpm = 1 / (
                1 + min(85, mass) * max(0.8, bd) / (2.65 * (100 - min(85, mass)))
            )
            yield dict(
                basin=basin,
                mukey=int(key),
                cokey=core,
                chkey=k,
                **a[FIELDS].to_dict(),
                cached_fragment=a.cached_fragment,
                restriction=name,
                last=k == last,
                bottom=end,
                bd=bd,
                rock_pct=mass,
                fc=fc,
                wp=wp,
                cpm=cpm,
                formula_match=matches,
                fc_recovered=cpm * fc,
                wp_recovered=cpm * wp,
            )


def reconcile(archive, survey):
    # Match intrinsic properties as IDs change with soil survey vintage.
    assert survey.chfragskey.dropna().is_unique
    keys = ["mukey", *FIELDS]
    fresh = (
        survey.groupby(keys + ["chkey"], dropna=False, as_index=False)
        .agg(
            frag_sum=("fragvol_r", lambda x: x.sum(min_count=1)),
            classes=("fragvol_r", "count"),
            wsatiated_r=("wsatiated_r", "first"),
        )
        .rename(columns={"chkey": "survey_chkey"})
    )
    same = fresh.survey_chkey.isin(archive.chkey)
    fresh = fresh[same | ~fresh.duplicated(keys, keep=False)]
    return archive.merge(fresh, on=keys, how="left", validate="one_to_one")


if __name__ == "__main__":
    cedar, black, snapshot, out = map(Path, sys.argv[1:])
    rows = pd.DataFrame(
        [r for b, d in [("cedar", cedar), ("blackwood", black)] for r in extract(b, d)]
    )
    result = reconcile(rows, pd.read_csv(snapshot))
    print(
        result.groupby("basin").agg(
            rows=("chkey", "count"),
            matched=("survey_chkey", "count"),
            formula=("formula_match", "sum"),
        )
    )
    print(
        result.loc[
            ~result.formula_match,
            ["mukey", "chkey", "fc", "wp", "wthirdbar_r", "wfifteenbar_r"],
        ]
    )
    result.to_csv(out / "source.csv", index=False, float_format="%.10g")
