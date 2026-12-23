"""Verify the 3015 input files per run, all passes and the archived routes."""

import re
import tempfile
from collections import Counter

import pandas as pd
from common import SPRING, Path, cal, digest, lat, run, save, sys, work

# The shared module adds the archived study directories to sys.path.
# isort: split
from audit import trial_outlet
from ratios import edit


def inputs(m):
    base = cal / "final" / ("p120_t15" if m == "P25" else "p100_t0") / "runs"
    source = run(m) / "runs"
    names = sorted(f.name for f in base.iterdir())
    assert len(names) == 3015 and names == sorted(f.name for f in source.iterdir())
    counts = Counter()
    changed = 0
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "expected.sol"
        for name in names:
            a, b = base / name, source / name
            if re.fullmatch(r"p[0-9]+\.sol", name):
                counts.update(edit(a, out, 25 if m.endswith("25") else 10))
                assert out.read_bytes() == b.read_bytes(), (m, name)
                changed += a.read_bytes() != b.read_bytes()
            elif name.endswith(".run.toml") and m.startswith("S"):
                assert (
                    a.read_bytes() == b"distributed_hydrology = true\n" + b.read_bytes()
                )
            else:
                assert a.read_bytes() == b.read_bytes(), (m, name)
    assert counts == {1.0: 3085, 10.0: 6901}
    assert changed == (597 if m.endswith("25") else 0)
    assert (run(m) / "model.sha256").read_text().strip() == digest(
        run(m).parent / "model"
    )
    print(
        m,
        "inputs",
        len(names),
        "soil files changed",
        changed,
        "horizons",
        counts,
        flush=True,
    )
    return changed


def verify_passes(m):
    root = run(m)
    rec = pd.read_csv(root / "passes.csv").sort_values("hill")
    assert list(rec.hill) == list(range(1, 602))
    soils = []
    for r in rec.itertuples():
        assert r.deck_sha256 == digest(root / f"runs/p{r.hill}.run.toml")
        assert r.hbp_sha256 == digest(root / f"output/H{r.hill}.hbp")
        soils.append(digest(root / f"runs/p{r.hill}.sol"))
    rec["soil_sha256"] = soils
    rec["model"] = m
    save(rec, "passes-" + m)


def route(m, n):
    root = run(m)
    assert "Exit status: 0" in (root / "route.log").read_text()
    folder = work / "verified" / m
    (folder / "full").mkdir(exist_ok=True, parents=True)
    for k in ("model", root.name):
        link = folder / "full" / k
        source = root.parent / k
        if not link.exists():
            link.symlink_to(source)
        assert link.resolve() == source.resolve()
    report = trial_outlet(folder, root.name)
    if m not in ("C10", "C25", "P25"):
        src = lat if m.endswith("25") else SPRING
        key = ({"S25": "K25", "D25": "D25"}).get(m, root.name)
        ref = pd.read_csv(src / "runs.csv").set_index("mode").loc[key]
        assert ref.model_sha256 == report["model_sha256"]
        assert ref.outlet_sha256 == report["outlet_sha256"]
    report.update(mode=m, changed_soils=n)
    print(m, report, flush=True)
    save(pd.DataFrame([report]), "audit-" + m)


if __name__ == "__main__":
    for m in sys.argv[3:]:
        n = inputs(m)
        verify_passes(m)
        route(m, n)
