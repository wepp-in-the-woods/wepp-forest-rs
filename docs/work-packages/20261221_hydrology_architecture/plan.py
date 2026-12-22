"""Print the bounded Stage 2A development manifest without running a model."""

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from stage_hillslope import ROOT, inputs, verify

# Whole histories in the fast loop. Use the second set at architecture
# milestones only. Neither set includes the two stopped histories.
DEVELOPMENT = (1, 925, 1641, 1617, 1660)
CHALLENGE = (459, 485, 1143)


def main():
    with (ROOT / "inventory.csv").open() as stream:
        archive = list(csv.DictReader(stream))
    with (
        HERE.parent / "20261221_distributed_hydrology" / "pairs.csv"
    ).open() as stream:
        completed = {row["id"]: row for row in csv.DictReader(stream)}

    fields = [
        "run",
        "first_year",
        "years",
        "ofes",
        "soil",
        "ksflag",
        "management",
        "balance",
        "wq_config",
        "sha256",
    ]
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["set", "id", *fields, "stage1_control_s", "stage1_trial_s"])
    for group, ids in [("development", DEVELOPMENT), ("challenge", CHALLENGE)]:
        for idx in ids:
            row = archive[idx - 1]
            if row["balance"] != "hourly" or str(idx) not in completed:
                raise ValueError(f"{idx} needs a completed hourly Stage 1 history")
            deck = ROOT / row["run"]
            shared, hills = inputs(deck.parent)
            verify(shared + hills.get(deck.stem, []), row)
            pair = completed[str(idx)]
            out.writerow(
                [
                    group,
                    idx,
                    *(row[k] for k in fields),
                    pair["control_s"],
                    pair["trial_s"],
                ]
            )


if __name__ == "__main__":
    main()
