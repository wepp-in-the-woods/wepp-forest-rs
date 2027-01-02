"""Replay the twelve rectangular cases that motivated the timing question."""

import io
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

study = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(study / "i0"))
from cases import deck, matrix, weather, write
from pilot import manifest, sha

root = Path(sys.argv[1]).resolve()
old = pd.read_csv(study / "exchange/totals.csv").set_index(["schedule", "case"])
original = json.loads((study / "i0/manifest.json").read_text())
profiles = dict(matrix())
records = []
for case, prior in old.loc["adaptive"].iterrows():
    name, k = case.rsplit("-", 1)
    files = deck(**profiles[name])
    assert manifest(files) == original["profiles"][name]
    files["p.cli"] = weather(k)
    assert sha(files["p.cli"].encode()) == original["weather"][k]
    p = root / "synthetic" / case
    write(p, files)
    (p / "experiment").write_text("carry 0 0")
    with (p / "log").open("w") as log:
        subprocess.run(
            [root / "research", "hillslopes", "out", "run.toml", "--threads", "1"],
            cwd=p,
            stdout=log,
            stderr=log,
            check=True,
        )
    src = (p / "log").read_text()
    ledgers = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        src,
    )
    assert len(ledgers) == 5 and all(
        int(n) == 366 and abs(float(m)) <= float(b) for _, n, _, m, b in ledgers
    )
    f = pd.read_parquet(next((p / "out/interchange").glob("*.recharge.parquet")))
    assert pd.DatetimeIndex(f.date).equals(pd.date_range("1980-01-01", "1980-12-31"))
    m = pd.read_csv(
        io.StringIO("\n".join(x[2:] for x in src.splitlines() if x.startswith("M,"))),
        names=["day", "gain_kg", "loss_kg", "outlet_kg"],
    )
    assert (m.day == np.arange(366)).all()
    np.testing.assert_allclose(
        m.gain_kg - m.loss_kg, f.sediment_kg, atol=1e-8, rtol=1e-9
    )
    np.testing.assert_allclose(
        np.stack(f.class_kg).sum(1), f.sediment_kg, atol=1e-8, rtol=1e-9
    )
    m["outlet_m3"] = f.surface_m3
    rows = {"adaptive": prior, "carry": m.iloc[6:13].sum(), "ten": old.loc["ten", case]}
    for label, r in rows.items():
        records.append(
            {
                "case": case,
                "schedule": label,
                **{k: r[k] for k in ["outlet_m3", "gain_kg", "loss_kg", "outlet_kg"]},
            }
        )
assert len(records) == 36
df = pd.DataFrame(records)
df.to_csv(root / "results/synthetic.csv", index=False)
print(df.groupby("schedule").sum(numeric_only=True))
