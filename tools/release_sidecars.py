"""Generate Forest metadata beside the two final, locally executable role files."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess


def validate_pollutants(features):
    """Keep ordinary builds without the extension eligible for packaging."""
    keys = ("pollutants_supported", "pollutants_version", "pollutants_hbp_schema")
    if not any(key in features for key in keys):
        return
    if features.get("pollutants_supported") is False and not any(key in features for key in keys[1:]):
        return
    if (features.get("pollutants_supported") is not True
            or type(features.get("pollutants_version")) is not int
            or features["pollutants_version"] != 1
            or features.get("pollutants_hbp_schema") != "2.3"
            or features.get("hbp_supported") is not True
            or any(type(features.get(key)) is not int or features[key] != 2
                   for key in ("hbp_schema_major", "hbp_schema_minor"))
            or features.get("phosphorus_txt_supported") is not False):
        raise ValueError("missing or inconsistent pollutants v1 capabilities")


def validate_recharge(features):
    """Both roles come from one executable. A partial 3.0 claim is unusable."""
    keys = ("hbp_write_profiles", "hbp_read_profiles", "recharge_schemas", "default_hbp_profile")
    if not any(key in features for key in keys):
        return
    profile = dict(major=3, minor=0, producer="wepp-forest-rs/interval-recharge-v1", day_minor=0)
    schemas = {
        "hill": "wepp-forest-hillslope-runfile-v2",
        "watershed": "wepp-forest-watershed-runfile-v3",
        "channel": "wepp-forest-channel-groundwater-v2",
        "projection": "wepp-forest-hill-recharge-v1",
        "ledger": "wepp-forest-reach-groundwater-v1",
        "gauge": "wepp-forest-gauge-groundwater-v2",
        "interval": "wepp-forest-gauge-interval-v2",
        "restart": "wepp-forest-recharge-restart-v2",
    }
    for name in keys[:2]:
        entries = features.get(name)
        if not isinstance(entries, list) or not any(
            entry == profile and all(type(entry[k]) is type(v) for k, v in profile.items())
            for entry in entries
        ):
            raise ValueError(f"missing HBP 3.0 profile in {name}")
    if features.get("default_hbp_profile") != "interval_recharge":
        raise ValueError("expected interval_recharge as the new project default")
    actual = features.get("recharge_schemas")
    if (not isinstance(actual, dict) or any(actual.get(k) != v for k, v in schemas.items())
            or features.get("hbp_supported") is not True
            or any(type(features.get(k)) is not int or features[k] != 2
                   for k in ("hbp_schema_major", "hbp_schema_minor"))):
        raise ValueError("missing or inconsistent recharge schemas or legacy HBP declaration")


def validate_sediment(features, package_version):
    """Verify the complete watershed output contract without upgrading older metadata."""
    flags = ("channel_sediment_daily_supported", "hillslope_sediment_tracing_supported",
             "hillslope_sediment_event_threshold_supported")
    version = "hillslope_sediment_tracing_version"
    if package_version in ("1.3.1", "1.3.2") and not any(k in features for k in (*flags, version)):
        return
    if (any(features.get(key) is not True for key in flags)
            or type(features.get(version)) is not int or features[version] != 1):
        raise ValueError("missing or inconsistent sediment tracing v1 capabilities")


def write_pair(directory, tag, commit, branch, built_utc, *, windows=False, candidate=False,
               target=None, package_version=None, rustc=None):
    if not re.fullmatch(r"[0-9]{6}", tag):
        raise ValueError("expected a YYMMDD release tag")
    datetime.strptime(tag, "%y%m%d")
    if not re.fullmatch(r"[a-f0-9]{40}", commit) or not branch.strip():
        raise ValueError("supply a full Git commit and source branch")
    datetime.strptime(built_utc, "%Y-%m-%dT%H:%M:%SZ")
    stem = f"wepp_forest_rs_{tag}"
    notes = f"{stem}_release_notes.md"
    if not candidate and not (directory / notes).is_file():
        raise ValueError(f"missing {notes}")
    payloads = {}
    identity = None
    for role, suffix in (("watershed", ""), ("hillslope", "_hill")):
        path = directory / (stem + suffix + (".exe" if windows else ""))
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"expected a regular file for {role}: {path}")
        sidecar = path.with_name(path.name + ".json")
        if sidecar.exists():
            raise FileExistsError(sidecar)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        features = json.loads(subprocess.check_output([path.absolute(), "capabilities", "--json"]))
        if identity is not None and identity != (digest, features):
            raise ValueError("expected two copies of the same target build")
        identity = (digest, features)
        validate_pollutants(features)
        validate_recharge(features)
        validate_sediment(features, package_version)
        version = features.get("run_file_version")
        schemas = features.get("run_file_schemas")
        if (features.get("run_file_format") != "toml" or type(version) is not int
                or version < 1 or not isinstance(schemas, dict)
                or schemas.get(role) != f"wepp-forest-{role}-runfile-v{version}"):
            raise ValueError(f"missing or inconsistent {role} run-file capabilities")
        payloads[sidecar] = dict(
            schema="wepp-binary-release-metadata-v1", release_tag=tag, binary_role=role,
            binary_name=path.name, sha256=digest, source_repo="wepp-in-the-woods/wepp-forest-rs",
            source_branch=branch, source_commit=commit, built_utc=built_utc,
            features=features, validation=({"status": "candidate"} if candidate
                                           else {"release_notes": notes}),
        )
        if target:
            payloads[sidecar].update(target=target, package_version=package_version, rustc=rustc)
    created = []
    try:
        for path, payload in payloads.items():
            with path.open("x", encoding="utf-8") as stream:
                created.append(path)
                json.dump(payload, stream, indent=2, sort_keys=True)
                stream.write("\n")
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return created


def finalize_pair(directory, qualification, source, *, rehearsal):
    """Extend trusted candidate sidecars without probing a foreign executable."""
    stem = "wepp_forest_rs_" + qualification["release_tag"]
    extension = ".exe" if "windows" in qualification["target"] else ""
    features = None
    updates = []
    for role, suffix in (("watershed", ""), ("hillslope", "_hill")):
        binary = directory / (stem + suffix + extension)
        path = binary.with_name(binary.name + ".json")
        data = json.loads(path.read_bytes())
        expected = {k: qualification[k] for k in ("release_tag", "package_version", "rustc",
                                                  "target", "source_commit")}
        expected.update(binary_role=role, binary_name=binary.name, sha256=qualification["binary_sha256"],
                        source_repo="wepp-in-the-woods/wepp-forest-rs",
                        schema="wepp-binary-release-metadata-v1", validation={"status": "candidate"})
        if (any(data.get(k) != v for k, v in expected.items())
                or hashlib.sha256(binary.read_bytes()).hexdigest() != data["sha256"]
                or (features is not None and data["features"] != features)):
            raise ValueError(f"candidate mismatch for {binary.name}")
        features = data["features"]
        validate_pollutants(features)
        validate_recharge(features)
        validate_sediment(features, qualification["package_version"])
        data.update(source)
        data["validation"] = {"release_notes": stem + "_release_notes.md"}
        if rehearsal:
            data["validation"]["status"] = "rehearsal"
        updates.append((path, data))
    for path, data in updates:
        path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("tag")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--built-utc", required=True, help="YYYY-MM-DDTHH:MM:SSZ")
    parser.add_argument("--windows", action="store_true", help="use .exe file names")
    args = parser.parse_args()
    try:
        for result in write_pair(args.directory, args.tag, args.commit, args.branch,
                                 args.built_utc, windows=args.windows):
            print(result)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
