"""Extract the pinned openWEPP resistance and implicit hydraulic calculation."""

import subprocess
import sys
from pathlib import Path

rev = "ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2"
base = "crates/openwepp-hillslope-orchestrator/src/ofe_routing/"


def source(file):
    return subprocess.check_output(
        ["git", "-C", sys.argv[1], "show", rev + ":" + base + file + ".rs"]
    ).decode()


out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
(out / "friction.rs").write_text(source("friction"))
kw = source("kinematic_wave")
code = (
    kw[kw.index("use super::friction::{") : kw.index("struct StepCelerity")]
    .rsplit("#[derive", 1)[0]
    .replace("use super::profile;", "")
)
(out / "hydraulics.rs").write_text(
    code
    + """
#[derive(Debug)]
pub(super) enum RoutingError { InvalidCellParameter, NonFiniteState }
"""
    + Path(__file__).with_name("adapter.rs").read_text()
)
