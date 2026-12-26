"""Instrument an isolated Forest source archive. No production settings."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = "1d406902b238280a2e8e796d496e5201e357c545"


def build(work):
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
    ) as archive:
        subprocess.run(["tar", "-x", "-C", src], stdin=archive.stdout, check=True)
        assert archive.wait() == 0
    path = src / "src/continuous/winter.rs"
    s = path.read_text()
    for old, new in [
        (
            "#[derive(Default)]\npub(super) struct Input",
            "#[derive(Default, Clone)]\npub(super) struct Input",
        ),
        ("pub(super) fn step(", "fn measured("),
        (
            "mut frost_hour: impl FnMut(f32, f32, f32, Depth, Depth),",
            """mut frost_hour: impl FnMut(f32, f32, f32, Depth, Depth),
        id: usize, log: &mut BufWriter<std::fs::File>,""",
        ),
        ("self.age += 1;", "let age0 = self.age; self.age += 1;"),
        (
            "let water = input.hourly[index];",
            """let water = input.hourly[index];
            let (d0, rho0, opening_age) = (self.depth, self.density, if index == 0 {age0} else {self.age});
            let mut terms = [0.0_f64; 5];""",
        ),
        (
            "if snow > 0. {\n                // WINTER",
            """let rain0 = rain;
            if snow > 0. {
                // WINTER""",
        ),
        (
            "let remaining = self.depth - melt",
            """terms = [a as f64, b as f64, c as f64, d as f64, melt as f64 * 1000.];
                    let remaining = self.depth - melt""",
        ),
        (
            "*release += rain;",
            """let out = *release;
            *release += rain;
            let dew4 = input.humidity.unwrap().dew_point(temp as f64, day.tmin, day.tmax).unwrap();
            for x in [
                (day.year * 1000 + j) as f64, id as f64, hour as f64,
                d0 as f64, rho0 as f64, opening_age as f64,
                avg as f64, temp as f64, day.tdpt, dew4,
                radiation as f64, day.vwind, cover as f64, sky.cloud_fraction as f64,
                water as f64 * 1000., rain0 as f64 * 1000.,
                terms[0], terms[1], terms[2], terms[3], terms[4],
                out as f64 * 1000., (rain0 - rain) as f64 * 1000., *release as f64 * 1000.,
                self.depth as f64, self.density as f64, self.age as f64
            ] { log.write_all(&x.to_le_bytes()).unwrap(); }""",
        ),
    ]:
        assert s.count(old) == 1, old
        s = s.replace(old, new)
    path.write_text(s + "\n" + (HERE / "probe.rs").read_text())
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=src, check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
