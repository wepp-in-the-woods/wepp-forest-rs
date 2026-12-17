"""Compare Grand Lake step and daily reports with the MR-10–12 independent audit."""
from pathlib import Path
import sys

# Load just the reusable functions of the original historical audit.
here = Path(__file__).resolve().parent
source = here.parent/"20261216_mr10_mr12_channel"
sys.path.insert(0, str(source))
from audit import audit, compare

for case in ("first", "midnight"):
    parent, revised = (Path(arg)/case for arg in sys.argv[1:3])
    assert (parent/"output/H1.hbp").read_bytes() == (revised/"output/H1.hbp").read_bytes()
    assert (parent/"inlet.csv").read_bytes() == (revised/"inlet.csv").read_bytes()
    for run in (parent, revised):
        for name in ("sediment_steps.csv", "sediment_budget.csv", "bed_storage.csv"):
            assert (run/"default"/name).read_bytes() == (run/"average"/name).read_bytes()
    compare(audit(parent/"default"), audit(revised/"default"), case)
