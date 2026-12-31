"""Identify a running role, including both packaged and mounted files."""

import hashlib
import json
import os
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify():
    root = Path("/workdir/wepppy")
    scope = "r11" if Path("/opt/r11").exists() else "r10"
    installed = Path("/opt") / scope
    pin = installed / (scope + "-runtime.json")
    if scope == "r11":
        assert (root / "wepppy/forest_r11.json").read_bytes() == pin.read_bytes()
    data = json.loads(pin.read_bytes())
    pins = data["inventory"]
    router = Path(pins["forest"]["router"])
    writer = router.with_name("forest_hill")
    gen = Path(pins["generator"])
    expected = {
        router: pins["forest"]["sha256"],
        writer: pins["forest"]["sha256"],
        gen: pins["generator_sha"],
        gen.with_suffix(".json"): pins["generator_metadata"],
        router.with_suffix(".json"): pins["watershed_metadata"],
        writer.with_suffix(".json"): pins["hill_metadata"],
        installed / "soil-data-access": data["soil_data_access"]["sha256"],
        Path("/opt/catalog/manifest.json"): data["soil_data_access"][
            "catalog_manifest_sha256"
        ],
        root / "wepppy/wepp/management/data/disturbed-oss-v1.json": pins["mapping_sha"],
    }
    for prefix in ["/opt/vendor", "/workdir"]:
        pkg = Path(prefix) / "wepppyo3/release/linux/py312/wepppyo3"
        expected[pkg / "forest_soils.so"] = pins["builder_sha"]
        expected[pkg / "wepp_interchange/wepp_interchange_rust.so"] = pins["forest"][
            "reader_sha256"
        ]
    for path, want in expected.items():
        if digest(path) != want:
            raise ValueError(str(path))
    from wepppyo3 import forest_soils

    assert digest(forest_soils.__file__) == pins["builder_sha"]
    names = [
        "wepppy/nodb/core/forest_inputs.py",
        "wepppy/nodb/config_builder/disturbed_oss.py",
        "wepppy/nodb/config_builder/disturbed-oss.cfg",
        "wepppy/forest_inventory.py",
        "wepppy/weppcloud/templates/config_builder.htm",
    ]
    if scope == "r11":
        names.extend(
            ["wepppy/soils/forest_rs/coverage.py", "wepppy/forest_qualification.py"]
        )
    print(
        json.dumps(
            {
                "scope": scope,
                "uid": os.getuid(),
                "gid": os.getgid(),
                "groups": os.getgroups(),
                "inventory": digest(pin),
                "effective": {str(k): v for k, v in expected.items()},
                "app": {k: digest(root / k) for k in names},
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    verify()
