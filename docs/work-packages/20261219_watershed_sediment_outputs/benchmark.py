"""Time native watershed builds on a prepared deck in fresh directories (Linux)."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("case")
parser.add_argument("deck", type=Path)
parser.add_argument("binaries", type=Path, help="directory with builds named baseline, B, C and D")
parser.add_argument("dest", type=Path)
parser.add_argument("--models", nargs="+", default=["baseline", "B", "C", "D"])
parser.add_argument("--repeat", type=int, default=3)
parser.add_argument("--threads", type=int, required=True)
parser.add_argument("--cpu-list", required=True)
parser.add_argument("--pass-mib", type=int, required=True)
args = parser.parse_args()
args.dest.mkdir(parents=True, exist_ok=True)
columns = ["case", "model", "repeat", "threads", "cpus", "pass_mib", "binary_sha256", "wall_s",
           "user_s", "system_s", "peak_kib", "channel_bytes", "hill_bytes"]
for i in range(1, args.repeat + 1):
    for model in args.models if i % 2 else reversed(args.models):
        folder = args.dest / f"{args.case}-{model}-{i}"
        folder.mkdir()
        binary = (args.binaries / model).resolve()
        with (folder / "stderr").open("w") as stderr:
            subprocess.run(["/usr/bin/time", "-o", folder / "time.csv", "-f", "%e,%U,%S,%M",
                            "taskset", "-c", args.cpu_list, binary, "watershed", args.deck.resolve(),
                            folder / "output", "--threads", str(args.threads),
                            "--pass-memory-mib", str(args.pass_mib)], check=True, stderr=stderr)
        sizes = []
        for name in ["sediment.channel.daily", "sediment_delivery.hill"]:
            path = folder / "output" / "interchange" / f"{name}.parquet"
            sizes.append(path.stat().st_size if path.exists() else 0)
        metrics = (folder / "time.csv").read_text().strip().split(",")
        result = args.dest / f"{args.case}.csv"
        with result.open("a") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            if stream.tell() == 0:
                writer.writerow(columns)
            writer.writerow([args.case, model, i, args.threads, args.cpu_list, args.pass_mib,
                             hashlib.sha256(binary.read_bytes()).hexdigest(), *metrics, *sizes])
