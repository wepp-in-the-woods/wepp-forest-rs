"""Build the two fixed-asymptote experiments outside the repository."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORE = HERE.parent / "storage"
sys.path.insert(0, str(STORE))
import build

LIMITS = {"cold": 300, "melt": 500}


def tracked(s, audit):
    s = build.replace(s, "pub struct Snow {", "pub struct Snow {\n    ice_c: f64,")
    s = build.replace(
        s,
        "let settle = settlement_ratio(self.density, 300., 1.);",
        """
            let start_c = self.ice_c;
            let heat = exposure(start_c, temp.into(), self.ice as f64, self.depth as f64, 1.);
            let settle = heat.ratio(self.density);""",
    )
    s = build.replace(
        s,
        "self.depth = flux.pack.depth;",
        """
            self.ice_c = heat.mix((self.ice - flux.melted) as f64, frozen as f64, temp.into());
            self.depth = flux.pack.depth;""",
    )
    if audit:
        s = build.replace(
            s,
            "        ]\n        .map(f64::to_le_bytes);",
            "            self.ice_c,\n        ]\n        .map(f64::to_le_bytes);",
        )
        s = build.replace(s, "ice: z[0] as Depth,", "ice_c: z[14], ice: z[0] as Depth,")
        s = build.replace(
            s,
            "audit(day.year,j,hour,",
            "heatlog(hour,temp,start_c,heat,self.ice_c); audit(day.year,j,hour,",
        )
        s += (HERE / "heatlog.rs").read_text()
    return s + (HERE / "thermal.rs").read_text()


def variant(base, law, arm, audit):
    s = build.candidate(base, {"zero": "0.", "pore": "0.01"}[arm], audit)
    start = s.index("            let settle = if avg < 0.")
    stop = s.index("            let potential =", start)
    code = (
        s[:start]
        + f"            let settle = settlement_ratio(self.density, {LIMITS.get(law, 300)}., 1.);\n"
        + s[stop:]
        + """
impl Snow {
    pub(super) fn initialize_ice(&mut self) { self.ice=self.depth * 0.1; }
}
"""
        + (HERE / "settling.rs").read_text()
    )
    return tracked(code, audit) if law == "tracked" else code


def compile_law(work, law, arm):
    assert law in [*LIMITS, "tracked"]
    src = build.source(work / ("build-" + law + "-" + arm))
    path = src / "src/continuous/winter.rs"
    driver = path.with_name("driver.rs")
    base = path.read_text()
    line = "pack.depth = ini.thaw_line[0] as Depth;"
    driver.write_text(
        build.replace(driver.read_text(), line, line + " pack.initialize_ice();")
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
    compile_law(Path(sys.argv[1]).resolve(), *sys.argv[2:])
