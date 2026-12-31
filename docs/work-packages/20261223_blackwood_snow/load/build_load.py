"""Isolated variants of the archived tracked-temperature study."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "compaction"))
import compile_study as prior

TEMPERATURE = {"creep": "start_c", "isothermal": "0."}


def variant(base, law, arm, audit):
    s = prior.variant(base, "tracked", arm, audit)
    s = prior.build.replace(
        s,
        "let settle = heat.ratio(self.density);",
        f"let settle = loading(before,{TEMPERATURE[law]});",
    )
    # Drop the unused fixed-limit and two-regime compaction helpers.
    s = prior.build.replace(s, (prior.HERE / "settling.rs").read_text(), "")
    s = (
        s[: s.index("    fn ratio(self, density: Depth)")]
        + s[s.index("    fn mix(self, old: f64") :]
    )
    return s + (HERE / "creep.rs").read_text()


def build(work, law, arm):
    src = prior.build.source(work / f"build-{law}-{arm}")
    path = src / "src/continuous/winter.rs"
    driver = path.with_name("driver.rs")
    base = path.read_text()
    line = "pack.depth = ini.thaw_line[0] as Depth;"
    driver.write_text(
        prior.build.replace(driver.read_text(), line, line + " pack.initialize_ice();")
    )
    (work / law).mkdir(exist_ok=True)
    for audit in [False, True]:
        path.write_text(variant(base, law, arm, audit))
        subprocess.run(
            ["cargo", "build", "--locked", "--release", "--jobs", "6"],
            cwd=src,
            check=True,
        )
        name = arm + ("-audit" if audit else "")
        shutil.copy2(src / "target/release/wepp-forest-rs", work / law / name)
        print(law, name, "ready", flush=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), *sys.argv[2:])
