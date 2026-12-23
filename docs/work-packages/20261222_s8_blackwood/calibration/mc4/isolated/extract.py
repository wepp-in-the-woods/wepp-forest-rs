"""Generate a dependency-free diagnostic containing production channel bodies verbatim."""

import hashlib
import sys
from pathlib import Path
from subprocess import check_output

here = Path(__file__).resolve().parent
repo = Path(sys.argv[1])
rev = sys.argv[2]
step = int(sys.argv[3])
assert step > 0 and 600 % step == 0


def code(name):
    return check_output(["git", "-C", str(repo), "show", rev + ":src/" + name]).decode()


def between(text, left, right):
    a = text.index(left)
    b = text.index(right, a + 1)
    return text[a:b]


channel = code("channel.rs")
interval = code("channel_interval.rs")
pass_day = code("pass_day.rs")
bodies = between(channel, "struct Geometry {", "// Forest src/wshchr.for, MC4OUT.")
slope = between(channel, "const MIN_ROUTING_SLOPE", "pub fn run(")
clock = between(pass_day, "pub const STEP_SECONDS", "/// Interval totals.")
assert clock.count(" = 600;") == 1
clock = clock.replace(" = 600;", f" = {step};")
water = between(interval, "pub(super) struct WaterGrid", "pub(super) struct Exchange")
water = water.replace(
    "    head: Rates,\n    pub(super) opening:",
    "    pub(super) trace: Rates,\n    head: Rates,\n    pub(super) opening:",
    1,
)
water = water.replace(
    "            head: [0.; N + 1],",
    "            trace: [0.; N + 1],\n            head: [0.; N + 1],",
    1,
)
water = water.replace(
    "        self.head = head;", "        self.trace = *out;\n        self.head = head;"
)
geometry = between(
    channel,
    "        let (routing_slope, profile_slope) = channel_slopes(plane);",
    "        let mut water = wepp_forest_rs::continuous::channel_water::Water::from_inputs(",
)
(here / "src/production.rs").write_text(
    clock
    + "const N: usize=INTERVALS;\nconst DT: f32=STEP_SECONDS as f32;\ntype Rates=[f32;N+1];\nmod interval {use super::*;\n"
    + water
    + "}\n"
    + bodies
    + slope
    + "fn make_geometry(plane:&slope::SlopeOfe,section:&Section) -> Geometry {\n"
    + geometry
    + "g\n}\n"
)
(here / "production.sha256").write_text(
    "".join(
        f"{hashlib.sha256(s.encode()).hexdigest()}  {name}\n"
        for name, s in [
            ("channel.rs", channel),
            ("Geometry through Reach::solve", bodies),
            ("channel_slopes", slope),
            ("geometry setup", geometry),
        ]
    )
)
