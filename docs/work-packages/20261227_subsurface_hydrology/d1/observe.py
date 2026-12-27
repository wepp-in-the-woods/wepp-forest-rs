"""Manual only. Recover missing daily stores in fresh private Room runs."""

import csv
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SNOW = Path(__file__).resolve().parents[2] / "20261226_hourly_snowpack"
ROOT = Path("/workdir/scratch")
FIELD = ROOT / "forest-drainage.OxzfJB/extra"
SURFACE = ROOT / "forest-surface.FgN3yv"
PLANES = ROOT / "forest-spacing.q7giDE/final"
FINE = ROOT / "forest-et-grid.dGvfXQ"
sys.path.insert(0, str(SNOW / "roots"))
from panel import launch


def source(r):
    b, m, n, t = r["basin"], r["mode"], r["soil_cells"], int(r["target"])
    if r["hill"] != "1":
        return (SURFACE / "field" if t == 1 else FIELD) / b / f"{m}-room"
    parent = SURFACE if t == 1 else FINE if n == "80" else PLANES
    return parent / b / f"{m}-room-{n}"


def cases():
    with (SNOW / "surface/runs.csv").open() as f:
        return list(csv.DictReader(f))


def build(target, work):
    root = work / "model"
    shutil.copytree((FIELD if target == 2 else SURFACE) / "model", root)
    path = root / "src/continuous/driver.rs"
    code = path.read_text()
    # Exact round-trip f64 values. Depths except explicit link volumes.
    for marker, addition in [
        (
            "                transfer.audit.plane(",
            """
                eprintln!("B,{},{},{},{:?}",d.year,julian,index+1, [
                    a, f64::from(net), f64::from(entered),
                    h.intake.iter().map(|x| x.volume()).sum(),
                    opening.mobile_m, opening.retained_m,
                    surface_stock.mobile_m, surface_stock.retained_m,
                    transit_in, state.event.transit.volume(),
                    flow.water.iter().sum::<f64>() * a, h.returns_m3.iter().sum(),
                    lateral_in.iter().copied().map(f64::from).sum(),
                    to_m3(lateral), f64::from(deep), f64::from(tile), et,
                    initial_soil, soil::stock(column), h.water_steps as f64,
                    state.event.surface.len() as f64,
                    f64::from(ep), f64::from(es), f64::from(er), f64::from(winter_trace)]);
""",
        ),
        (
            "                ledger.external(",
            """
                let s = &p.state;
                eprintln!("X,{},{},{},{:?}",d.year,julian,i+1,[
                    opening[i], rain, f64::from(s.annual_state.carry),
                    f64::from(s.pack.swe()), s.pack.pending_m(), s.event.pending_m(),
                    s.frost.as_ref().map_or(0., |f| f64::from(f.thaw_storage()))]);
""",
        ),
    ]:
        assert code.count(marker) == 1
        code = code.replace(marker, addition + marker)
    path.write_text(code)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "-j", "16"], cwd=root, check=True
    )
    binary = root / "target/release/wepp-forest-rs"
    print(binary, hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
    return binary


def observe(work, target):
    binary = build(target, work)

    def one(r):
        h = int(r["hill"])
        home = work / r["run"]
        home.mkdir()
        src = source(r)
        ref = src / f"hills/{h}/H{h}.hbp"
        assert hashlib.sha256(ref.read_bytes()).hexdigest() == r["pass_sha256"]
        for name in ("trial", "study-arm", "inflow", "runs"):
            (home / name).symlink_to(src / name)
        launch((0, binary, home, h, ref))
        with (home / f"{h}.err").open() as log:
            assert f" target_m={target} " in log.readline()
        for name in ("wat", "pass"):
            path = f"hills/{h}/interchange/H.{name}.parquet"
            assert (home / path).read_bytes() == (src / path).read_bytes()

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(one, [r for r in cases() if int(r["target"]) == target]))


if __name__ == "__main__":
    observe(Path(sys.argv[1]).resolve(), int(sys.argv[2]))
