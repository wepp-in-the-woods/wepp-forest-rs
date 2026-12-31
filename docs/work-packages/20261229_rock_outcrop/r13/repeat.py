"""Reproduce the revised sentinel runs with the unmodified installed binary."""

import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor

from histories import run, sha, x


def replicate(h):
    original = x / "C" / str(h)
    dest = x / "repeat" / str(h)
    if not dest.exists():
        dest.mkdir(parents=True)
        control = original / "run.toml"
        for name in tomllib.loads(control.read_text())["inputs"].values():
            if isinstance(name, str):
                (dest / name).symlink_to(original / name)
        (dest / "run.toml").write_bytes(control.read_bytes())
    if run(("repeat", h)):
        raise RuntimeError(h)
    if "verify" in sys.argv:

        def outputs(path):
            return {
                str(p.relative_to(path)): sha(p)
                for p in (path / "output").rglob("*")
                if p.is_file()
            }

        clean = outputs(dest)
        assert clean and clean == outputs(original), h
        print(h, len(clean), sha(dest / "pass.hbp"))


with ThreadPoolExecutor(2) as pool:
    list(pool.map(replicate, [549, 581, 381, 591, 333]))
