"""Qualify installed and candidate paths separately. Run only in scratch."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import tomllib

import pyarrow.parquet as pq

from fixtures import frame
from probe import reject, converter, WeppInterchangeExecutionError, reader
from wepp_runner import wepp_rs_runner as runner

BIN = Path("target/release/wepp-forest-rs").resolve()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def protect(root, files, expected):
    # The reporting receipt authenticates Parquet sources only.
    for name, source in files.items():
        if digest(root / name) != expected[source]:
            raise ValueError(f"changed input {name}")


def conversion(root, fixtures, old):
    files = {"H1.hbp": "pair/groundwater/H1.hbp",
             "H11.hbp": "pair/wq/cases/multi/late/H11.hbp"}
    expected = {name: value for value, name in (line.split() for line in
                Path(__file__).with_name("paired.sha256").read_text().splitlines())}
    for name, source in files.items():
        shutil.copyfile(fixtures / source, root / name)
    protect(root, files, expected)
    dest = root / "interchange/H.pass.parquet"
    dest.parent.mkdir()
    dest.write_bytes(b"prior generation")

    def convert():
        return converter.run_wepp_hillslope_pass_interchange(root, expected_hillslopes=2)

    def failed(match):
        before = {p: digest(p) for p in root.rglob("*") if p.is_file()}
        reject(convert, match, WeppInterchangeExecutionError)
        assert before == {p: digest(p) for p in root.rglob("*") if p.is_file()}

    if old:
        failed("unsupported schema minor")
        print("old reader refused interval panel without publication")
        return
    one, eleven = root / "H1.hbp", root / "H11.hbp"
    a, b = one.read_bytes(), eleven.read_bytes()
    eleven.write_bytes(b[:-1])
    failed("")
    one.write_bytes(b)
    eleven.write_bytes(a)
    failed("identity")
    one.write_bytes(a)
    eleven.write_bytes(b)
    legacy = root / "H1.pass.dat"
    legacy.write_text("ambiguous")
    reject(convert, "ambiguous")
    legacy.unlink()
    table = pq.read_table(convert())
    assert set(table["wepp_id"].to_pylist()) == {1, 11}
    protect(root, files, expected)
    one.write_bytes((fixtures / "changed/groundwater/H1.hbp").read_bytes())
    assert table.equals(pq.read_table(convert()), check_metadata=True)
    reject(lambda: protect(root, files, expected), "changed input")
    one.write_bytes(a)
    protect(root, files, expected)
    print("H1 + H11", table.num_rows, "rows, swapped, corrupt, ambiguous and substituted inputs detected")


def route(root, fixtures, directory):
    origin = fixtures / "routed/midnight"
    runs = root / "runs"
    shutil.copytree(origin, runs, ignore=shutil.ignore_patterns("output", "average", "default"))
    shard = root / "H1.hbp"
    deck = runs / "pw0.run.toml"
    deck.write_text(deck.read_text().replace("output/H1.hbp", str(shard)))
    for label in ["groundwater", "pair/groundwater"]:
        original = fixtures / label / "H1.hbp"
        shutil.copyfile(original, shard)
        expected = digest(original)
        assert digest(shard) == expected
        ordinary = label == "groundwater"
        omni = runner.ForestRunner(directory, runs, threads=1,
                                   deadline=time.monotonic()+120, cancelled=lambda: False)
        if ordinary:
            omni.contrast()
            omni.output.rename(root / "contrast")
        else:
            reject(omni.contrast, "unsupported schema minor", RuntimeError)
            assert not omni.output.exists() or not list(omni.output.iterdir())
        output = root / ("plain" if ordinary else "configured")
        subprocess.run([BIN, "watershed", deck, output, "--threads", "1"], check=True)
        assert digest(shard) == expected
        if not ordinary:
            for file in (root / "plain").rglob("*"):
                if file.is_file():
                    assert file.read_bytes() == (output / file.relative_to(root / "plain")).read_bytes()
            assert pq.read_table(output / "interchange/pollutant.outlet.parquet").num_rows == 730
        print(label, expected, "unchanged after routing")

    hill = fixtures / "groundwater/p1.run.toml"
    for mode in ["daily", "hourly"]:
        source = Path("examples/run-files/p1.run.toml").resolve()
        control = root / f"{mode}.toml"
        text = source.read_text().replace('"hourly"', f'"{mode}"')
        for prefix in ["../delicate-game/", "p1.cli"]:
            text = text.replace(prefix, str(source.parent) + "/" + prefix)
        control.write_text(text)
        output = root / mode
        progress = subprocess.check_output([directory / (runner.RELEASE + "_hill"), "hillslopes",
                                            output, control, "--threads", "2", "--progress-json"])
        assert progress
        args = (output, (1,), {"p1": {"water_balance": mode}})
        generation = runner._published(*args)
        generation.verify(output)
        shutil.copyfile(shard, output / "H1.hbp")
        reject(lambda: generation.verify(output), "changed forest source")
        reject(lambda: runner._published(*args), "unexpected forest pass layout")
        print(mode, "installed publication, identity and unexpected layout checks passed")

    template = Path("examples/run-files/pollutants.toml").read_text()
    header, tp, _ = template.split("[[constituent]]")
    tp = "[[constituent]]" + tp
    hundred = header + "".join(tp.replace('"TP"', f'"C{i:03}"') for i in range(100))
    for label, text in [("pair", template), ("single", header + tp), ("hundred", hundred),
                        ("changed", template.replace("0.003", "1.0"))]:
        panel = root / "constituents.toml"
        panel.write_text(text)
        data = tomllib.loads(text)["constituent"]
        # Keep the exact climate token in the header by using a sibling deck.
        with tempfile.NamedTemporaryFile(dir=hill.parent, suffix=".toml", mode="w") as tmp:
            tmp.write(hill.read_text().replace("[inputs]", f'[inputs]\npollutants = "{panel}"'))
            tmp.flush()
            fresh = subprocess.check_output([BIN, "write-pass", tmp.name])
        assert fresh == (fixtures / label / "groundwater/H1.hbp").read_bytes()
        assert fresh == frame((fixtures / "groundwater/H1.hbp").read_bytes(), data)
    print("all four fresh panels match independent frames and frozen groundwater controls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("--old", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("qualification requires assertions")
    directory = Path(runner.__file__).resolve().parent / "bin"
    print("runner", runner.__file__, "extension", reader.wepp_interchange_rust.__file__)
    with tempfile.TemporaryDirectory() as tmp:
        conversion(Path(tmp), args.fixtures.resolve(), args.old)
        if not args.old:
            route(Path(tmp), args.fixtures.resolve(), directory)
