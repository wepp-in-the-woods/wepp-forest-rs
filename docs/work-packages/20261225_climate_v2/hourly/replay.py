"""Check earlier runs and both hourly pair types with connected hillslope and channel passes."""

from pathlib import Path
import sys, tempfile, shutil, subprocess
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare import run, compare


def climates(root, cl):
    fixture = Path("tests/fixtures/climate-v3/site.cli.parquet")
    inputs = cl / "docs/work-packages/20261225-observed-hourly-contract/artifacts"
    shutil.copy(cl / "fixtures/mt-wilson-ca/ca046006.par", root / "station.par")
    shutil.copy(inputs / "inputs/hourly.parquet", root)
    d = pq.read_table(inputs / "inputs/daily.prn.parquet")
    for name, value in [("vpdmin_pa", 20.0), ("vpdmax_pa", 100.0)]:
        d = d.append_column(name, pa.array([value] * len(d)))
    pq.write_table(d, root / "daily.prn.parquet")
    spec = (inputs / "inp.yaml").read_text().replace("daily_tdew_v1", "linear_vpd_v1")
    spec = spec.replace(
        "    tdew_c: dew",
        "    tdew_c: dew\n    vpdmin_pa: vpdmin_pa\n    vpdmax_pa: vpdmax_pa",
    )
    (root / "inp.yaml").write_text(spec)
    subprocess.run(
        [cl / "target/debug/cligen", "run", "inp.yaml"],
        cwd=root,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    vpd = root / "site.cli.parquet"
    a, b = map(pq.read_table, [fixture, vpd])
    fields = [*range(2, 17), 22, 23]
    assert a.select(fields).equals(b.select(fields))
    return {"H4": fixture, "VPD": vpd}


def check(root, cl, before, after):
    files = climates(root, cl)
    for dist in (True, False):
        for phase in ("rst", "hp"):
            folder = root / f"{dist}-{phase}"
            for weather in ("text", "h4", "vpd"):
                for method in (None, "legacy_hrtmp"):
                    args = weather, phase, dist, method
                    path = folder / f"{weather}-{method}"
                    old = run(path / "before", before, *args)
                    new = run(path / "after", after, *args)
                    print(folder.name, weather, method or "smoothed", compare(old, new))
            results = {}
            for name, file in files.items():
                output = run(folder / name, after, file, phase, dist, years=2)
                results[name] = output
                for table, swe, rm in [
                    ("H.wat", "Snow-Water", "RM"),
                    ("chnwb", "Snow Water (mm)", "RM (mm)"),
                ]:
                    data = pq.read_table(output / "interchange" / (table + ".parquet"))
                    x, y = (data[k].to_numpy() for k in (swe, rm))
                    assert len(data) == 731 and np.isfinite(x + y).all()
                    assert abs(x[2] + y[2] - 7.25) <= 24 * np.finfo("f4").eps * 7.25
                    print(
                        folder.name,
                        name,
                        table,
                        "day3_SWE_RM",
                        x[2],
                        y[2],
                        "total_RM",
                        y.sum(dtype=float),
                    )
            if phase == "rst":
                print("RST matches", compare(results["H4"], results["VPD"]))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        check(Path(scratch), *[Path(f).resolve() for f in sys.argv[1:]])
