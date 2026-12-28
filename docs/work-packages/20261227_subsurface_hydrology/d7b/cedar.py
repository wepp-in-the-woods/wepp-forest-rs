"""Prepare Cedar D6 soils from the N5 project and the retained SSURGO horizons."""

import re
from pathlib import Path

import cases
import pandas as pd

N5 = cases.ARCHIVE.parents[1] / "cedar/D-both"
PANEL = cases.PANEL.parents[2] / "cedar/D-room/runs"
SURVEY = Path("/wc1/runs/wa/warming-championship/soils")


def prepare(home, mapped):
    assert (
        cases.digest(N5 / "runs")
        == "59b152bdb147a10739d879d929d521fa6a27920bab6e085b7cadf8c9428e5b98"
    )
    cases.SOIL = SURVEY
    runs = home / "runs"
    runs.mkdir(parents=True)
    (home / "output").mkdir()
    records = []
    for p in sorted((N5 / "runs").iterdir()):
        dst = runs / p.name
        m = re.fullmatch(r"p(\d+)\.sol", p.name)
        if m:
            s = p.read_text()
            # The Cedar deck already enables the restrictive layer.
            s, n = re.subn(r"(Any comments:\n\d+) 1\n", r"\1 0\n", s)
            assert n == 1
            data, keys = cases.restore(s, 10)
            k = float(re.search(r"map_value=([^,]+),", s)[1]) / 4
            old = re.findall(r"^1 10000\.0 ([\d.e-]+)$", data, re.MULTILINE)
            assert len(old) == len(keys) and all(float(v) == k for v in old), (
                p,
                old,
                k,
            )
            if not mapped:
                data = re.sub(
                    r"^1 10000\.0 [\d.e-]+$", "1 10000.0 0.1", data, flags=re.MULTILINE
                )
            dst.write_text(data)
            for j, key in enumerate(keys, 1):
                records.append([int(m[1]), j, key, k, *cases.source(key)[1:]])
        elif p.name == "pmetpara.txt":
            assert p.read_text().count(",1.1,") == 5
            dst.write_text(p.read_text().replace(",1.1,", ",0.8,"))
        else:
            dst.symlink_to(p)
    df = pd.DataFrame(
        records,
        columns=["hill", "ofe", "key", "map_mm_h", "depth_mm", "chkey", "sha256"],
    )
    assert len(df) == 1904 and df.hill.nunique() == 864 and df.key.nunique() == 9
    for key in df.key.unique():
        assert "#     type: -\n#     ksat: -" in (SURVEY / f"{key}.sol").read_text()
    df.sort_values(["hill", "ofe"]).to_csv(home / "manifest.csv", index=False)
    if mapped:
        for p in PANEL.iterdir():
            assert p.read_bytes() == (runs / p.name).read_bytes(), p
    return N5
