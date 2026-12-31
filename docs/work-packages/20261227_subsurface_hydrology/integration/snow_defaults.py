"""Compare omitted snow settings to the explicit N5 pair on the prior release build."""

from pathlib import Path
import shutil
import subprocess
import sys

from replay import outputs

ROOT = Path(__file__).resolve().parents[4]
HILL = ROOT / "examples/delicate-game"
NETWORK = ROOT / "examples/run-files"
FIXTURES = ROOT / "tests/fixtures"
BOTH = """
[inputs.snow]
precipitation_phase = "harder_pomeroy_hourly"
snowpack_model = "single_layer_hourly"
"""


def run(home, binary, climate, distributed, years, snow):
    home.mkdir(parents=True)
    for source, names in (
        (HILL, ("p1.man", "p1.slp", "p1.sol", "pmetpara.txt")),
        (NETWORK, ("pw0.chn", "pw0.str", "pw0.slp", "chan.inp")),
        (FIXTURES / "channel-runon", ("channel.man", "channel.sol")),
    ):
        for name in names:
            shutil.copyfile(source / name, home / name)
    shutil.copyfile(FIXTURES / climate, home / "site.cli.parquet")
    hill = (HILL / "p1.run.toml").read_text()
    hill = hill.replace("years = 3", f"years = {years}").replace("p1.cli", "site.cli.parquet")
    hill = hill.replace("distributed_hydrology = false", f"distributed_hydrology = {distributed}")
    hill = hill.split("[inputs.snow]")[0] + snow + "\n[outputs]" + hill.split("[outputs]")[1]
    ws = (NETWORK / "pw0.run.toml").read_text()
    ws = ws.replace("../../tests/fixtures/channel-runon/", "").replace("../delicate-game/", "")
    ws = ws.replace("years = 1", f"years = {years}").replace("p1.cli", "site.cli.parquet")
    (home / "hill.toml").write_text(hill)
    (home / "ws.toml").write_text(ws + "\n" + snow)
    for args in (("hillslopes", "output", "hill.toml"), ("watershed", "ws.toml", "output")):
        subprocess.run([binary, *args], cwd=home, check=True)
    return outputs(home, "output")


def main():
    dest, current, parent = (Path(arg).resolve() for arg in sys.argv[1:])
    for name, climate, distributed, years in (
        ("h4", "climate-v2/h4.cli.parquet", "true", 1),
        ("vpd", "climate-v2/vpd.cli.parquet", "false", 1),
        ("v3", "climate-v3/site.cli.parquet", "false", 2),
    ):
        old = run(dest / name / "explicit", parent, climate, distributed, years, BOTH)
        new = run(dest / name / "omitted", current, climate, distributed, years, "")
        assert len(old) == 28 and old == new, name
        print(name, len(new), "identical files")


if __name__ == "__main__":
    main()
