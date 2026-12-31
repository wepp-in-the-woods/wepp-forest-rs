"""Change only the three erosion inputs in the updated mineral profile, before rubble."""

import json
import shutil

import pandas as pd
from paired import x

keys = ("interrill_erodibility_kg_s_m4", "rill_erodibility_s_m", "critical_shear_pa")


def prepare():
    records = []
    (x / "F").mkdir()
    for i in range(1, 865):
        d = x / "F" / str(i)
        d.mkdir()
        p = f"p{i}.soil.yaml"
        for f in ("frost.txt", "pmetpara.txt", f"p{i}.cli", f"p{i}.man", f"p{i}.slp"):
            (d / f).symlink_to((x / "E" / str(i) / f).resolve())
        # Run files resolve relative to the physical deck directory.
        shutil.copyfile(x / "E" / str(i) / "run.toml", d / "run.toml")
        old = json.loads((x / "D0" / str(i) / "D0.yaml").read_bytes())
        new = json.loads((x / "E" / str(i) / p).read_bytes())
        for j, (o, n) in enumerate(zip(old["ofes"], new["ofes"], strict=True), 1):
            before = {k: o["mineral"][k] for k in keys}
            after = {k: n["specialization"][k] for k in keys}
            records.append(
                dict(
                    hill=i,
                    ofe=j,
                    **{"old_" + k: v for k, v in before.items()},
                    **{"new_" + k: v for k, v in after.items()},
                )
            )
            n["specialization"].update(before)
        (d / p).write_text(json.dumps(new, sort_keys=True))
    pd.DataFrame(records).to_csv(x / "erosion.csv", index=False)


if __name__ == "__main__":
    prepare()
