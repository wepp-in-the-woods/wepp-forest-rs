"""Check replay membership and prepare the existing hourly balance audit."""
import csv
import filecmp
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "all"


def status(lane):
    with (root / lane / "status.csv").open() as f:
        return {int(r["id"]): r for r in csv.DictReader(f)}


rows = status("parent")
assert rows == status("final") == status("warchive")
assert {i for i, r in rows.items() if r["status"] != "ok"} == {1498, 1501}
changed = []
ledgers = []
with (root / "final/verified.csv").open("w") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "balance", "ofes", "status"], lineterminator="\n")
    writer.writeheader()
    for i, r in sorted(rows.items()):
        if r["status"] != "ok":
            continue
        writer.writerow(r)
        before, after = (root / lane / str(i) for lane in ("parent", "final"))
        for name, ids in [("daily.csv", changed), ("ledger.csv", ledgers)]:
            assert (before / name).exists() == (after / name).exists()
            if (before / name).exists() and not filecmp.cmp(before / name, after / name, shallow=False):
                ids.append(i)
print(len(changed), "changed daily files and changed ledgers", ledgers)
(root / "changed.txt").write_text(" ".join(map(str, changed)) + "\n")
