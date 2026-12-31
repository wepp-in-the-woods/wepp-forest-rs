"""Migration and packaged CLI tests. Run after cargo build --release --locked."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from convert_run import render, stage_control
from release_sidecars import validate_pollutants, validate_recharge, validate_sediment, write_pair

ROOT = Path(__file__).resolve().parents[1]
BINARY = Path(os.environ.get("WEPP_FOREST_TEST_BIN", ROOT / "target/release/wepp-forest-rs"))


class RunFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def test_hill_migration(self):
        runs = self.work / "runs"
        shutil.copytree(ROOT / "examples/delicate-game", runs)
        path = runs / "p1.run"
        self.assertEqual(render(path), (runs / "p1.run.toml").read_text())
        before = path.read_bytes()
        (runs / "wepp_ui.txt").unlink()
        daily = stage_control(path)
        settings = tomllib.loads(daily.read_text())
        self.assertEqual(settings["water_balance"], "daily")
        self.assertFalse(settings["distributed_hydrology"])
        self.assertEqual(settings["inputs"]["snow"]["precipitation_phase"], "legacy_rst")
        self.assertEqual(tomllib.loads(daily.read_text())["inputs"]["hourly_temperature"], "legacy_hrtmp")
        self.assertNotIn("hourly_temperature", tomllib.loads(render(path))["inputs"])
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(stage_control(path), daily)
        for kind in range(1, 7):
            fields = [["fixed"], ["depletion"], ["depletion", "fixed"]][(kind-1) % 3]
            irrigation = "\n".join([str(kind), *fields])
            path.write_text(before.decode().replace("0\n3\n0", irrigation + "\n3\n0"))
            settings = tomllib.loads(render(path))["inputs"]["irrigation"]
            self.assertEqual(settings.pop("system"), "furrow" if kind > 3 else "sprinkler")
            self.assertEqual(settings, {key: key for key in fields})

    def test_chemistry_is_owned_by_the_deck(self):
        subprocess.run(["python3", ROOT / "tools/stage_hillslope.py", "wq/indian/p2.run",
                        self.work / "indian"], check=True)
        runs = self.work / "indian/runs"
        legacy = self.work / "ignored.csv"
        env = dict(os.environ, WEPP_WQ_CONFIG="invalid", WEPP_WQ_BUDGET_FILE=str(legacy),
                   WEPP_WQ_LAYER_FILE="invalid", WEPP_WQ_CARBON_FILE="invalid",
                   WEPP_WQ_SURFACE_FILE="invalid")
        plain = stage_control(runs / "p2.run")
        clean = {k: v for k, v in env.items() if not k.startswith("WEPP_WQ_")}
        def daily(control, settings):
            return subprocess.check_output([BINARY, "run", control], cwd=self.work, env=settings)
        self.assertEqual(daily(plain, env), daily(plain, clean))
        budget = runs / "p2.wq.csv"
        self.assertFalse(budget.exists())
        control = stage_control(runs / "p2.run", water_quality=dict(config="p2.wq", layers="../layers.csv"))
        self.assertEqual(len(daily(control, env).splitlines()), 366)
        self.assertEqual(len(budget.read_bytes().splitlines()), 731)
        self.assertEqual(len((runs.parent / "layers.csv").read_bytes().splitlines()), 7301)
        self.assertFalse(legacy.exists())
        before = budget.read_bytes()
        repeat = subprocess.run([BINARY, "run", control], cwd=self.work, capture_output=True)
        self.assertNotEqual(repeat.returncode, 0)
        self.assertEqual(budget.read_bytes(), before)

    def test_network_migration(self):
        source = self.work / "pw0.run"
        source.write_text("M\nYes\n1\n2\n../output/pass_pw0.txt\n1\nM\nY\n../output/H1.pass.dat\n"
                          "w.str\nw.chn\nw.imp\nc.man\nw.slp\np1.cli\nc.sol\n0\n1\n")
        params = self.work / "channel_sediment.txt"
        params.write_text("settling_factor=.2\nremobilization_share=0.5 # half\n")
        config = tomllib.loads(render(source, reports=True))
        inputs = config["inputs"]
        self.assertEqual(inputs["snow"], {"precipitation_phase": "legacy_rst"})
        self.assertNotIn("distributed_hydrology", config)
        self.assertEqual(inputs["hillslopes_block"], [
            {"hillslope_id": 1, "pass_file": "../output/H1.hbp"}])
        self.assertEqual(inputs["channel_sediment"],
                         {"settling_factor": .2, "remobilization_share": .5})
        self.assertEqual(set(config["outputs"]["channel_sediment"]), {"budget", "steps", "storage"})
        params.write_text("settling_factor=1\n")
        with self.assertRaises(ValueError):
            render(source)

    def test_pollutant_declaration_must_be_complete(self):
        validate_pollutants({})
        validate_pollutants({"pollutants_supported": False})
        features = json.loads(subprocess.check_output([BINARY, "capabilities", "--json"]))
        for key in ("pollutants_supported", "pollutants_version", "pollutants_hbp_schema",
                    "phosphorus_txt_supported", "hbp_supported"):
            with self.subTest(missing=key), self.assertRaisesRegex(ValueError, "pollutants"):
                validate_pollutants({k: v for k, v in features.items() if k != key})
        for patch in ({"pollutants_version": True}, {"pollutants_version": 2},
                      {"phosphorus_txt_supported": True}, {"pollutants_hbp_schema": "2.1"},
                      {"pollutants_supported": 1}, {"hbp_schema_minor": 3},
                      {"hbp_schema_major": 1}, {"hbp_schema_minor": 2.0}):
            with self.subTest(patch=patch), self.assertRaisesRegex(ValueError, "pollutants"):
                validate_pollutants(features | patch)

    def test_recharge_sidecars(self):
        validate_recharge({})
        ids = json.loads((ROOT / "docs/work-packages/20261228_groundwater/gw7a/ids.json").read_bytes())
        profile = dict(major=3, minor=0, producer="wepp-forest-rs/interval-recharge-v1", day_minor=0)
        valid = dict(default_hbp_profile="interval_recharge", hbp_read_profiles=[profile], hbp_write_profiles=[profile],
                     recharge_schemas=ids, hbp_supported=True, hbp_schema_major=2, hbp_schema_minor=2)
        validate_recharge(valid)
        for patch in (dict(default_hbp_profile="standard"), dict(hbp_schema_major=3), dict(hbp_write_profiles=[]),
                      dict(hbp_read_profiles=[dict(profile, day_minor=False)]),
                      dict(recharge_schemas=ids | {"interval": "old"})):
            with self.assertRaises(ValueError):
                validate_recharge(valid | patch)

    def test_sediment_capabilities(self):
        features = json.loads(subprocess.check_output([BINARY, "capabilities", "--json"]))
        for old in ("1.3.1", "1.3.2"):
            validate_sediment({}, old)
        with self.assertRaisesRegex(ValueError, "sediment"):
            validate_sediment({}, "1.3.3")
        for key in ("channel_sediment_daily_supported", "hillslope_sediment_tracing_supported",
                    "hillslope_sediment_event_threshold_supported", "hillslope_sediment_tracing_version"):
            with self.subTest(missing=key), self.assertRaisesRegex(ValueError, "sediment"):
                validate_sediment({k: v for k, v in features.items() if k != key}, "1.3.3")
            invalid = (True, 1.0, 2) if key.endswith("_version") else (False, 1, "true")
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "sediment"):
                    validate_sediment(features | {key: value}, "1.3.3")

    def test_release_pair_and_packaged_storm(self):
        name = "wepp_forest_rs_261215"
        (self.work / (name + "_release_notes.md")).write_text("Test fixture")
        watershed, hill = [self.work / (name + suffix) for suffix in ("", "_hill")]
        for target in (watershed, hill):
            shutil.copy2(BINARY, target)
        args = (self.work, "261215", "1"*40, "fixture", "2026-12-15T12:00:00Z")
        sidecars = write_pair(*args)
        with self.assertRaises(FileExistsError):
            write_pair(*args)
        for path, role in zip(sidecars, ("watershed", "hillslope"), strict=True):
            data = json.loads(path.read_text())
            artifact = self.work / data["binary_name"]
            self.assertEqual(path.name, artifact.name + ".json")
            self.assertEqual(data["sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
            self.assertEqual(data["binary_role"], role)
            self.assertEqual(data["schema"], "wepp-binary-release-metadata-v1")
            features = data["features"]
            self.assertEqual(features, json.loads(subprocess.check_output([artifact, "capabilities", "--json"])))
            self.assertIs(features["channel_sediment_daily_supported"], True)
            self.assertIs(features["hillslope_sediment_tracing_supported"], True)
            self.assertIs(features["hillslope_sediment_event_threshold_supported"], True)
            self.assertIs(type(features["hillslope_sediment_tracing_version"]), int)
            self.assertEqual(features["hillslope_sediment_tracing_version"], 1)
            self.assertIs(features["pollutants_supported"], True)
            self.assertIs(features["phosphorus_txt_supported"], False)
            self.assertIs(type(features["pollutants_version"]), int)
            self.assertEqual(features["pollutants_version"], 1)
            self.assertEqual(features["pollutants_hbp_schema"], "2.3")
            self.assertIs(type(features["run_file_version"]), int)
            self.assertEqual(features["run_file_version"], 1)
            self.assertEqual(features["run_file_format"], "toml")
            self.assertEqual(features["run_file_schemas"][role], f"wepp-forest-{role}-runfile-v1")
        for folder in ("examples/run-files", "examples/delicate-game", "tests/fixtures/channel-runon"):
            shutil.copytree(ROOT / folder, self.work / folder,
                            ignore=shutil.ignore_patterns("output"))
        deck = self.work / "examples/run-files"
        output = deck / "output"
        subprocess.run([hill, "hillslopes", output, deck / "p1.run.toml"], check=True)
        subprocess.run([watershed, "watershed", deck / "pw0.run.toml", output], check=True)
        self.assertTrue((output / "H1.hbp").is_file())
        tables = {p.name for p in (output / "interchange").glob("*.parquet")}
        self.assertIn("sediment.channel.daily.parquet", tables)
        self.assertNotIn("sediment_delivery.hill.parquet", tables)
        self.assertEqual(len(tables), 22)
        for name in ["H.peak.parquet", "H.wat.annual.parquet", "H.reporting.json"]:
            self.assertTrue((output / "interchange" / name).is_file())
        self.assertEqual(len(list(output.glob("*.csv"))), 3)
