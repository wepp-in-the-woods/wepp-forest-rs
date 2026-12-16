"""Additional controls from the repo root after replay.py and compare-ownership.sh."""
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq
from replay import EXAMPLES, compare, replay, rows, storm

work = Path(sys.argv[1]).resolve()
binary = Path("target/release/wepp-forest-rs").resolve()
before = work / "before"
root = work / "compatibility"
root.mkdir()


def run(*args):
    return subprocess.run(args, stdout=subprocess.PIPE, check=True).stdout


def archived():
    run("python3", "tools/stage_hillslope.py", "management/release_audit/contour-dated/p2.run",
        root / "dated")
    contour = root / "dated/runs/p2.run"
    run("python3", "tools/convert_run.py", contour)
    # All outlet events in the archived year fall outside days 60–180.
    # Change only the active dates so those same events exercise contour routing.
    shutil.copytree(root / "dated/runs", root / "full-season")
    man = root / "full-season/p2.man"
    assert "1.00000 60 180" in man.read_text()
    man.write_text(man.read_text().replace("1.00000 60 180", "1.00000 1 365"))
    for name, deck, geometry in [
        ("active", root / "full-season/p2.run.toml", (1, 1, 365, 894., 135.9)),
        ("contour", Path(str(contour) + ".toml"), (1, 1, 365, 894., 135.9)),
        ("SI", work / "histories/runs/runs/p1.run.toml", (2, 2020, 731, 10., 10.)),
        ("rotation", next(work.glob("histories/corn-*/runs/p2.run.toml")), (1, 1, 2556, 894., 135.9)),
        ("sprinkler", work / "histories/sprinkler-both/runs/p2.run.toml", (1, 1, 365, 894., 135.9)),
    ]:
        folder = root / name
        folder.mkdir()
        replay(binary, folder, deck)
        assert (folder / "daily.csv").read_bytes() == run(before, "run", deck)
        assert compare(folder, *geometry) == 0
        if name == "active":
            old = run(before, "run", deck, "--output", "boundary")
            (folder / "old.csv").write_bytes(old)
            assert float(rows(folder / "old.csv")[313]["sediment_kg"]) == 0
            assert float(rows(folder / "read.csv")[313]["sediment_kg"]) > 0


def route(folder, reader, name, flags):
    out = folder / name
    run(reader, "watershed", folder / "pw0.run.toml", out, *flags)
    if folder.name != "paired":
        return out
    budget = rows(out / "sediment_budget.csv")
    assert len(budget) == 365
    for field in ("hills_kg", "outlet_kg", "water_residual_m3"):
        series = [float(r[field]) for r in budget]
        print(folder.name, name, field, "day 1", series[0], "total", math.fsum(series))
    return out


def grand_lake(layout, *flags):
    folder = root / layout
    folder.mkdir()
    hill = storm(folder, EXAMPLES / "p1.run.toml")
    if layout == "daily":
        hill.write_text(hill.read_text().replace('= "hourly"', '= "daily"'))
    for name in ("pw0.str", "pw0.chn", "pw0.slp", "chan.inp"):
        shutil.copy(EXAMPLES / name, folder)
    deck = folder / "pw0.run.toml"
    deck.write_text((EXAMPLES / deck.name).read_text()
                    .replace("../delicate-game", str(EXAMPLES.parent / "delicate-game"))
                    .replace("../../tests", str(Path("tests").resolve())))
    if layout != "paired":
        # Only paired hourly passes support interval channel sediment reports.
        text = deck.read_text()
        deck.write_text(text.split("[inputs.channel_sediment]")[0] + "[[inputs.hillslopes_block]]"
                        + text.split("[[inputs.hillslopes_block]]")[1].split("[outputs.channel_sediment]")[0])
    output = folder / "output"
    run(binary, "hillslopes", output, "--write-pass", *flags, "1", hill)
    hbp = output / "H1.hbp"
    assert hbp.read_bytes() == run(binary, "write-pass", hill, "1", *flags)
    for file, args in [("daily", ("run", hill)), ("boundary", ("run", hill, "--output", "boundary")),
                       ("read", ("pass-boundary", deck, *flags))]:
        (folder / f"{file}.csv").write_bytes(run(binary, *args))
    assert compare(folder, 1, 1, 365, 372.4, 248.9) == 0
    reports = pq.read_table(output / "interchange/H.pass.parquet").to_pylist()
    for report, b in zip(reports, rows(folder / "boundary.csv"), strict=True):
        v = report["runvol"]
        kg = sum(report[f"sedcon_{k}"] for k in range(1, 6)) * v
        assert math.isclose(v, float(b["surface_m3"]), rel_tol=2**-23)
        assert math.isclose(kg, float(b["sediment_kg"]), rel_tol=8*2**-23)
        assert report["event"] == ("EVENT" if v else "SUBEVENT" if report["sbrunv"] else "NO EVENT")
    revised = route(folder, binary, "revised", flags)
    control = route(folder, before, "same", flags)
    for file in ("chanwb.parquet", "chan.out.parquet", "loss_pw0.out.parquet"):
        assert pq.read_table(revised / "interchange" / file).equals(
            pq.read_table(control / "interchange" / file))
    if layout != "paired":
        return
    for file in ("sediment_steps.csv", "bed_storage.csv", "sediment_budget.csv"):
        assert (revised / file).read_bytes() == (control / file).read_bytes()
    assert math.isclose(float(rows(revised / "sediment_budget.csv")[0]["hills_kg"]),
                        float(rows(folder / "read.csv")[0]["sediment_kg"]), rel_tol=8*2**-23)
    hbp.rename(folder / "revised.hbp")
    shutil.copy(work / "parent/grand-lake/output/H1.hbp", hbp)
    route(folder, before, "original", flags)
    (folder / "revised.hbp").replace(hbp)


if __name__ == "__main__":
    archived()
    grand_lake("paired")
    grand_lake("daily")
    grand_lake("src3", "--forest-sources")
