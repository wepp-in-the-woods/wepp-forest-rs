"""Opt-in Linux replay on a private copy of one native reporting generation."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import time


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("label")
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--threads", type=int)
    args = parser.parse_args()
    tables = args.scratch / "interchange"
    receipt = json.loads((tables / "H.reporting.json").read_text())
    generation = receipt["generation"]
    output = tables / "totalwatsed3.parquet"
    saved = args.scratch / (args.label + ".parquet")
    if saved.exists() or output.exists():
        parser.error("use a fresh label and a private copy without a summary")
    argv = [args.binary.resolve(), "totalwatsed3", args.scratch]
    if args.threads is not None:
        argv += ["--threads", str(args.threads)]
    phases = {}
    start = last = time.monotonic()
    with subprocess.Popen([*argv, "--progress-json"], stdout=subprocess.PIPE) as child:
        for line in child.stdout:
            event = json.loads(line)
            now = time.monotonic()
            key = event["event"]
            phases[key] = phases.get(key, 0) + now - last
            last = now
        if child.wait():
            raise SystemExit("report failed")
    elapsed = time.monotonic() - start
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    output.rename(saved)
    sha = digest(saved)
    if args.reference and digest(args.reference) != sha:
        raise SystemExit(f"output mismatch at {saved}")
    print(json.dumps(dict(
        label=args.label, run=args.scratch.name, generation=receipt["digest"],
        hills=len(generation["hills"]), days=sum(h["days"] for h in generation["hills"]),
        source_bytes=sum((tables / n).stat().st_size for n in generation["sha256"]),
        binary=digest(args.binary), sha256=sha, threads=args.threads,
        seconds=round(elapsed, 4), cpu=round(usage.ru_utime + usage.ru_stime, 4),
        peak_kib=usage.ru_maxrss, phases={k: round(t, 4) for k, t in phases.items()},
    )))


if __name__ == "__main__":
    main()
