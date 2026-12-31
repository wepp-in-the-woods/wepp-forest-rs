"""Replay the second failure on private R11 with the final input decks."""

import subprocess

from paired import exe, sha, x


def check(arm):
    source = x / arm / "822"
    target = x / "parent822" / arm
    target.mkdir(parents=True)
    assert exe.name != "retry"
    with (target / "log").open("x") as log:
        p = subprocess.run(
            [
                exe,
                "hillslopes",
                target / "output",
                source / "run.toml",
                "--threads",
                "1",
            ],
            check=False,
            stdout=log,
            stderr=log,
        )
    if arm == "F":
        p.check_returncode()
        assert sha(target / "output/H822.hbp") == sha(source / "pass.hbp")
    else:
        error = (target / "log").read_text()
        assert p.returncode != 0 and "ENRICH class supply deficit" in error
        assert "OFE 2, 1995 day 365" in error
    print(arm, "ok")


if __name__ == "__main__":
    assert __debug__
    for arm in ("C", "E", "F"):
        check(arm)
