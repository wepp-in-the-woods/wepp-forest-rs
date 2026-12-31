"""Read the four archived Cedar comparisons and both private project generations."""

import csv
import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r10"))
from verify import check_model, digest, read


def files(folder):
    return {
        str(f.relative_to(folder)): digest(f) for f in folder.rglob("*") if f.is_file()
    }


def cedar(work, archive):
    table = HERE.parent / "r12/results/hills.csv.gz"
    with gzip.open(table, "rt") as stream:
        expected = {(r["model"], r["hill"]): r for r in csv.DictReader(stream)}
    with gzip.open(table.with_name("decks.csv.gz"), "rt") as stream:
        decks = {r["hill"]: r for r in csv.DictReader(stream)}
    cases = {}
    for arm in ("C", "E"):
        for hill in ("741", "822"):
            name = f"{arm}-{hill}"
            folder = work / name
            reference = archive / arm / hill
            inputs = {
                f.name: digest(f)
                for f in folder.iterdir()
                if f.suffix in (".txt", ".toml", ".man", ".slp", ".cli", ".yaml")
            }
            assert len(inputs) == 7
            assert inputs[f"p{hill}.soil.yaml"] == decks[hill][arm]
            for field in ("man", "slp", "cli"):
                assert inputs[f"p{hill}.{field}"] == decks[hill][field]
            assert all(
                digest(reference / key) == value for key, value in inputs.items()
            )
            outputs = files(folder / "output")
            assert outputs == files(reference / "output")
            assert outputs[f"H{hill}.hbp"] == expected[arm, hill]["hbp"]
            pattern = r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"
            balances = {}
            for key, days, drift, peak, bound in re.findall(
                pattern, (folder / "log").read_text()
            ):
                assert int(days) == 8766 and abs(float(peak)) <= float(bound)
                balances[key] = {
                    "drift_m3": float(drift),
                    "max_abs_m3": abs(float(peak)),
                }
            assert set(balances) == {"surface", "soil", "link", "hill", "lateral"}
            cases[name] = {"inputs": inputs, "outputs": outputs, "balances": balances}
    return cases


def rekey(record, replacements):
    """Recompute the old and new canonical cache keys from the same state."""

    def key():
        return sha256(
            json.dumps(record["values"], separators=(",", ":")).encode()
        ).hexdigest()

    assert record["sha256"] == key()
    for index, (old, new) in replacements.items():
        assert record["values"][index] == old
        record["values"][index] = new
    record["sha256"] = key()


def prove_identity(before, model, executable):
    # Predict each changed byte from the executable digest and the R11 files.
    receipts = Path("passes/H.recharge.json")
    old_pass = read(before / receipts)
    new_pass = read(model / receipts)
    hill = old_pass["hill"]["sha256"]
    receipt = old_pass["receipt"]["sha256"]
    rekey(old_pass["hill"], {6: executable})
    rekey(old_pass["receipt"], {1: (hill, old_pass["hill"]["sha256"])})
    assert old_pass == new_pass
    changed = set()
    for prefix in ("", "interchange/2020-01-01."):
        restart = prefix + "groundwater.restart.json"
        replay = prefix + "channel.replay.json"
        state = read(before / "output" / restart)
        previous = state["watershed"]["sha256"]
        rekey(
            state["watershed"],
            {1: (receipt, new_pass["receipt"]["sha256"]), 7: executable},
        )
        current = state["watershed"]["sha256"]
        original = before / "output" / replay
        updated = model / "output" / replay
        assert read(original)[1] == previous
        assert (
            original.read_bytes().replace(previous.encode(), current.encode())
            == updated.read_bytes()
        )
        rekey(
            state["restart"],
            {1: (previous, current), 6: (digest(original), digest(updated))},
        )
        assert state == read(model / "output" / restart)
        changed.update([restart, replay])
        if not prefix:
            summary = "groundwater-summary.json"
            expected = read(before / "output" / summary)
            assert expected["watershed"] == previous
            expected["watershed"] = current
            assert expected == read(model / "output" / summary)
            changed.add(summary)
    original = files(before / "output")
    actual = files(model / "output")
    assert original.keys() == actual.keys()
    assert {k for k in original if original[k] != actual[k]} == changed
    return len(actual) - len(changed)


