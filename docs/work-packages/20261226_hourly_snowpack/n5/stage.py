"""Prepare the fixed N5 decks and verify input lineage before running."""

import hashlib
import importlib.util
import sys
import tomllib
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PKG = HERE.parents[1]
CEDAR = PKG / "20261214_cedar_calibration"
BLACK = PKG / "20261223_blackwood_snow"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def digest(files):
    h = hashlib.sha256()
    for key, val in sorted(files.items()):
        h.update(key.encode() + b"\0" + bytes.fromhex(val))
    return h.hexdigest()


def cedar_hash(folder):
    h = hashlib.sha256()
    for glob in [
        "*.run",
        "*.sol",
        "*.slp",
        "*.cli",
        "*.man",
        "*.txt",
        "*.inp",
        "pw0.str",
        "pw0.chn",
        "pw0.imp",
    ]:
        for path in sorted(folder.glob(glob)):
            h.update(f"{sha(path)}  {path.name}\n".encode())
    return h.hexdigest()


def setup(work, B, src, C):
    assert (
        cedar_hash(src)
        == "b1cab3f55f270bbe6aaac4da0ad9a06f6887c129262fee027a3b6e00317096b2"
    )
    assert (
        sha(C / "gauge.csv")
        == "05ce01d1b6989f6b6ea267bdef3d484bf81239ecf7b37beab631f1ace5d4932b"
    )
    assert sha(C / "daily.csv") == sha(CEDAR / "frost/daily.csv")
    tmp = work / "source"
    if not tmp.exists():
        load(CEDAR / "frost/enable.py").enable(src, tmp)
    assert (
        cedar_hash(tmp)
        == "421615427617e4c2c255afd64f6427712a106373c472497d345afc2547018690"
    )
    if not (work / "base").exists():
        load(CEDAR / "run.py").stage(tmp, work / "base", 1.0, 0.12, 0.0, 1.1, 0.25)
    cedar = work / "base/runs"
    raw = {p.name: sha(p) for p in cedar.iterdir()}
    assert raw == {p.name: sha(p) for p in (C / "base0.12/runs").iterdir()}
    print("Cedar base", len(raw), digest(raw), flush=True)
    convert = load(Path("tools/convert_run.py")).render
    settings = []
    flips = []
    for basin, folder, N, threshold in [
        ("blackwood", B / "runs", 601, -1.5),
        ("cedar", cedar, 864, -2.0),
    ]:
        inputs = {}
        decks = {}
        for path in folder.iterdir():
            if path.name.endswith(".run.toml") or path.name == "width.toml":
                decks[path.name] = path.read_text()
            elif path.suffix == ".run":
                text = convert(path)
                if path.name == "pw0.run":
                    text += (
                        '\n[outputs.channel_sediment]\nbudget = "sediment_budget.csv"\n'
                    )
                else:
                    text = "distributed_hydrology = true\n" + text
                decks[path.name + ".toml"] = text
            else:
                inputs[path.name] = sha(path)
        if basin == "blackwood":
            # Recover the archived RD input digest by applying the published station RST string.
            val = (
                pd.read_csv(BLACK / "calibration/optima.csv")
                .set_index("rule")
                .loc["RST", "value_c"]
            )
            known = (
                pd.read_csv(BLACK / "watershed/runs.csv")
                .set_index("model")
                .loc["RD", "input_sha256"]
            )
            check = {
                name: hashlib.sha256(
                    text.replace(
                        "rst = -1.5", f"rain_snow_threshold_c = {val}"
                    ).encode()
                ).hexdigest()
                for name, text in decks.items()
            }
            assert digest(inputs | check) == known
        assert len(decks) == N + 1
        print(basin, "decks", len(decks), "example", decks["p1.run.toml"], flush=True)
        for name in inputs:
            if name.endswith(".cli"):
                with (folder / name).open() as file:
                    for _ in range(15):
                        next(file)
                    for line in file:
                        row = line.split()
                        if len(row) >= 9 and float(row[7]) < float(row[8]):
                            flips.append([basin, name, *row[:4], row[7], row[8]])
        print(basin, "inverted", len(flips), flips[:3], flush=True)
        for mode in ["D", "S"]:
            for case in ["legacy", "both", "phase", "pack"]:
                dest = work / basin / (mode + "-" + case) / "runs"
                dest.mkdir(parents=True, exist_ok=True)
                for name in inputs:
                    if not (dest / name).exists():
                        (dest / name).symlink_to(folder / name)
                hashes = inputs.copy()
                for name, text in decks.items():
                    if mode == "S":
                        text = text.replace("distributed_hydrology = true\n", "")
                    if case in ["both", "phase"]:
                        text = text.replace(
                            "[inputs.snow]",
                            '[inputs.snow]\nprecipitation_phase = "harder_pomeroy_hourly"\nhp_phase_temperature_offset_c = 0.0',
                        )
                    if case in ["both", "pack"]:
                        text = text.replace(
                            "ssd = 250.0",
                            'snowpack_model = "single_layer_hourly"\ncompaction_rate_multiplier = 1.0\nalbedo = 0.5',
                        )
                    parsed = tomllib.loads(text)
                    snow = parsed["inputs"]["snow"]
                    assert (
                        snow["rst"] == threshold
                        and snow["newsnw"] == 100
                        and ("ssd" in snow) == (case in ["legacy", "phase"])
                    )
                    if "hillslope_id" in parsed:
                        assert parsed["water_balance"] == "hourly"
                    (dest / name).write_text(text)
                    hashes[name] = sha(dest / name)
                settings.append(
                    {
                        "basin": basin,
                        "mode": mode,
                        "case": case,
                        "hills": N,
                        "files": len(hashes),
                        "sha256": digest(hashes),
                    }
                )
    pd.DataFrame(settings).to_csv(work / "inputs.csv", index=False)
    pd.DataFrame(
        flips, columns=["basin", "file", "day", "month", "year", "pr", "high", "low"]
    ).to_csv(work / "inversions.csv", index=False)


if __name__ == "__main__":
    setup(*[Path(a).resolve() for a in sys.argv[1:]])
