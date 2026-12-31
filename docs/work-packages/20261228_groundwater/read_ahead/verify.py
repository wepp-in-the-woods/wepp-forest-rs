"""Verify model outputs across executables, then verify restarts across read policies."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gw8"))
from bench import fingerprint, sha


def check_record(record):
    payload = json.dumps(record["values"], separators=(",", ":")).encode()
    assert hashlib.sha256(payload).hexdigest() == record["sha256"]
    return record["values"]


def read_boundary(file, binary):
    channel = file.with_name(file.name.replace("groundwater.restart", "channel.replay"))
    body = json.loads(file.read_bytes())
    replay = json.loads(channel.read_bytes())
    state = check_record(body["restart"])
    keys = check_record(body["watershed"])
    assert keys[7] == binary
    assert state[1] == replay[1] == body["watershed"]["sha256"]
    assert sha(channel) == state[6]
    return keys[:7] + keys[8:], state[:1] + state[2:6], replay[:1] + replay[2:]


def contrast(before, after, old, new):
    def files(folder):
        return {p.relative_to(folder) for p in folder.rglob("*") if p.is_file()}

    paths = files(before)
    assert paths == files(after)
    count = 0
    for p in sorted(paths):
        if p.name.endswith("channel.replay.json"):
            assert (
                p.with_name(p.name.replace("channel.replay", "groundwater.restart"))
                in paths
            )
        elif p.name.endswith("groundwater.restart.json"):
            assert read_boundary(before / p, old) == read_boundary(after / p, new), p
            count += 1
        else:
            assert sha(before / p) == sha(after / p), p
    print(
        before.name,
        len(paths) - 2 * count,
        "identical files,",
        count,
        "identical checkpoint states",
        flush=True,
    )


def resume(exe, fixture, root):
    root.mkdir()
    for name in ("fork", "pulse"):
        deck = fixture / "runs" / (name + ".v3.toml")

        def run(tag, args, ok=True):
            out = root / (name + tag)
            cp = subprocess.run(
                [exe, *args[:1], deck, *args[1:2], out, *args[2:]],
                stderr=subprocess.PIPE,
            )
            assert (cp.returncode == 0) == ok, cp.stderr[:300]
            if ok:
                return fingerprint(out), cp.stderr

        for switch in [False, True]:
            stem = "-on" if switch else "-off"
            flag = ["--pass-read-ahead"] if switch else []
            # With a full run there is no checkpoint argument.
            dest = root / (name + stem)
            first = subprocess.run(
                [exe, "watershed", deck, dest, *flag, "--threads", "1"],
                stderr=subprocess.PIPE,
                check=True,
            )
            boundary = dest / "interchange/0002-01-01.groundwater.restart.json"
            other = [] if switch else ["--pass-read-ahead"]
            args = [
                "watershed-resume",
                boundary,
                "--pass-memory-mib",
                "512",
                *other,
                "--threads",
                "4",
            ]
            assert run(stem + "-resume", args) == (fingerprint(dest), first.stderr)
            run(stem + "-duplicate", args + flag + ["--pass-read-ahead"], False)
        assert fingerprint(root / (name + "-on")) == fingerprint(root / (name + "-off"))
        print(name, "cross-policy restart verified", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root, work, checks = map(Path, sys.argv[1:])
    old, new = sha(work / "before"), sha(work / "after")
    contrast(
        root / "formal/d2/bench/paired-candidate-2/output",
        work / "trials/d2-0-single/output",
        old,
        new,
    )
    contrast(
        root / "full/Rule/f100/output", work / "trials/rule-single/output", old, new
    )
    resume(work / "after", checks, work / "resumes")
