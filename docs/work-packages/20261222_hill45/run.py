"""Manual scratch replay of the full year for Kamloops hill 45."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from build import change

PIN = "12d5b18b00654af3fa411207753d016fcb806515"
CASES = [(0, 1)] + [(dx, d) for dx in (4, 3, 2, 1, 0.5, 0.25) for d in (1, 2, 4, 8, 16)]
CASES.extend((2, 1 + 10**-i) for i in range(2, 6))


def build(root):
    tree = root / "src"
    tree.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            PIN,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples",
            "docs",
            "tests",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", tree], stdin=git.stdout, check=True)
        assert git.wait() == 0
    src = tree / "src/continuous"
    wave = src / "wave.rs"
    with wave.open("a") as f:
        f.write("""
pub(super) fn trial() -> &'static [f64] {
    static VALUES: std::sync::OnceLock<Vec<f64>> = std::sync::OnceLock::new();
    VALUES.get_or_init(|| std::fs::read_to_string("trial").unwrap()
        .split_whitespace().map(|s|s.parse().unwrap()).collect())
}
""")
    change(
        src / "driver.rs",
        "distributed.then_some(wave::DISTRIBUTED_SPACING_M)",
        "distributed.then_some(wave::trial()[0])",
    )
    change(wave, "left.min(dx / speed)", "left.min(dx / speed / trial()[1])")
    change(
        wave,
        "assert!(elapsed + step > elapsed,",
        "let step = step.min(60. / trial()[1]); assert!(elapsed + step > elapsed,",
    )
    erosion = src / "erosion.rs"
    change(
        erosion,
        "let (diameter, gravity) = erosion_effective_particle(&classes)?;",
        """
    eprintln!("STD {} {} {} {} {} {} {} {} {} {} {} {}",soil.ki*adj.kiadjf*f64::from(day.nozzle_energy),delivery.ratio,
        intensity.effint_m_s,intensity.effdrr_s,runoff,detachment,width,spacing,duration,hydraulics.shrsol_pa,transport.tcend_kg_s_m,hydraulic_length);
    let (diameter, gravity) = erosion_effective_particle(&classes)?;""",
    )
    change(
        erosion,
        "det += b.det;",
        """eprintln!("HOUR {} {} {} {} {} {}",h+1,depth,b.det,b.dep,export*plane.fwidth,b.interrill_kg_m2);
            det += b.det;""",
    )
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "let out = physics\n                .cell(",
        "let before_cell = gross[i]; let out = physics\n                .cell(",
    )
    change(
        timed,
        "cell.mix(&moving);",
        """
            if water.spill>0. || water.mobile>0. || before_cell!=gross[i] {
                eprintln!("CELL {} {} {} {} {} {} {} {} {} {} {} {} {} {}",source.1,step.end,step.dt,i+1,step.rain_rate,water.spill,water.mobile,water.out,
                    (gross[i][0]-before_cell[0])*physics.width,(before_cell[1]-gross[i][1])*physics.width,total(out.classes()),
                    physics.ki,physics.delivery.ratio,physics.area/cells as f64);
            }
            cell.mix(&moving);""",
    )
    change(
        timed,
        "hour.accumulate(&balance);",
        """
                if total(balance.interrill)+total(balance.rill)+total(balance.deposited)+total(balance.exported)>0. {
                    eprintln!("STEP {} {} {} {} {} {} {} {} {} {} {} {:?}",source.1,step.end,step.dt,total(balance.interrill),total(balance.rill),
                        total(balance.deposited),total(balance.exported),total(state.inventory().classes()),balance.shear,p.critical,balance.capacity,balance.exported);
                }
                hour.accumulate(&balance);""",
    )
    if Path("target/release").is_dir():
        shutil.copytree("target/release", tree / "target/release")
    subprocess.run(
        ["cargo", "build", "--release", "--offline", "--locked"], cwd=tree, check=True
    )
    return tree / "target/release/wepp-forest-rs"


def run(root, bin_, deck, case):
    dx, div = case
    site = root / f"{dx}-{div}"
    site.mkdir()
    (site / "trial").write_text(f"{dx} {div}")
    control = "h45.toml" if dx else "std45.toml"
    with (site / "log").open("wb") as f:
        subprocess.run(
            [bin_, "hillslopes", "out", deck / "runs" / control, "--threads", "1"],
            cwd=site,
            stderr=f,
            check=True,
        )
    ref = "8" if dx else "standard"
    if case in [(2, 1), (0, 1)]:
        assert (site / "out/H45.hbp").read_bytes() == (
            deck / ref / "output/H45.hbp"
        ).read_bytes()
    print(case, "done", flush=True)


if __name__ == "__main__":
    root, deck = (Path(s).resolve() for s in sys.argv[1:])
    for line in (
        (HERE.parent / "20261222_kamloops/inputs.sha256").read_text().splitlines()
    ):
        digest, name = line.split()
        if name.startswith("p45.") or name.endswith(".txt"):
            assert (
                hashlib.sha256((deck / "runs" / name).read_bytes()).hexdigest()
                == digest
            )
    binary = build(root)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda case: run(root, binary, deck, case), CASES))
    for day in (208, 314):
        with (root / f"trace{day}").open("wb") as f:
            subprocess.run(
                [binary, "run", deck / "runs/h45.toml", "--trace", "1", str(day)],
                cwd=root / "2-1",
                stderr=f,
                stdout=subprocess.DEVNULL,
                check=True,
            )
