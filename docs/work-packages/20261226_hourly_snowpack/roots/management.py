"""Cross-check project OFE land-use keys against staged plant definitions."""

import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd
from panel import RUNS


def inventory(root):
    state = json.loads((root / "landuse.nodb").read_text())["py/state"]
    ids = pd.read_parquet(root / "landuse/landuse.parquet")
    for r in ids.sort_values("wepp_id").itertuples():
        h = r.wepp_id
        topaz = str(r.topaz_id)
        keys = state["domlc_mofe_d"][topaz]
        deck = root / f"wepp/runs/p{h}.man"
        text = deck.read_text()
        lines = text.splitlines()
        aliases = next(
            (
                json.loads(s.split(": ", 1)[1])
                for s in lines
                if s.startswith("# MIPA-01 plant identities: ")
            ),
            {},
        )
        definitions = [i for i, s in enumerate(lines) if s.strip() == "WeppWillSet"]
        assert int(lines[1].split()[0]) == len(keys) == len(definitions)
        for ofe, j in enumerate(definitions, 1):
            key = keys[str(ofe)]
            name = lines[j - 5].strip()
            original = aliases[name]["original"] if name in aliases else name
            rdmax = float(lines[j + 4].split()[5])
            yield {
                "hill": h,
                "topaz": topaz,
                "ofe": ofe,
                "key": key,
                "template": state["managements"][key]["man_fn"],
                "plant": re.sub(r"^OFE\d+_", "", original),
                "rdmax_m": rdmax,
                "sha256": hashlib.sha256(deck.read_bytes()).hexdigest(),
            }


def main(out):
    x = pd.concat(
        [pd.DataFrame(inventory(Path("/wc1/runs") / path)) for path in RUNS.values()],
        keys=RUNS.keys(),
        names=["basin", "row"],
    ).reset_index(level=0)
    groups = x.groupby(["basin", "key", "template", "plant", "rdmax_m"]).size()
    print(groups.to_string())
    groups.to_csv(out / "management.csv", header=["ofes"])
    mismatches = x[x.key.isin(["42", "43"]) & (x.rdmax_m != 2)]
    mismatches.to_csv(out / "exceptions.csv", index=False)
    panel = pd.read_csv(out / "audit.csv")
    check = panel.merge(x, on=["basin", "hill", "ofe"], validate="many_to_one")
    assert (
        len(check) == len(panel)
        and (check.rdmax_m * 1000 == check.rdmax_min).all()
        and (check.rdmax_max == check.rdmax_min).all()
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
