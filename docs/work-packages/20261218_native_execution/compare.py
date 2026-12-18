"""Qualification against the merged WQ parent, using revision 3's real fixtures."""

import random
import shutil
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq
from consumer import consume

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261218_water_quality"))
import verify as wq


def compare(a, b):
    def inventory(root):
        return {p.relative_to(root) for p in root.rglob("*") if p.is_file()}

    assert inventory(a) == inventory(b)
    rows = {}
    for name in sorted(inventory(a)):
        x, y = a / name, b / name
        assert wq.digest(x) == wq.digest(y), name
        if x.suffix == ".parquet":
            left, right = pq.ParquetFile(x), pq.ParquetFile(y)
            assert left.schema_arrow.equals(right.schema_arrow, check_metadata=True)
            assert left.metadata.metadata == right.metadata.metadata
            previous = 0
            rows[x.name] = left.metadata.num_rows
            for v, u in zip(left.iter_batches(), right.iter_batches(), strict=True):
                assert v.equals(u, check_metadata=True), name  # includes order and nulls
                if "wepp_id" in v.schema.names and name.name.startswith("H."):
                    ids = v.column("wepp_id").to_numpy()
                    assert ids[0] >= previous and (ids[1:] >= ids[:-1]).all()
                    previous = ids[-1]
    print("identical", a, b, rows, flush=True)


def grand(binary, folder, flags):
    for sub in ("examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"):
        shutil.copytree(sub, folder / sub, ignore=shutil.ignore_patterns("output"))
    runs = folder / "examples/run-files"
    out = runs / "output"
    consume(binary, out, [runs / "p1.run.toml"], flags, folder / "grand")
    before = {p: wq.digest(p) for p in out.rglob("*") if p.is_file()}
    subprocess.run(
        [binary, "watershed", runs / "pw0.run.toml", out, "--threads", "2"],
        check=True,
        stderr=subprocess.PIPE,
    )
    assert len(list(out.rglob("*.parquet"))) == 20
    assert all(wq.digest(p) == digest for p, digest in before.items())
    return out


def mixed(src, folder):
    files = []
    for hill, case in [(1, "pullman"), (3, "mixed"), (11, "multi"), (7, "daily"), (8, "off")]:
        runs, stem, _ = wq.fixture(src, folder / str(hill), case)
        control = wq.render(runs / f"{stem}.run", hill_id=hill, write_pass=hill != 8)
        if case != "off":
            control += f'\n[water_quality]\nconfig="{stem}.wq"\n'
        if case == "multi":
            control += 'layers="layers.csv"\n'
            with (runs / "p11.wq").open("a") as f:
                print(
                    "\n[outputs]\nofes=true\nsoil_layers=true\nmeasures=['vertical_n','mobile_p']",
                    file=f,
                )
        if case == "mixed":
            with (runs / "p1.wq").open("a") as f:
                print("\n[outputs]\nofes=true\nmeasures=['decay_pesticide_2','runoff_n']", file=f)
        path = runs / "hill.toml"
        path.write_text(control)
        files.append(path)
    return files


def main(parent, candidate, src, current, dest):
    wq.paired(src, current)
    dest.mkdir()
    settings = [
        ("parent", parent, []),
        ("default", candidate, []),
        ("one", candidate, ["--threads", "1", "--progress-json"]),
        ("two", candidate, ["--threads", "2", "--progress-json"]),
        ("four", candidate, ["--threads", "4", "--progress-json"]),
        ("repeat", candidate, ["--progress-json", "--threads", "4"]),
    ]
    for index, (name, binary, flags) in enumerate(settings):
        root = dest / name
        routed = grand(binary, root, flags)
        files = mixed(src if binary == parent else current, root)
        random.Random(index).shuffle(files)
        out = root / "output"
        consume(binary, out, files, flags, root / "mixed")
        assert sorted(p.name for p in out.glob("*.hbp")) == ["H1.hbp", "H11.hbp", "H3.hbp", "H7.hbp"]
        if index:
            compare(dest / "parent/output", out)
            compare(dest / "parent/examples/run-files/output", routed)
            assert len(list(root.glob("*/runs/*.csv"))) == 5
            for p in root.glob("*/runs/*.csv"):
                assert wq.digest(p) == wq.digest(dest / "parent" / p.relative_to(root))
    for case in ["multi", "coupled", "mixed", "daily"]:
        selection = {
            "multi": (wq.SIX, True, True),
            "mixed": (wq.SIX + ["decay_pesticide_2"], True, True),
            "coupled": (wq.SIX, True, True),
        }.get(case)
        for name, binary, source in [("before", parent, src), ("after", candidate, current)]:
            trial = dest / f"{name}-{case}"
            wq.simulate(binary, trial, case, selection, source)
        wq.compare(dest / f"before-{case}", trial)
        wq.check(trial, case, selection)


if __name__ == "__main__":
    paths = [Path(arg).resolve() for arg in sys.argv[1:]]
    if len(paths) == 2:
        compare(*paths)
    else:
        main(*paths)