def queued(work, pins):
    controls = read(HERE.parent / "r11/controls.json")
    projects = {}
    for choice in ("daily", "hourly"):
        (ref,) = [
            r for r in controls if r["choice"] == choice and r["source"] == "queued"
        ]
        old = read(work / "state" / f"{choice}.json")
        soil = old["report"]["ofes"][0]["soil_sha256"]
        old_pins = read(HERE.parent / "r11/inventory.json")["inventory"]
        old_id = old["runid"]
        old_root = work / "wc1/runs" / old_id[:2] / old_id / "forest-inputs"
        prior = check_model(old_root, old["report"], ref["climate"], soil, old_pins)
        assert all(ref[k] == v for k, v in prior.items())
        old_folder = old_root / old["report"]["generation"]
        before = old_folder / "model" / read(old_folder / "receipt.json")["model"]
        generations = []
        previous = None
        original = read(work / f"first-{choice}.json")
        for phase in ("first", "restored"):
            item = read(work / f"{phase}-{choice}.json")
            rid, report = item["runid"], item["report"]
            assert rid == original["runid"] != old["runid"]
            if phase == "restored":
                assert item["job"] != original["job"]
            project = work / "wc1/runs" / rid[:2] / rid
            root = project / "forest-inputs"
            manifest = read(project / "config-manifest.json")
            assert digest(project / "config.cfg") == manifest["config"]["sha256"]
            selection = manifest["selections"]
            assert selection["revision"] == item["payload"]["selections"]["revision"]
            assert selection["revision"] != old["payload"]["selections"]["revision"]
            assert selection["wepp_binary"] == pins["forest_tag"]
            assert report["series"]["center"]["schema"] == (
                2 if choice == "daily" else 3
            )
            assert report["selection"]["observed_reconstruction"] == choice
            result = check_model(root, report, ref["climate"], soil, pins)
            assert all(ref[k] == v for k, v in result.items() if k != "output")
            assert previous is None or previous == result
            previous = result
            folder = root / report["generation"]
            receipt = read(folder / "receipt.json")
            model = folder / "model" / receipt["model"]
            for group, path in (
                ("soils", folder / "soils"),
                ("passes", model / "passes"),
                ("staged", model / "runs"),
                ("outputs", model / "output"),
            ):
                for name, expected in receipt[group].items():
                    assert digest(path / name) == expected
            matched = prove_identity(
                before, model, (old_pins["forest"]["sha256"], pins["forest"]["sha256"])
            )
            generations.append(report["generation"])
        assert len(set(generations)) == 2
        projects[choice] = dict(
            byte_matched_outputs=matched,
            revision=selection["revision"],
            generations=generations,
            **result,
        )
    assert projects["daily"]["revision"] == projects["hourly"]["revision"]
    return projects


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    work, archive = map(Path, sys.argv[1:])
    pin = work / "image/r11-runtime.json"
    assert digest(pin) == digest(HERE / "inventory.json")
    images = {}
    for phase in ("first", "rollback", "restored"):
        manifest = HERE.parent / "r11/inventory.json" if phase == "rollback" else pin
        runtime = read(
            HERE.parent / "r11/first-engine.json"
            if phase == "rollback"
            else HERE / "runtime.json"
        )
        images[phase] = (work / f"{phase}-engine.image").read_text().strip()
        for role in ("engine", "web", "worker", "browse"):
            assert read(work / f"{phase}-{role}.json") == runtime
            assert (work / f"{phase}-{role}.image").read_text().strip() == images[phase]
            assert read(work / f"{phase}-{role}.json")["inventory"] == digest(manifest)
        log = (work / f"{phase}-access.log").read_text().splitlines()
        active = "daily.json" if phase == "rollback" else "refresh-daily.json"
        revision = read(work / "state" / active)["payload"]["selections"]["revision"]
        tag = read(manifest)["inventory"]["forest_tag"]
        assert f"verified {tag} {revision}" in log
        for mode in ("daily", "hourly"):
            for prefix in ("", "refresh-"):
                code = 200 if (phase == "rollback") == (prefix == "") else 400
                assert f"{prefix}{mode} {code} receipt verified, Browse 200/403" in log
    assert images["first"] == images["restored"] != images["rollback"]
    print(
        json.dumps(
            {
                "cedar": cedar(work, archive),
                "projects": queued(work, read(pin)["inventory"]),
            },
            indent=2,
            sort_keys=True,
        )
    )
