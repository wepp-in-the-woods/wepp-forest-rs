"""Replay archived hourly watersheds through the last sediment year."""

import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261214_cedar_calibration")
)
import run

SITES = {
    "14139800": ("mdobre-accredited-gumdrop", 783, 1986),
    "10336660": ("throbbing-sylvan", 586, 1992),
}


def replay(work, site, mode):
    project, n, end = SITES[site]
    src = Path("/wc1/runs") / project[:2] / project / "wepp/runs"
    root = work / f"{site}_{mode}"
    dst = root / "runs"
    dst.mkdir(parents=True)
    (root / "output").mkdir()

    def stage(p):
        data = p.read_bytes()
        if p.suffix == ".run":
            data = data.replace(b".pass.dat", b".hbp")
            text = (
                data.decode()
                .strip()
                .replace("../output/pass_pw0.txt\n", "")
                .replace("../output/initcond_pw0.txt\n", "")
                .replace(
                    "pw0.str\npw0.chn\npw0.man",
                    "No\npw0.str\npw0.chn\npw0.imp\npw0.man",
                )
                .replace("\n\nYes\n", "\nYes\n")
            )
            lines = text.splitlines()
            k = -1 if p.name == "pw0.run" else -2
            assert lines[k] == "44"
            lines[k] = str(end - 1979)
            data = ("\n".join(lines) + "\n").encode()
        (dst / p.name).write_bytes(data)
        return f"{hashlib.sha256(data).hexdigest()}  {p.name}\n"

    with ThreadPoolExecutor(12) as pool:
        manifest = "".join(
            pool.map(
                stage,
                [
                    p
                    for p in sorted(src.iterdir())
                    if p.suffix
                    in {
                        ".txt",
                        ".sol",
                        ".cli",
                        ".slp",
                        ".man",
                        ".run",
                        ".inp",
                        ".str",
                        ".chn",
                        ".imp",
                    }
                ],
            )
        )
    (root / "checksums").write_text(manifest)
    print(root.name, hashlib.sha256(manifest.encode()).hexdigest(), flush=True)
    assert (dst / "pw0.run").read_text().splitlines()[4] == str(n)
    assert (dst / "pw0.imp").read_text().split()[1] == "0"
    run.RUST = work / mode
    run.HILLS = range(1, n + 1)
    run.hills(root, 14)
    run.route(root, 8)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    for mode in ["current", "even"]:
        replay(work, sys.argv[2], mode)
