"""Replay the four preselected hills for each available complete source record."""

import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor

from histories import run, sha, x


def stage(job):
    case, i, source, mode = job
    paired = f"{i}-{source}-{mode}"
    cli = x / "weather" / paired / "site.cli.parquet"
    if not (cli.parent / "receipt.json").exists():
        print("missing", paired, flush=True)
        return 1
    arm = f"{case}-{source}-{mode}"
    d = x / arm / str(i)
    original = x / case / str(i)
    body = (original / "run.toml").read_text()
    inputs = tomllib.loads(body)["inputs"]
    body = body.replace(f"p{i}.cli", "site.cli.parquet")
    if source == "PRISM":
        body = body.replace("years = 46", "years = 45")
    if not d.exists():
        d.mkdir(parents=True)
        for k, name in inputs.items():
            if isinstance(name, str) and k != "climate":
                (d / name).symlink_to(original / name)
        (d / "site.cli.parquet").symlink_to(cli)
        (d / "run.toml").write_text(body)
    assert (d / "run.toml").read_text() == body
    assert sha(d / "site.cli.parquet") == sha(cli)
    return run((arm, i))


if __name__ == "__main__":
    jobs = [
        (case, i, source, mode)
        for case in sys.argv[1:]
        for i in (549, 581, 381, 591)
        for source in ("PRISM", "gridMET", "Daymet")
        for mode in ("daily", "hourly")
    ]
    with ThreadPoolExecutor(10) as pool:
        sys.exit(int(any(list(pool.map(stage, jobs)))))
