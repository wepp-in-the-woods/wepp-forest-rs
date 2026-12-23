#!/usr/bin/env bash
set -euo pipefail
p=$1/.venv/bin/python
for name in layers limits isolate metrics summarize view; do
 "$p" -B "code/$name.py" "$1" "$2"
done
/workdir/wepppy/.venv/bin/python -B code/browser.py
