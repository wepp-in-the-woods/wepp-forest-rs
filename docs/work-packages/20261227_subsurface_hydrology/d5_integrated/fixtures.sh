#!/usr/bin/env bash
set -euo pipefail
i=$(realpath "$(dirname "$0")")
w=$(realpath "$1")
py=$PWD/.venv/bin/python
"$py" -B "$i/build.py" "$w"
cd "$w"
./contacts >contacts.csv
./bounds >bounds.csv 2>ramp.csv
./stress >stress.csv
/usr/bin/time -v ./probe "$w" >probe.csv 2>probe.log
