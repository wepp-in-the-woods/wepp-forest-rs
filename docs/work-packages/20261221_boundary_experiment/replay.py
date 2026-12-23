"""Build an isolated contact observer and replay the two A05 histories."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_spatial_convergence"))
from build_mesh import build, change

# isort: split
# build_mesh installs the A05 path.
from bench import execute
from work import compare


def patch(src):
    change(
        src / "wave.rs",
        "pub(super) struct Strip {",
        "#[derive(PartialEq)] pub(super) struct Strip {",
    )
    change(src / "wave.rs", "    cells: Vec<Ponding>,", "    pub cells: Vec<Ponding>,")
    hourly = src / "hourly.rs"
    change(
        hourly,
        "pub water_steps: usize,",
        """pub water_steps: usize,
    pub capture: Option<(Wave, Plane, Vec<f64>, f64, f64)>,
    pub weather: Vec<(f64, f64, bool)>,""",
    )
    change(
        hourly,
        "while now < end {",
        """while now < end {
                    if history.capture.is_none() && incoming.peek().is_some_and(|a| a.at_s == now) &&
                        (now == 1709.3067541783473 || now == 3600.) {
                        history.capture = Some((surface.clone(), plane, work.room.clone(), now, 0.));
                        history.weather.clear();
                    }""",
    )
    change(
        hourly,
        "let seconds = next - now;",
        """let seconds = next - now;
                    if let Some((_, _, _, start, span)) = &mut history.capture {
                        if *start == now { *span = seconds; }
                        if now - *start < 60. {
                            history.weather.push((next - *start, water/dt, rate == 0.));
                        }
                    }""",
    )
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "shear: f64,",
        """shear: f64,
    first: f64, wet: f64, above: f64,""",
    )
    change(
        timed,
        "budget.shear = budget.shear.max(tau);",
        """budget.shear = budget.shear.max(tau);
            budget.wet += wetted * dt;
            if tau > self.critical { budget.above += wetted * dt; }""",
    )
    change(
        timed,
        "cell.mix(&moving);",
        """if i == 0 { budget.first = budget.shear; }
            cell.mix(&moving);""",
    )
    change(
        timed,
        "let (balance, load) = state.advance(",
        """
                if matches!((source,step.start), ((2,1328),1709.3067541783473) | ((3,714),3600.))
                    && begin < next {
                    boundary::run(history, &p, state, source, (width.into(), *top_width),
                        &due[begin..next], step, || Physics::new(plane,soil,ini,day,cells).unwrap());
                }
                let (balance, load) = state.advance(""",
    )
    with timed.open("a") as f:
        f.write('\nmod boundary { include!("boundary.rs"); }\n')
    shutil.copy(HERE / "boundary.rs", timed.with_name("boundary.rs"))


def replay(root, dest):
    def pair(i, mesh):
        for name in ("mesh", "observer"):
            result = execute(root, dest / str(i) / name, i, name + "-" + mesh)
            print(i, name, *result, flush=True)
            assert result[-1]
        compare(dest / str(i) / "mesh", dest / str(i) / "observer")

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(pair, [1641, 1617], ["profile", "fixed"]))


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    build(root, "mesh")
    folder = root / "mesh-src"
    patch(folder / "src/continuous")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", folder / "target"],
        cwd=folder,
        check=True,
    )
    shutil.copy(folder / "target/release/wepp-forest-rs", root / "observer")
    replay(root, root / "runs")
