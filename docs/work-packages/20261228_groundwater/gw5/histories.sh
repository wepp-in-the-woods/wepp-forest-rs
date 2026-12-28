#!/usr/bin/env bash
set -eu
cd "$1"
run() {
    local name=$1
    shift
    /usr/bin/time -o "$name.time" -f "$name,%e,%U,%S,%M" "$@" 2>"$name.log"
}
stream() {
    for i in 581 2 3 101 102; do
        run "$1-$i" ./candidate write-pass "decks/$i/$1.run.toml" > "$1-$i.hbp"
    done
}
stream v1 & a=$!
stream v2 & b=$!
run single ./candidate hillslopes single decks/*/v2.run.toml --threads 1 --progress-json & c=$!
run multi ./candidate hillslopes multi decks/*/v2.run.toml --threads 4 --progress-json & d=$!
for pid in "$a" "$b" "$c" "$d"; do wait "$pid"; done
