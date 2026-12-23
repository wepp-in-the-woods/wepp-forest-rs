#!/usr/bin/env bash
set -euo pipefail
w=$(realpath "$1")
m=$(realpath "$2")
cal=$(realpath "$3")
s=$(cd "$(dirname "$0")" && pwd)
p=$PWD/.venv/bin/python
"$p" -B "$s/verify.py" "$w" "$m"
"$p" -B "$s/route.py" "$w"
"$p" -B "$s/score.py" "$cal" "$w"
"$p" -B "$s/render.py" "$w"
