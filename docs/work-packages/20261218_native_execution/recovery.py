"""Manual Linux tests in a new private scratch directory."""

import fcntl
import hashlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from baseline import chemistry, stage
from consumer import consume


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def exercise(binary, fixture, root, threads, preload):
    runs = stage(root)
    flags = ["--threads", str(threads), "--progress-json"]
    out = root / "output"
    p1, p2, p3, p4 = [runs / f"p{i}.run.toml" for i in range(1, 5)]
    valid = [p2, p4]

    def trial(label, files, ok=False, fault="", hook=None):
        events, _ = consume(
            binary,
            out,
            files,
            flags,
            root / label,
            hook,
            ok,
            {"LD_PRELOAD": str(preload), "PROBE": fault} if fault else None,
        )
        if not ok:
            assert not list(out.iterdir()), label
        return events

    bad = runs / "bad.toml"
    bad.write_text("malformed = [")
    wq = chemistry(runs, 6)
    manifest = wq.with_name("p2.wq")
    original = manifest.read_text()
    manifest.write_text(original + "\n[outputs]\nmeasures=['invalid']\n")
    late = runs / "late.toml"
    late.write_text(
        p2.read_text().replace("id = 2", "id = 5").replace("H2.", "H5.")
        + '\n[inputs.irrigation]\nsystem="sprinkler"\nfixed="fixed"\n'
    )
    (runs / "fixed").write_text("95.7\n1 1 2\n1 201 1\n1e-5 .6 1\n1 0 0\n")
    events = trial("errors", [late, p3, bad, p4, runs / "unreadable", p1, wq, p2])
    errors = [e for e in events if e["event"] == "failure"]
    assert [e["id"] for e in errors] == [1, 3, 5, 6, None, None]
    assert "500 mm" in errors[2]["cause"] and errors[2]["stage"] == "simulation"
    assert events[-1]["succeeded"] == 2
    assert trial("duplicate", [p2, p2, p4])[-1]["failed"] == 2
    assert trial("local", valid, fault="local")[-1]["succeeded"] == 1
    manifest.write_text(original)
    other = chemistry(runs, 9)
    template = other.read_text()
    (runs / "alias").symlink_to("6")
    ledger = wq.with_name("p2.wq.csv")
    other.write_text(template + 'budget="../alias/p2.wq.csv"\n')
    assert trial("alias", [wq, other, p2])[-1]["failed"] == 2 and not ledger.exists()
    for i, path in enumerate(
        [
            "../../output/H2.hbp",
            "../../output/interchange/H.wat.parquet",
            "../missing1.cli",
            "p2.sol",
            "../alias/p2.chm",
        ]
    ):
        other.write_text(template + f'budget="{path}"\n')
        events = trial(f"reserved{i}", [p1, p2, other])
        assert events[-1]["succeeded"] == 1 and events[-2]["stage"] == "paths"
    assert not (runs / "missing1.cli").exists()
    other.write_text(template)
    # R11 transient missing chemical input. Restore only that input, then
    # explicitly retire the known diagnostic in the authorized scratch retry.
    missing = other.with_name("p2.chm")
    saved = missing.read_bytes()
    missing.unlink()
    trial("late", [other, wq])
    prior = digest(ledger)
    missing.write_bytes(saved)
    inputs = {p: digest(p) for p in runs.rglob("*") if p.is_file() and p != ledger}
    trial("stale", [wq, other])
    assert digest(ledger) == prior
    for csv in [ledger, other.with_name("p2.wq.csv")]:
        csv.unlink()
    trial("retry", [other, wq], True)
    assert digest(ledger) == prior and all(digest(p) == v for p, v in inputs.items())
    assert sorted(p.name for p in out.glob("*.hbp")) == ["H6.hbp", "H9.hbp"]
    out = root / "new"
    p1.write_text(p2.read_text().replace("id = 2", "id = 1").replace("H2.", "H1."))
    p3.write_text(p2.read_text().replace("id = 2", "id = 3").replace("H2.", "H3."))
    seen = []

    def cancel(p, e):
        if e["event"] == "simulation" and e["days"] == 1 and not seen:
            seen.append(p.poll() is None)
            p.terminate()

    assert trial("cancel", [p1, p2, p3, p4, late], hook=cancel)[-1]["unattempted"] > 0
    assert seen == [True]
    if threads > 1:
        events = trial("pause", [p1, p2, p4], True, "pause")
        a = next(i for i, e in enumerate(events) if e.get("id") == 1 and e.get("days") == 1)
        b = next(i for i, e in enumerate(events) if e.get("id") == 1 and e["event"] == "pass")
        assert any(e.get("id") != 1 and e.get("days", 0) >= 128 for e in events[a:b])
        assert any(e["event"] == "waiting" for e in events[a:b])
        out = root / "buffers"
    heavy = []
    for i in range(11, 15):
        dest = runs / str(i)
        shutil.copytree(fixture / "11/runs", dest, ignore=shutil.ignore_patterns("*.csv"))
        path = dest / "hill.toml"
        path.write_text(path.read_text().replace("id = 11", f"id = {i}").replace("H11.", f"H{i}."))
        heavy.append(path)
    events = trial("full", heavy, fault="shared")
    assert "No space" in events[-1]["error"]
    for path in heavy:
        for name in ("layers.csv", "p11.wq.csv"):
            path.with_name(name).unlink(missing_ok=True)
    events = trial("slow", heavy, True, "slow")
    assert any(e["event"] == "consolidate" and e["rows"] == 16384 for e in events)
    out = root / "crash"
    proc = subprocess.run(
        [binary, "hillslopes", out, *valid, *flags],
        check=False,
        capture_output=True,
        env=dict(os.environ, LD_PRELOAD=str(preload), PROBE="kill"),
    )
    assert proc.returncode == -9 and b'"summary"' not in proc.stdout
    assert len(list(out.glob("*.hbp"))) == 1
    retry = subprocess.run([binary, "hillslopes", out, *valid, *flags], check=False, capture_output=True)
    assert retry.returncode and b"interrupted staging" in retry.stderr


