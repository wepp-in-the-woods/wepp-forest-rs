"""Run the hourly exchange on the pinned profile panel and depth transitions."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from prepare import GROUP, PROFILES, deck, digest

CASES = [("panel", b, h) for b, h in PROFILES] + [
    (tag, "blackwood", 101) for tag in ["shallow", "deepen", "short", "long"]
]
jobs = [(clock, *case) for case in CASES for clock in ("original", "fixed")] + [
    (clock, "repeat", "blackwood", 101) for clock in ["original", "fixed"]
]


def contact(root, name):
    # Shift the material contact within the same two-column span. Retain
    # the outer gradients and interpolate the grade at the new contact.
    src = GROUP / "decks" / ("shallow" if name == "short" else "deepen") / "D"
    dst = root / "decks" / name
    dst.mkdir(parents=True)
    for p in src.iterdir():
        if p.suffix != ".slp":
            (dst / p.name).symlink_to(p)
            continue
        rows = p.read_text().splitlines()
        i = 3 + 2 * 12
        a, edge = map(float, rows[i + 1].replace(",", "").split()[1::2])
        b, c = map(float, rows[i + 3].replace(",", "").split()[1::2])
        assert edge == b
        length = float(rows[i].split()[1])
        assert float(rows[i + 2].split()[1]) == length
        k = 0.75 if name == "short" else 1.25
        value = a + k * (b - a) if k <= 1 else b + (k - 1) * (c - b)
        rows[i : i + 4] = [
            f"2 {length * k}",
            f"0, {a} 1, {value}",
            f"2 {length * (2 - k)}",
            f"0, {value} 1, {c}",
        ]
        (dst / p.name).write_text("\n".join(rows) + "\n")


def work(root, job):
    clock, tag, b, h = job
    runs = (
        deck(b, h, "D")
        if tag in ("panel", "repeat")
        else (
            GROUP / "decks" / tag / "D"
            if tag in ("shallow", "deepen")
            else root / "decks" / tag
        )
    )
    base = root / clock
    group = "local" + tag
    if launch(base, group, b, h, "D", runs, clock == "fixed"):
        raise RuntimeError(job)


def launch(w, g, b, h, mode, src, fixed):
    path = w / g / b / str(h) / mode / "candidate"
    path.mkdir(parents=True)
    (path / "runs").symlink_to(src)
    for k, v in [
        ("inflow", "same"),
        ("study-arm", "partial"),
        ("trial", "room"),
        ("sync", "0.5 8 integrated"),
    ]:
        (path / k).write_text(v + "\n")
    if fixed:
        (path / "fixed-window").touch()
    for marker in ["discharge", "fallback", "layers"]:
        (path / marker).touch()
    binary = w / "model/target/release/wepp-forest-rs"
    (path / "binary").write_text(digest(binary) + "\n")
    with (path / "err").open("xb") as f:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                path / "hills" / str(h),
                path / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=path,
            stderr=f,
            stdout=subprocess.DEVNULL,
            check=False,
        ).returncode
    (path / "exit").write_text(str(rc) + "\n")
    print(g, b, h, mode, rc, flush=True)
    return rc


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for clock in ["original", "fixed"]:
        base = root / clock
        base.mkdir()
        (base / "model").symlink_to(root / "model")
    for case in ["short", "long"]:
        contact(root, case)
    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(lambda job: work(root, job), jobs))
