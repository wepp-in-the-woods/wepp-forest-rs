"""Replay archived soils and uniform horizontal/vertical conductivity ratios."""

import csv
import hashlib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261214_daily_water_closure"))
from closure import save
from study import PANEL, ROOT, execute

MODELS = ("old", "forest", "rs")
RATIOS = ("archive", "0.5", "1", "2", "5", "10", "25")
PROFILES = {
    110: [10, 10, 10, 1],
    1514: [25],
    748: [10, 10, 10, 1, 1, 1],
    509: [1] * 3,
    1414: [1] * 3,
    1495: [10, 10, 1, 1, 1],
    1500: [10, 10, 10, 1, 1],
    1600: [10] * 9,
}


# Target just one road OFE or reverse the two depth groups on Dayton.
PATTERNS = {
    1600: {
        f"ofe{k + 1}": [10 if j // 3 == k else 1 for j in range(9)] for k in range(3)
    },
    748: {"deep": [1, 1, 1, 10, 10, 10]},
}


def ratios(i, mode):
    if mode == "hourly":
        return (*RATIOS, *PATTERNS.get(i, {}))
    return RATIOS


def profile(i, ratio):
    if ratio == "archive":
        return PROFILES[i]
    if ratio in PATTERNS.get(i, {}):
        return PATTERNS[i][ratio]
    return [float(ratio)] * len(PROFILES[i])


def cases():
    with (ROOT / "inventory.csv").open() as src:
        inventory = dict(enumerate(csv.DictReader(src), 1))
    for i in PANEL:
        row = inventory[i]
        yield i, row, row["balance"]
        if i in (748, 1500, 1514):
            yield i, row, ("daily" if row["balance"] == "hourly" else "hourly")


def models(i, mode):
    # Isolate the historical donor fix on three wet hourly profiles.
    if mode == "hourly" and i in (748, 1414, 1500):
        return (*MODELS, "parent", "donor")
    return MODELS


def edit(soil, i, ratio):
    lines = soil.read_bytes().splitlines(keepends=True)
    legacy = i == 1514
    assert lines[0].strip() in ([b"2006.2"] if legacy else [b"7778", b"9002", b"9003"])
    target = profile(i, ratio)
    before = []
    for j, line in enumerate(lines):
        fields = list(re.finditer(rb"\S+", line.split(b"#")[0]))
        if (
            len(fields) not in ((3,) if legacy else (11, 18))
            or not fields[0][0][:1].isdigit()
        ):
            continue
        token = fields[1 if legacy else 3]
        before.append(float(token[0]))
        if ratio != "archive":
            lines[j] = (
                line[: token.start()]
                + str(float(target[len(before) - 1])).encode()
                + line[token.end() :]
            )
    if before != PROFILES[i]:
        raise ValueError((i, before))
    soil.write_bytes(b"".join(lines))


def run(task):
    work, i, row, mode, ratio, name = task
    folder = work / str(i) / mode / ratio / name
    binary = work / name / "src/wepp_hill"
    if name == "old":
        binary = work / "release/wepp_260430"
    if name == "rs":
        binary = HERE.parents[2] / "target/release/wepp-forest-rs"

    def prepare(deck):
        (soil,) = deck.parent.glob("*.sol")
        edit(soil, i, ratio)
        ui = deck.parent / "wepp_ui.txt"
        assert ui.exists() == (row["balance"] == "hourly")
        if mode != row["balance"]:
            if ui.exists():
                assert not ui.read_bytes()
                ui.unlink()
            else:
                ui.touch()
        if name != "rs" and ".hbp" in deck.read_text():
            deck.write_text(deck.read_text().replace(".hbp", ".pass.dat"))

    status = execute(folder, row, binary, "", name != "rs", prepare)
    if status != "ok":
        raise ValueError((folder, status))
    if name == "rs":
        control = Path(row["run"]).name
        subprocess.run(
            [binary, "hillslopes", folder / "out", control[1:-4], control],
            cwd=folder / "runs",
            check=True,
            env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")},
        )
    (soil,) = (folder / "runs").glob("*.sol")
    return hashlib.sha256(soil.read_bytes()).hexdigest()


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    inputs = []

    def names(case):
        base = models(case[1], case[3])
        return (*base, *("trace/" + m for m in base if m != "rs"))

    experiments = [
        (work, i, row, mode, ratio)
        for i, row, mode in cases()
        for ratio in ratios(i, mode)
    ]
    with ThreadPoolExecutor(10) as pool:
        result = pool.map(
            run, [(*case, name) for case in experiments for name in names(case)]
        )
        for case in experiments:
            _, i, row, mode, ratio = case
            (digest,) = {next(result) for _ in names(case)}
            print(i, mode, ratio, flush=True)
            inputs.append(
                {
                    "id": i,
                    "mode": mode,
                    "ratio": ratio,
                    "soil": row["soil"],
                    "ksflag": row["ksflag"],
                    "ratios": " ".join(map(str, profile(i, ratio))),
                    "soil_sha256": digest,
                }
            )
    save(work, "inputs.csv", inputs)
