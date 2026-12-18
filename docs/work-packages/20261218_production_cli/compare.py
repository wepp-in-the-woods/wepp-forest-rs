"""Run from the repository root with parent and candidate release binaries."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, "docs/work-packages/20261218_hydrograph_routing")
from replay import stage

LEGACY = ("WEPP_WQ_CONFIG WEPP_WQ_BUDGET_FILE WEPP_WQ_LAYER_FILE WEPP_WQ_CARBON_FILE "
          "WEPP_WQ_SURFACE_FILE WEPP_MC_TRACE WEPP_CHANNEL_FROST_TRACE "
          "WEPP_CHANNEL_SEDIMENT_TRACE WEPP_CHANNEL_RECESSION_TRACE TMPDIR").split()
CLEAN = {k: v for k, v in os.environ.items() if k not in LEGACY}
POISON = dict(CLEAN, **{k: "/missing/invalid" for k in LEGACY})


def compare(a, b):
    def products(folder):
        return {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}
    files = products(a)
    assert files and files == products(b), files ^ products(b)
    for path in sorted(files):
        assert (a / path).read_bytes() == (b / path).read_bytes(), (a, b, path)
    print(len(files), "identical files", flush=True)


def lake(root, binary, current, mode):
    folder = stage(root, "edge" if mode == "auto" else "ordinary")
    hill = folder / "p1.run.toml"
    ws = folder / "pw0.run.toml"
    out = folder / "output"
    text = ws.read_text()
    layout, options = [], []
    if mode in ("daily", "src3"):
        text = text.split("[outputs.channel_sediment]")[0]
        text = text.split("[inputs.channel_sediment]")[0] + "[[inputs.hillslopes_block]]" + text.split(
            "[[inputs.hillslopes_block]]")[1]
    if mode == "src3":
        if current:
            hill.write_text(hill.read_text() + '\npass_layout = "forest_sources"\n')
            text = text.replace("[inputs]", '[inputs]\npass_layout = "forest_sources"')
            text += '\n[routing]\nsource_sampling = "interval_average"\n'
        else:
            layout = ["--forest-sources"]
            options = ["--interval-average"]
    elif mode != "auto":
        if current:
            text += f'\n[routing]\nsediment_mode = "{mode}"\n'
        else:
            options = ["--sediment", mode]
    ws.write_text(text)
    def run(*args):
        result = subprocess.run([binary, *args], cwd=root, env=POISON if current else CLEAN,
                                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.stdout, result.stderr
    if mode == "auto":
        plain, _ = run("run", hill)
        traced, diagnostics = run("run", hill, "--trace", "1", "1")
        assert plain == traced and diagnostics
    run("hillslopes", out, *layout, hill)
    boundary, _ = run("pass-boundary", ws, *layout)
    (out / "boundary.csv").write_bytes(boundary)
    _, trace = run("watershed", ws, out, "--threads", "8" if current else "1", *layout, *options)
    (out / "stderr.txt").write_bytes(trace)
    return out


def indian(root, binary, current):
    subprocess.run([sys.executable, "-B", "tools/stage_hillslope.py", "wq/indian/p2.run", root], check=True)
    deck = root / "runs/p2.run"
    subprocess.run([sys.executable, "-B", "tools/convert_run.py", deck], check=True)
    deck = deck.with_suffix(".run.toml")
    out = root / "reports"
    out.mkdir()
    env = dict(CLEAN, WEPP_WQ_CONFIG=str(root / "runs/p2.wq"),
               WEPP_WQ_BUDGET_FILE=str(out / "ledger.csv"), WEPP_WQ_LAYER_FILE=str(out / "layers.csv"))
    if current:
        env = POISON
        with deck.open("a") as stream:
            stream.write('\n[water_quality]\nconfig="p2.wq"\nbudget="../reports/ledger.csv"\n'
                         'layers="../reports/layers.csv"\n')
    with (out / "daily.csv").open("wb") as daily:
        subprocess.run([binary, "run", deck], env=env, cwd=root, stdout=daily, check=True)
    return out


if __name__ == "__main__":
    parent, candidate = (Path(arg).resolve() for arg in sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        for case in ("auto", "daily", "runoff", "hourly", "src3"):
            print(case, flush=True)
            base = Path(tmp) / case
            compare(lake(base / "old", parent, False, case), lake(base / "new", candidate, True, case))
        print("Indian Head", flush=True)
        compare(indian(Path(tmp) / "old", parent, False), indian(Path(tmp) / "new", candidate, True))
