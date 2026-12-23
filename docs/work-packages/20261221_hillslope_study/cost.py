"""Two same-grid shortcuts in a fresh copy of the W06 source tree."""

import subprocess
import sys
from pathlib import Path

from capture import change, rebuild

PIN = "716195208cb3180badb45b9b36b46099d9d30dee"


def cost(root, audit=False):
    dest = root / "fixed-src"

    def restore(path):
        file = dest / path
        file.write_bytes(subprocess.check_output(["git", "show", f"{PIN}:{path}"]))
        return file

    restore("src/continuous/hourly.rs")
    timed = restore("src/continuous/erosion/timed.rs")
    change(
        timed,
        "let out = physics\n                .cell(",
        """
            // A dry outgoing face with no suspension cannot generate,
            // deposit or export. Incoming stock still arrives at close.
            if water.out==0. && cell.0.is_empty() {
                cell.mix(&moving);
                moving=Load::default();
                continue;
            }
            let out = physics
                .cell(""",
    )
    operands = restore("third_party/openwepp/erosion/erosion_operands.rs")
    change(
        operands,
        "let (shrend_raw, _) = erosion_shears(",
        """let (shrend_raw, _) = if slopes.cnslp==slopes.slpend {
        (shrsol_raw,width_m)
    } else { erosion_shears(""",
    )
    change(
        operands,
        "    )?;\n    // `param.for:202,209`",
        "    )? };\n    // `param.for:202,209`",
    )
    if audit:
        sys.path.insert(
            0,
            str(
                Path(__file__).resolve().parent.parent
                / "20261221_conservative_water_state"
            ),
        )
        from build_water import instrument

        instrument(dest / "src/continuous")
    rebuild(root, "observed" if audit else "reuse")


if __name__ == "__main__":
    cost(Path(sys.argv[1]).resolve(), sys.argv[2:] == ["observed"])
