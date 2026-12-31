"""Check the archive and reconstruct the two control budgets independently."""

import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from simulate import D7, HERE, case_path

sys.path.insert(0, str(D7))
from cases import SOIL
from scores import AREA, CAL, save

sys.path.insert(0, str(D7.parents[1] / "20261223_blackwood_diagnosis/spring"))
from extract import native_pass

NATIVE = Path("/workdir/blackwood-three-TOsLHmyQ/260430")
SOIL_LINE = r"^1 10000\.0 ([\d.]+)$"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(src, work):
    home = case_path(src, "D25")
    hashes = pd.read_csv(D7 / "outputs.csv").set_index("run").loc["D25"]
    assert sha(home / "all.parquet") == hashes.ledger
    assert sha(home / "out/interchange/chanwb.parquet") == hashes.outlet
    soils = {}
    for s in pd.read_csv(D7 / "soils.csv").itertuples():
        soil = SOIL / f"{s.mukey}.sol"
        assert sha(soil) == s.sha256
        text = soil.read_text()
        bed = re.search(r"^#     type: (.*)$", text, re.MULTILINE)[1]
        ks = re.search(r"^#     ksat \(um/s\): (.*)$", text, re.MULTILINE)
        value = float(ks[1]) if ks else None
        original = 3.6 * value if ks else None
        proxy = original / 1000 if ks else 0.01
        k = float(text.strip().split()[-1])
        assert k == float(f"{proxy:.5f}")
        soils[str(s.mukey)] = {
            "restriction": bed,
            "ksat_um_s": value,
            "source_mm_h": original,
            "proxy_mm_h": proxy,
            "footer_mm_h": k,
            "expected_count": s.ofes,
        }
    ofes = []
    for i in range(1, 602):
        fname = f"p{i}.sol"
        text = (home / "runs" / fname).read_text()
        npath = NATIVE / f"hills/{i}/runs"
        runs = (npath.parent / "inputs.sha256").read_text()
        for name in (fname, "gwcoeff.txt"):
            assert sha(npath / name) + "  runs/" + name in runs
        assert (home / "runs/gwcoeff.txt").read_bytes() == (
            npath / "gwcoeff.txt"
        ).read_bytes()
        old = re.findall(SOIL_LINE, (npath / fname).read_text(), re.MULTILINE)
        footers = re.findall(SOIL_LINE, text, re.MULTILINE)
        assert old == footers
        keys = re.findall(r"/soils/(\d+)-", text)
        areas = (
            pq.ParquetFile(home / f"hills/{i}/interchange/H.wat.parquet")
            .read_row_group(0, columns=["Area"])
            .column(0)[: len(keys)]
            .to_numpy()
        )
        assert keys == re.findall(r"/soils/(\d+)-", (npath / fname).read_text())
        for key, k, area in zip(keys, footers, areas, strict=True):
            assert float(k) == soils[key]["footer_mm_h"]
            ofes.append({"key": key, "area": area})
    inventory = (
        pd.DataFrame(ofes)
        .groupby("key")
        .area.agg(["count", "sum"])
        .join(pd.DataFrame(soils).T)
    )
    assert (inventory["count"] == inventory.expected_count).all()
    inventory = (
        inventory.infer_objects()
        .drop(columns="expected_count")
        .rename(columns={"sum": "area_m2"})
    )
    assert len(ofes) == 2335 and abs(inventory.area_m2.sum() - AREA) < 0.001
    inventory["area_pct"] = 100 * inventory.area_m2 / AREA
    save("soils", inventory.reset_index(), HERE)
    print(inventory.groupby("footer_mm_h")[["count", "area_pct"]].sum(), flush=True)

    manifest = {
        name: checksum
        for checksum, name in (
            line.split() for line in (NATIVE / "passes.sha256").read_text().splitlines()
        )
    }
    dates = np.column_stack([CAL.year, CAL.day_of_year])
    total = np.zeros((len(CAL), 3))
    assert len(manifest) == 601
    for i in range(1, 602):
        name = f"output/H{i}.pass.dat"
        assert sha(NATIVE / name) == manifest[name]
        native = native_pass(NATIVE / name)
        np.testing.assert_array_equal(native[:, :2], dates)
        assert not native[:, [4, 6]].any()
        total += native[:, [2, 3, 5]]
    x = pd.DataFrame(
        total * 1000 / AREA, index=CAL, columns=["surface", "lateral", "base"]
    )
    x["delivery"] = x.sum(axis=1)
    x.to_parquet(work / "native.parquet")
    for key, z in [("native", x), ("D25", pd.read_parquet(home / "all.parquet"))]:
        for interval in [z, z.loc["1989":"2005"]]:
            print(
                key,
                interval.index[0],
                interval[x.columns].sum() / interval.index.year.nunique(),
            )


if __name__ == "__main__":
    main(*[Path(p).resolve() for p in sys.argv[1:]])
