"""Verify the calibrated archives and the new Fortran and Rust run inputs."""

import pandas as pd
from common import S8, cal, digest, run, save, work
from validate import inputs

# isort: split
from check_inputs import paired

key = "p120_t15"
rows = []
for label in ["archive", "matched"]:
    if label == "archive":
        root = cal
    else:
        root = work / "paired"
        for folder, source in [("native", work / "F25" / key), ("final", run("P25"))]:
            link = root / folder / key
            link.parent.mkdir(exist_ok=True, parents=True)
            if not link.exists():
                link.symlink_to(source)
            assert link.resolve() == source.resolve()
    case, n, sha = paired(root, key)
    assert n == 3615
    if label == "archive":
        ref = pd.read_csv(S8 / "calibration/inputs.csv").set_index("case")
        assert ref.loc[key, "paired_inputs_sha256"] == sha
    print(label, n, sha, flush=True)
    rows.append({"pair": label, "files": n, "sha256": sha})
assert rows[0]["sha256"] != rows[1]["sha256"]
inputs("P25")
assert digest(run("P25").parent / "model") == digest(run("C25").parent / "model")
for row in (cal / "final/p120_t15.sha256").read_text().splitlines():
    sha, name = row.split()
    if name.startswith("runs/"):
        assert digest(cal / "final" / key / name) == sha
save(pd.DataFrame(rows), "calibrated-inputs")
