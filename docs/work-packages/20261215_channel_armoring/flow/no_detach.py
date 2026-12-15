"""Remove channel erodibility only. Leave existing deposition and water routing on."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sweep import execute

execute(Path(sys.argv[1]).resolve(), [("black", "no_detach", 0, 0, 1)])
