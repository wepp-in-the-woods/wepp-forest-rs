"""Compile scratch replays from src/channel.rs with a different MC4 interval."""

import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument("steps", type=int, nargs="+")
args = parser.parse_args()
s = Path("src/channel.rs").read_text()
head = s[s.index("struct Geometry {") : s.index("impl Sources {")]
body = s[
    s.index("// Retain the one-day MC4") : s.index("// Forest src/wshchr.for, MC4OUT.")
]
body = body.replace("    interval: Option<Box<interval::WaterGrid>>,", "").replace(
    "    sampling: SourceSampling,", "    stats: Stats,"
)
# Remove the two sediment/reporting callbacks only. Neither feeds back into water.
body = (
    body[: body.index("            if let Some(grid) = &mut self.interval")]
    + """
            if qref > 0. {
            self.stats.samples += 1;
            self.stats.capped += u64::from(self.capped);
            self.stats.negative += u64::from(c3 < 0.);
            self.stats.short += u64::from(grid.tk * (grid.n as f32) < DT * 0.5);
            self.stats.cells += grid.n as u64;
            }
        }
"""
    + body[body.index("        self.storage = stock;") :]
)
for dt in args.steps:
    assert dt > 0 and 600 % dt == 0
    target = args.directory / f"route{dt}"
    path = target.with_suffix(".rs")
    path.write_text(
        f"const SECONDS:usize={dt};\n" + head + body + (HERE / "replay.rs").read_text()
    )
    subprocess.run(
        ["rustc", "--edition=2024", "-O", "-A", "warnings", path, "-o", target],
        check=True,
    )
