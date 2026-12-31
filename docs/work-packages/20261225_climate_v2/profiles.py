"""Optional producer compatibility check on the cligen-rs A3/A4a examples."""

import csv
import io
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq


def check(producer, forest, directory, name, config):
    directory.mkdir(exist_ok=True)
    shutil.copyfile(
        producer / "fixtures/mt-wilson-ca/ca046006.par", directory / "station.par"
    )
    (directory / "inp.yaml").write_text(config)
    subprocess.run(
        [producer / "target/debug/cligen", "run", "inp.yaml"], cwd=directory, check=True
    )
    (path,) = directory.glob("*.cli.parquet")
    single = directory.parent / f"{name}.cli.parquet"
    shutil.copyfile(path, single)
    output = subprocess.check_output(
        [forest, "forcing", single.name], cwd=single.parent, text=True
    )
    table = pq.read_table(single)
    rows = csv.DictReader(io.StringIO(output))
    caps = 0
    for day, printed in zip(table.to_pylist(), rows, strict=True):
        assert [int(printed[k]) for k in ("year", "month", "day")] == [
            day[k] for k in ("year", "month", "day_of_month")
        ]
        assert float(printed["precip_m"]) == day["precip_mm"] * 0.001
        # Forest's existing MAX_STORM_DURATION_HOURS applies to both formats.
        caps += day["duration_h"] > 23.999
        assert float(printed["duration_s"]) == min(day["duration_h"], 23.999) * 3600
    print(name, len(table), caps)


def verify(producer, forest, root):
    packages = producer / "docs/work-packages"
    a = packages / "20261223-a3-observed-parquet/artifacts"
    b = packages / "20261224-a4a-stochastic-parquet/artifacts"
    for name in [
        "site",
        "gridmet",
        "daymet",
        "prism",
        "prism-vpd",
        "vp",
        "observed-k10",
    ]:
        directory = root / name
        shutil.copytree(a / "inputs", directory, dirs_exist_ok=True)
        source = "gridmet" if name == "observed-k10" else name
        config = (a / f"{source}.yaml").read_text()
        if name == "observed-k10":
            config = config.replace(
                "observed_parquet_v1", "observed_parquet_wepppy_k10_v1\nrng: {burn: 17}"
            )
        check(producer, forest, directory, name, config)
    for name in ["continuous", "k10"]:
        check(producer, forest, root / name, name, (b / f"{name}.yaml").read_text())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp))
