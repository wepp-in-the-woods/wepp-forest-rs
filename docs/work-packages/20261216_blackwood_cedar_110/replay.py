"""Replay one case from the two staged decks. Use a fresh workspace per experiment."""

import hashlib
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from convert_run import render

# Percentage of the archived precipitation, scope, rain–snow threshold in °C.
rain = {
    "ref": (115, False, 0),
    **{f"u{p}": (p, False, 0) for p in [100, 105, 110, 120]},
    **{f"cold{p}": (p, True, 0) for p in [110, 115, 120]},
    **{f"t{t}p{p}": (p, False, -t) for p in [110, 115] for t in [1, 2]},
    **{f"t05p{p}": (p, False, -0.5) for p in [110, 115]},
    "t1p120": (120, False, -1),
    "t15p115": (115, False, -1.5),
    "t15p120": (120, False, -1.5),
}
# Settling exposure, remobilization share, channel K multiplier.
storage = {
    "s01": (0.01, 0.5, 1),
    "s1": (1.0, 0.5, 1),
    "r01": (0.1, 0.1, 1),
    "r1": (0.1, 1.0, 1),
    "sr": (1.0, 0.1, 1),
    "k25": (0.1, 0.5, 0.25),
}
rock = {"rock1250": 0.125, "rock625": 0.0625}
crop = {"kcb1": 1.0, "kcb105": 1.05}
hashes = {
    "old": "d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6",
    "new": "7061a47f07a0e31bbd78bf25c9221d40e6e1d73dc900aa96d20a983d9644a7db",
}


def inputs_hash(folder):
    digest = hashlib.sha256()
    for p in sorted(folder.iterdir()):
        digest.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    return digest.hexdigest()


def stage(p, q, site, mode):
    if site == "black":
        pct, cold, t = rain.get(mode, rain["ref"])
        if p.suffix == ".cli" and pct != 100:
            rows = p.read_text().splitlines(keepends=True)
            assert rows[13].split()[8] == "tmin"
            assert rows[15].split()[:3] == ["1", "1", "1980"] and rows[4763].split()[
                :3
            ] == ["31", "12", "1992"]
            for j in range(15, 4764):
                r = rows[j].split()
                if float(r[3]) == 0:
                    continue
                scale = 100 if cold and float(r[8]) > 0 else pct
                r[3] = f"{float(r[3]) * scale / 100:.6f}"
                rows[j] = " ".join(r) + "\n"
            return q.write_text("".join(rows))
        if t and p.name == "snow.txt":
            assert p.read_text().startswith("0.0")
            return q.write_text(p.read_text().replace("0.0", str(float(t)), 1))
        if mode == "k25" and p.name in ("pw0.sol", "pw0.chn"):
            data = p.read_text()
            assert data.count("1e-06 19.0") == 306
            return q.write_text(
                data.replace("1e-06 19.0", f"{storage[mode][2] * 1e-6:.12g} 19.0")
            )
    elif mode in rock and re.fullmatch(r"p[0-9]+\.sol", p.name):

        def adjust(m):
            return m[1] + str(float(m[2]) * rock[mode] / 0.25)

        text, n = re.subn(r"(?m)^(\s*1\s+10000\.0\s+)(\S+)", adjust, p.read_text())
        assert n > 0, p
        return q.write_text(text)
    elif mode in crop and p.name == "pmetpara.txt":
        text = p.read_text()
        assert text.count(",1.1,") == 5
        return q.write_text(text.replace(",1.1,", f",{crop[mode]},"))
    q.symlink_to(p.resolve())


def run(work, site, case, jobs):
    version, mode = case.split("-")
    assert site in ("black", "cedar")
    options = set(rain) | set(storage) if site == "black" else set(crop) | set(rock)
    assert mode in options | {"ref", "bridge"} and (version == "new" or mode == "ref")
    exe = work / version
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == hashes[version]
    base = work / ("forest" if site == "black" else "cedar") / "runs"
    root = work / "runs" / site / case
    runs = root / "runs"
    runs.mkdir(parents=True)
    out = root / "output"
    reuse = mode == "bridge" or mode in storage
    if reuse:
        source = root.parent / ("old-ref" if mode == "bridge" else "new-ref") / "output"
        assert len(list(source.glob("H*.hbp"))) == (586 if site == "black" else 864)
        out.symlink_to(source)
    else:
        out.mkdir()
    for p in base.iterdir():
        if p.suffix not in [".err", ".toml"] and p.name != "channel_sediment.txt":
            stage(p, runs / p.name, site, mode)
    extra = ["--forest-sources"] if site == "cedar" else []
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    env["TMPDIR"] = str(root)

    def launch(args, stdout, file):
        with file.open("w") as log:
            subprocess.run(
                [exe, *args], cwd=runs, env=env, stderr=log, stdout=stdout, check=True
            )

    def hill(i):
        deck = runs / f"p{i}.run.toml"
        deck.write_text(render(runs / f"p{i}.run"))
        target = out / f"H{i}.hbp"
        with target.with_suffix(".temp").open("wb") as stream:
            launch(["write-pass", deck, str(i), *extra], stream, root / f"{i}.log")
        target.with_suffix(".temp").rename(target)

    if not reuse:
        with ThreadPoolExecutor(jobs) as pool:
            list(pool.map(hill, range(1, 865 if site == "cedar" else 587)))
    deck = runs / "pw0.run.toml"
    text = render(runs / "pw0.run", text_output=True)
    if site == "black":
        d, r, _ = storage.get(mode, (0.1, 0.5, 1))
        text += f"\n[inputs.channel_sediment]\nsettling_factor = {d}\nremobilization_share = {r}\n"
    deck.write_text(text)
    threads = "4" if reuse else "8"
    launch(
        ["watershed", deck, root / "routed", "--threads", threads, *extra],
        subprocess.DEVNULL,
        root / "route.log",
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], int(sys.argv[4]))
