"""Verify archived Blackwood GW8 Rule before copying any scenarios."""

import hashlib
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
gw = here.parents[1] / "20261228_groundwater/gw8"
sys.path.insert(0, str(gw))
import evaluate as ev
import numpy as np
import pandas as pd

x = Path(os.environ["X"])
ref = Path(os.environ["G"]) / "Rule"


def sha(f):
    with f.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def archive():
    record = pd.read_csv(gw / "results/inputs.csv").set_index("deck").loc["Rule"]
    assert sha(ref / "verified.csv") == record.verified_sha256
    assert sha(ref / "output/H.recharge.json") == record.receipt_sha256
    assert sha(ref / "runs/pw0.run.toml") == record.control_sha256
    table = pd.read_csv(ref / "verified.csv")
    assert len(table) == 601 and table.days.eq(16802).all()
    for row in table.itertuples():
        assert sha(ref / f"output/H{row.hill}.hbp") == row.new_sha256
    with (x / "inputs.sha256").open("w") as out:
        for folder in ("hills", "runs"):
            for f in sorted((ref / folder).iterdir()):
                print(sha(f), f.relative_to(ref), file=out, sep="  ")
    print("601 passes and 10,098,002 days verified")
    out = ref / "f100/output"
    d, stat, _ = ev.check(out, ref / "runs", "Rule", "f100", 1.0, "2025-12-31")
    stat.update(ev.source_budget(out.parent / "stderr", d))
    expected = pd.read_csv(gw / "results/closure.csv").set_index("run").loc["Rule-f100"]
    for k, v in expected.dropna().items():
        if isinstance(v, str):
            assert stat[k] == v, k
        else:
            np.testing.assert_allclose(stat[k], v, rtol=1e-10, atol=1e-11, err_msg=k)
    d.to_csv(x / "A.daily.csv", index_label="date")
    ev.save([stat], x / "A.audit.csv")
    print("GW8 archived Rule verified")


if __name__ == "__main__":
    assert __debug__
    archive()
