"""Build dedicated scratch executables. No scientific options in the shipped CLI."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = "f0766a25739873b7b8b2ccaf29f321d78127964b"


def source(work):
    src = work / "src"
    src.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(
        [
            "git",
            "archive",
            REV,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples/p23-day94",
        ],
        stdout=subprocess.PIPE,
    ) as a:
        subprocess.run(["tar", "-x", "-C", src], stdin=a.stdout, check=True)
        assert a.wait() == 0
    return src


def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def candidate(base, fraction, audit):
    s = replace(
        base,
        "pub struct Snow {",
        "pub struct Snow {\n    ice: Depth,\n    liquid: Depth,",
    )
    s = replace(s, "self.depth * self.density / 1000.", "self.ice + self.liquid")
    s = replace(s, "let (snow, mut rain) = match", "let (snow, frozen, rain) = match")
    s = replace(
        s,
        "(depth, if depth > 0. { 0. } else { water })",
        "if depth > 0. { (depth, water, 0.) } else { (0., 0., water) }",
    )
    s = replace(
        s,
        "(frozen * (1000. / fresh_density), water - frozen)",
        "(frozen * (1000. / fresh_density), frozen, water - frozen)",
    )
    s = replace(
        s,
        "PrecipitationPhase::HarderPomeroyHourly => (0., 0.),",
        "PrecipitationPhase::HarderPomeroyHourly => (0., 0., 0.),",
    )
    # Use the original four MELT terms and original daily gate.
    i = s.index("            if self.depth <= 0. {\n                self.depth = snow;")
    j = s.index("            *release += rain;", i) + len(
        "            *release += rain;"
    )
    energy = s[
        s.index("                    let tf = temp", i) : s.index(
            "                    let full =", i
        )
    ]
    settlement = s[
        s.index("                    let settle =", i) : s.index(
            "                    self.density = (old_density", i
        )
    ]
    s = (
        s[:i]
        + """
            let before = Inventory {ice:self.ice, liquid:self.liquid, depth:self.depth};
            let settle = if avg < 0. && self.depth > 0. {
                let old_density = self.density;
                """
        + settlement
        + """
                settle as Depth
            } else { 1. };
            let potential = if avg >= 0. && self.depth > 0. {
                """
        + energy
        + """
                energy
            } else { 0. };
            let flux = before.advance(frozen,snow,rain,potential,settle,"""
        + fraction
        + """);
            self.depth = flux.pack.depth;
            self.ice = flux.pack.ice;
            self.liquid = flux.pack.liquid;
            self.density = if self.depth > 0. { self.swe()*1000./self.depth } else { 0. };
            *release = flux.released;
            released_rain |= flux.rain_out > 0.;
            """
        + (
            "audit(day.year,j,hour,water,rain,before,flux,self.pending());"
            if audit
            else ""
        )
        + s[j:]
    )
    s += "\n" + (HERE / "store.rs").read_text()
    if audit:
        s = replace(
            s,
            "        Ok(WinterRelease {",
            """        self.checkpoint();
        Ok(WinterRelease {""",
        )
        s += "\n" + (HERE / "audit.rs").read_text()
    return s


def build(work, arms):
    src = source(work)
    path = src / "src/continuous/winter.rs"
    driver = path.with_name("driver.rs")
    base = path.read_text()
    start = driver.read_text()
    init = replace(
        start,
        "pack.depth = ini.thaw_line[0] as Depth;",
        "pack.depth = ini.thaw_line[0] as Depth; pack.initialize_ice();",
    )
    for name in arms:
        audit = name.endswith("-audit")
        f = {"zero": "0.", "pore": "0.01", "legacy": None}[name.split("-")[0]]
        path.write_text(
            base
            if f is None
            else candidate(base, f, audit)
            + """
impl Snow {
    pub(super) fn initialize_ice(&mut self) { self.ice=self.depth * 0.1; }
}
"""
        )
        driver.write_text(start if f is None else init)
        subprocess.run(["cargo", "build", "--locked", "--release"], cwd=src, check=True)
        shutil.copy2(src / "target/release/wepp-forest-rs", work / name)
        print("Built", name, flush=True)


if __name__ == "__main__":
    build(
        Path(sys.argv[1]),
        sys.argv[2:] or ["legacy", "zero", "pore", "zero-audit", "pore-audit"],
    )
