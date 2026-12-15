"""Stage archived hillslopes and run the pinned references in scratch."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from replay_local import CASES, COMMON_SUPPORT

root, parent, forest = (Path(p).resolve() for p in sys.argv[1:4])


def run(case):
    project, hill, _start, _years, _ofes, extras, digest = case
    src = (
        Path(__file__).resolve().parents[3]
        / "diagnostics/hillslopes/cloud"
        / project[:2]
        / project
        / "wepp/runs"
    )
    folder = root / project
    deck = f"p{hill}.run"
    runs = folder / "runs"
    names = sorted(
        [f"p{hill}.{ext}" for ext in ("run", "cli", "man", "slp", "sol")]
        + COMMON_SUPPORT
        + extras
    )
    files = {f: (src / f).read_bytes() for f in names}
    manifest = "".join(
        f"{sha256(data).hexdigest()}  {f}\n" for f, data in files.items()
    )
    assert sha256(manifest.encode()).hexdigest() == digest, project
    runs.mkdir(parents=True, exist_ok=True)
    (folder / "output").mkdir(exist_ok=True)
    for f, data in files.items():
        (runs / f).write_bytes(data)
    (folder / "inputs.sha256").write_text(manifest)
    with (folder / "before.csv").open("wb") as dst:
        subprocess.run([parent, "run", deck], cwd=runs, stdout=dst, check=True)
    with (folder / "native.log").open("wb") as dst:
        subprocess.run(
            [forest],
            cwd=runs,
            input=files[deck].replace(b".pass.dat", b".hbp"),
            stdout=dst,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert (
        "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
        in (folder / "native.log").read_text()
    ), project


with ThreadPoolExecutor(10) as pool:
    list(pool.map(run, CASES))