def pipes(binary, root):
    names = []
    for n in [50000, 100000]:
        try:
            # Include the real executable and full argv but reject a trailing
            # invalid flag before dispatch. No generated decks are necessary.
            p = subprocess.run(
                [binary, "hillslopes", "output", *(f"p{i}.run.toml" for i in range(n)), "--bad"],
                check=False,
                capture_output=True,
            )
            assert p.returncode and b"progress-json" in p.stderr
            print("exec accepted", n)
        except OSError as ex:
            print("exec", n, ex)
    runs = stage(root / "pipes")
    template = (runs / "p2.run.toml").read_text()
    for i in range(1, 41):
        path = runs / f"p{i}.toml"
        path.write_text(template.replace("id = 2", f"id = {i}").replace("H2.", f"H{i}."))
        names.append(path)
    for action in ("slow", "closed", "blocked"):
        out = root / action
        p = subprocess.Popen(
            [binary, "hillslopes", out, *names, "--progress-json"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=root,
        )
        fcntl.fcntl(p.stdout, fcntl.F_SETPIPE_SZ, 4096)
        if action == "closed":
            p.stdout.close()
        else:
            time.sleep(0.3)
            assert p.poll() is None
            if action == "blocked":
                p.terminate()
        if action == "blocked":
            p.wait(timeout=5)
        stdout, stderr = p.communicate(timeout=10)
        if action == "slow":
            assert p.returncode == 0 and b'"succeeded":40' in stdout
        else:
            assert p.returncode and not list(out.glob("*"))
        print(action, p.returncode, len(stdout or b""), len(stderr))


if __name__ == "__main__":
    exe, tree, dest = (Path(arg).resolve() for arg in sys.argv[1:])
    dest.mkdir()
    library = dest / "fault.so"
    subprocess.run(
        ["cc", "-shared", "-fPIC", Path(__file__).with_name("fault.c"), "-o", library, "-ldl"],
        check=True,
    )
    for n in [1, 4]:
        exercise(exe, tree, dest / str(n), n, library)
    pipes(exe, dest)
