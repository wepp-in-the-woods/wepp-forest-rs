"""Repeat the entire development and P11 series separately after host contention."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261222_profile"))
import scores
import timing

root = Path(sys.argv[1]).resolve()
timing.CHALLENGE = scores.CHALLENGE = ()
timing.main(root)
scores.score(root)
