"""Compare completed pre-repair histories and the 600 original passes on P25."""

import csv
import sys
from pathlib import Path
import pandas as pd
from audit import sha
from cases import case_path, HERE


def compare(old, work, label):
    a, b = [case_path(w, label) for w in (old, work)]

    def passes(root):
        with (root / "audit.csv").open() as f:
            return {int(r["hill"]): r["pass_sha256"] for r in csv.DictReader(f)}

    if label == "P25":
        left = {int(p.stem[1:]): sha(p) for p in (a / "output").glob("H*.hbp")}
        assert set(left) == set(range(1, 602)) - {44}
    else:
        left = passes(a)
        assert len(left) == 601
    right = passes(b)
    changed = [h for h in sorted(left) if left[h] != right[h]]
    out = dict(
        case=label,
        matched=len(left),
        changed=len(changed),
        hills=" ".join(map(str, changed)),
    )
    if label != "P25":
        x, y = [pd.read_parquet(p / "all.parquet") for p in (a, b)]
        assert x.index.equals(y.index)
        gap = y.q - x.q
        out.update(
            days=len(x),
            max_abs_flow_change_m3_s=gap.abs().max(),
            date=gap.abs().idxmax().date() if gap.any() else "",
            change_m3=gap.sum() * 86400,
            max_abs_et_change_mm=(y.et - x.et).abs().max(),
            max_abs_swe_change_mm=(y.swe - x.swe).abs().max(),
        )
    return out


if __name__ == "__main__":
    old, work = map(Path, sys.argv[1:])
    rows = [
        compare(old, work, k)
        for k in ("base", "previous", "standard", "S25", "D25", "Q25", "P25")
    ]
    tab = pd.DataFrame(rows)
    print(tab.to_string(index=False))
    tab.to_csv(HERE / "impact.csv", index=False, float_format="%.10g")
