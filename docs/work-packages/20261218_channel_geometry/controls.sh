#!/usr/bin/env bash
# Run manually from the repository root. Supply scratch, rebuilt CLI and TOPAZ project.
set -euo pipefail
s=$(realpath "$1")
bin=$(realpath "$2")
project=$(realpath "$3")
mkdir "$s/ruse"
cp -r "$project/wepp/runs" "$s/ruse/"
python tools/convert_run.py "$s"/ruse/runs/*.run
(
    cd "$s/ruse"
    # This legacy control omits the impoundment filename. Check the translated paths.
    sed -i 's/structure = "No"/structure = "pw0.str"/; s/channel = "pw0.str"/channel = "pw0.chn"/' runs/pw0.run.toml
    grep -Fx 'structure = "pw0.str"' runs/pw0.run.toml
    grep -Fx 'channel = "pw0.chn"' runs/pw0.run.toml
    "$s/parent" hillslopes output runs/p[0-9]*.run.toml
    "$s/parent" watershed runs/pw0.run.toml control --threads 6
    "$bin" watershed runs/pw0.run.toml repeat --threads 6
    diff -qr control repeat
)
for name in parent repeat; do
    dest="$s/grand-$name"
    mkdir "$dest"
    git archive HEAD examples/run-files examples/delicate-game tests/fixtures/channel-runon | tar x -C "$dest"
    (
        cd "$dest"
        if [[ $name = parent ]]; then bin="$s/parent"; fi
        d=examples/run-files
        "$bin" hillslopes "$d/output" "$d/p1.run.toml"
        "$bin" watershed "$d/pw0.run.toml" "$d/output" --threads 6
    )
done
diff -qr "$s"/grand-{parent,repeat}/examples/run-files/output
