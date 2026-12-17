"""Exercise the small public storm and the Blackwood common source layout."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from basins import HASHES, checksum, execute


def study(src, binary, network, root, site):
    for name, sha in HASHES.items():
        assert checksum(binary / name) == sha
    root.mkdir(parents=True)
    small = site == "grand"
    base = root / "source"
    if small:
        base.mkdir()
        for folder, names in [
            (
                src / "examples/delicate-game",
                ["p1.man", "p1.slp", "p1.sol", "pmetpara.txt", "wepp_ui.txt"],
            ),
            (
                src / "examples/run-files",
                ["p1.cli", "pw0.chn", "pw0.slp", "pw0.str", "chan.inp"],
            ),
        ]:
            for name in names:
                shutil.copyfile(folder / name, base / name)
        for ext in ("man", "sol"):
            shutil.copyfile(
                src / f"tests/fixtures/channel-runon/channel.{ext}", base / f"pw0.{ext}"
            )
        shutil.copyfile(base / "p1.cli", base / "pw0.cli")
        (base / "pw0.imp").write_text("99.1\n0\n")
        (base / "snow.txt").write_text("0.0\n100.0\n250.0\n")
        (base / "p1.run").write_text(
            (src / "examples/delicate-game/p1.run")
            .read_text()
            .replace("H1.pass.dat", "H1.hbp")
            .replace("p1.sol\n0\n3", "p1.sol\n0\n1")
        )
        (base / "pw0.run").write_text(
            "M\nYes\n1\n2\n1\nM\nY\n../output/H1.hbp\nYes\nNo\n1\n../output/loss_pw0.txt\nYes\n../output/chnwb.txt\nNo\nYes\n../output/soil_pw0.txt\nYes\n../output/plot_pw0.txt\nNo\nYes\n../output/ebe_pw0.txt\nNo\nNo\nNo\nNo\npw0.str\npw0.chn\npw0.imp\npw0.man\npw0.slp\npw0.cli\npw0.sol\n0\n1\n"
        )
        for f in ["p1.run", "pw0.run"]:
            (base / (f + ".toml")).write_text(render(base / f, text_output=True))
    else:
        shutil.copytree(network / "black/beta/runs", base)
        ctrl = base / "pw0.run.toml"
        assert "[inputs.channel_sediment]" in ctrl.read_text()
        ctrl.write_text(ctrl.read_text().split("[inputs.channel_sediment]")[0])

    def branch(prod):
        folder = root / prod
        runs = folder / "runs"
        shutil.copytree(base, runs)
        out = folder / "output"
        out.mkdir()
        extra = ["--forest-sources"] if prod != "paired" else []

        def hill(i):
            log = folder / f"{i}.log"
            dst = out / f"H{i}.hbp"
            if prod == "beta":
                if small:
                    assert not execute(
                        binary / "beta_hill", [], runs, log, runs / "p1.run"
                    )
                    assert (
                        b"COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                        in log.read_bytes()
                    ), log
                else:
                    shutil.copyfile(network / "black/beta/output" / dst.name, dst)
            else:
                assert not execute(
                    binary / "rust",
                    ["write-pass", f"p{i}.run.toml", str(i), *extra],
                    runs,
                    log,
                    target=dst,
                ), log
            assert dst.stat().st_size > 0

        with ThreadPoolExecutor(8) as pool:
            list(pool.map(hill, range(1, 2 if small else 587)))

        def route(router):
            dest = folder / router
            rr = dest / "runs"
            shutil.copytree(base, rr, ignore=shutil.ignore_patterns("p[0-9]*"))
            shutil.copytree(out, dest / "output")
            log = dest / "route.log"
            if router == "beta":
                code = execute(binary / "beta", [], rr, log, rr / "pw0.run")
            else:
                code = execute(
                    binary / "rust",
                    [
                        "watershed",
                        "pw0.run.toml",
                        dest / "routed",
                        "--threads",
                        "4",
                        *extra,
                    ],
                    rr,
                    log,
                )
            print(site, prod, router, code, log.read_bytes()[-180:], flush=True)

        with ThreadPoolExecutor(2) as p:
            list(
                p.map(route, ["rust", "beta"] if small or prod != "beta" else ["rust"])
            )

    with ThreadPoolExecutor(3) as p:
        list(p.map(branch, ["beta", "rust", "paired"] if small else ["beta", "rust"]))


if __name__ == "__main__":
    src, binary, network, root = (Path(p).resolve() for p in sys.argv[1:5])
    sys.path.insert(0, str(src / "tools"))
    from convert_run import render

    study(src, binary, network, root, sys.argv[5])
