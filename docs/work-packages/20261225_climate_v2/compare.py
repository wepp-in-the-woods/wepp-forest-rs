"""Opt-in connected comparison. Run from the Forest repository root."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq


def run(root, binary, weather, phase, distributed, temperature=None, years=1):
    deck = root / "examples/run-files"
    deck.mkdir(parents=True)
    for role in ["p1", "pw0"]:
        name = f"{role}.run.toml"
        text = (
            (Path("examples/run-files") / name)
            .read_text()
            .replace("years = 1", f"years = {years}")
        )
        if role == "p1":
            text = f"distributed_hydrology = {str(distributed).lower()}\n" + text
        elif phase == "hp":
            text = text.replace("# [inputs.snow]", "[inputs.snow]")
        if phase == "hp":
            text = text.replace("# precipitation_phase", "precipitation_phase")
        if temperature is not None:
            text = text.replace(
                "[inputs]", f"[inputs]\nhourly_temperature = {temperature!r}"
            )
        if weather != "text":
            text = text.replace("p1.cli", "forcing.cli.parquet")
        (deck / name).write_text(text)
    for name in ["pw0.chn", "pw0.str", "pw0.slp", "chan.inp"]:
        shutil.copyfile(Path("examples/run-files") / name, deck / name)
    if weather == "text":
        shutil.copyfile("examples/run-files/p1.cli", deck / "p1.cli")
    else:
        shutil.copyfile(
            weather
            if isinstance(weather, Path)
            else Path("tests/fixtures/climate-v2") / f"{weather}.cli.parquet",
            deck / "forcing.cli.parquet",
        )
    shutil.copytree("examples/delicate-game", root / "examples/delicate-game")
    shutil.copytree(
        "tests/fixtures/channel-runon", root / "tests/fixtures/channel-runon"
    )
    for args in [
        ["hillslopes", "output", "p1.run.toml", "--threads", "1"],
        ["watershed", "pw0.run.toml", "output", "--threads", "2"],
    ]:
        subprocess.run([binary, *args], cwd=deck, check=True)
    return deck / "output"


def compare(left, right):
    def files(folder):
        return {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}

    paths = files(left)
    assert paths and paths == files(right)
    for path in paths:
        assert (left / path).read_bytes() == (right / path).read_bytes(), path
    return len(paths)


def check(directory, parent, candidate):
    for distributed in [False, True]:
        for phase in ["rst", "hp"]:
            root = directory / f"{distributed}-{phase}"
            control = run(root / "parent", parent, "text", phase, distributed)
            outputs = {
                key: run(root / key, candidate, key, phase, distributed)
                for key in ["text", "h4", "vpd"]
            }
            print(root.name, "text matched files", compare(control, outputs["text"]))
            if phase == "rst":
                print(
                    root.name,
                    "RST matched files",
                    compare(outputs["h4"], outputs["vpd"]),
                )
            for key in ["h4", "vpd"]:
                for file, snow, liquid in [
                    ("H.wat", "Snow-Water", "RM"),
                    ("chnwb", "Snow Water (mm)", "RM (mm)"),
                ]:
                    data = pq.read_table(
                        outputs[key] / "interchange" / f"{file}.parquet"
                    )
                    assert len(data) == 365
                    swe = data[snow][0].as_py()
                    rm = data[liquid][0].as_py()
                    print(root.name, key, file, swe, rm, swe + rm - 80)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
