"""Use the actual WEPPpy admission, native HBP reader and restart identity."""

import hashlib
import json
import multiprocessing
import sys
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from wepp_runner.forest_groundwater import Candidate
from wepp_runner.forest_recharge import HillInputs, current, publish
from wepp_runner.forest_release import digest


# Only the manual replay parallelizes decoding. The publisher still sees each
# original file in order and builds its own projections and receipt.
def connect(candidate):
    global backend
    backend = candidate.check()


def decode(item):
    hill, source = item
    data = source.read_bytes()
    return hashlib.sha256(data).digest(), backend.read_recharge_hbp_bytes(data, hill)


class Ahead:
    def __init__(self, pool, files):
        self.pool = pool
        self.files = iter(files)
        self.pending = {}
        for _ in range(12):
            self.submit()

    def submit(self):
        item = next(self.files, None)
        if item:
            self.pending[item[0]] = self.pool.submit(decode, item)

    def read_recharge_hbp_bytes(self, data, hill):
        expected, rows = self.pending.pop(hill).result()
        assert hashlib.sha256(data).digest() == expected
        self.submit()
        return rows


def publish_set(root, case, candidate, reader):
    wd = root / "network" / case
    sources = wd / "hills"
    sources.mkdir(parents=True, exist_ok=True)
    inputs = {}
    for i in range(1, 865):
        d = root / case / str(i)
        control = d / "run.toml"
        values = tomllib.loads(control.read_text())
        assert values["hillslope_id"] == i and values["years"] == 24
        roles = {
            k: (d / path).resolve(strict=True)
            for k, path in values["inputs"].items()
            if isinstance(path, str)
        }
        inputs[i] = dict(roles, run=control.resolve(strict=True))
        dest = sources / f"H{i}.hbp"
        assert (
            digest((d / "pass.hbp").resolve(strict=True))
            == (d / "ok").read_text().strip()
        )
        if not dest.exists():
            dest.hardlink_to((d / "pass.hbp").resolve())
        assert digest(dest) == digest((d / "pass.hbp").resolve(strict=True))
    launch = HillInputs.resolve(1980, 24, candidate.writer, inputs)
    cache = wd / "cache"
    if not (cache / "current").exists():
        files = [(i, sources / f"H{i}.hbp") for i in launch.hills]
        if case == "A":
            publish(cache, launch, files, reader)
        else:
            with ProcessPoolExecutor(
                max_workers=6,
                mp_context=multiprocessing.get_context("spawn"),
                initializer=connect,
                initargs=(candidate,),
            ) as pool:
                ahead = Ahead(pool, files)
                publish(cache, launch, files, ahead)
                assert not ahead.pending
    ready = current(cache, launch)
    target = wd / "output"
    if not target.exists():
        target.symlink_to(ready.relative_to(wd), target_is_directory=True)
    assert target.resolve() == ready
    print(case, digest(ready / "H.recharge.json"), flush=True)


if __name__ == "__main__":
    assert __debug__
    pins = json.loads(Path("/opt/r11/r11-runtime.json").read_bytes())["inventory"][
        "forest"
    ]
    revised = {"C", "E", "F", "Z"}.intersection(sys.argv[2:])
    if revised:
        assert set(sys.argv[2:]) <= revised
        binary = Path(sys.argv[1]) / "retry"
        pins.update(
            router=binary,
            commit=binary.with_suffix(".revision").read_text().strip(),
            sha256=binary.with_suffix(".sha").read_text().strip(),
        )
    candidate = Candidate(**dict(pins, router=Path(pins["router"])))
    reader = candidate.check()
    print("Reader and executable pair verified", flush=True)
    for case in sys.argv[2:]:
        publish_set(Path(sys.argv[1]), case, candidate, reader)
