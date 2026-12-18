#!/usr/bin/env bash
# Manual diagnostic from repository root. Use a fresh destination for each binary.
# Expose McMinnville OFE 2 to the Grand Lake reach under McMinnville weather.
set -euo pipefail
bin=$(realpath "$1")
reader=$(realpath "$2")
out=$3/examples/run-files
r=diagnostics/hillslopes/roads/mcminnville
mkdir "$3"
mkdir -p "$out"
cp "$r"/{p1.cli,pmetpara.txt,gwcoeff.txt} "$out/"
# Remove the third rotation entry, its annual records, profile and slope.
sed -e '9s/^3/2/' -e '237s/^3/2/' -e '240d' -e '/OFE : 3>/{N;d;}' "$r/p1.man" >"$out/p1.man"
sed -e '92s/^3/2/' -e '105,$d' "$r/p1.sol" >"$out/p1.sol"
sed -e '3s/^3/2/' -e '9,$d' "$r/p1.slp" >"$out/p1.slp"
sed "s|../../../$r/||g" tests/fixtures/run-files/road.run.toml >"$out/p1.run.toml"
cp examples/run-files/{pw0.chn,pw0.slp,pw0.str,chan.inp} tests/fixtures/channel-runon/{channel.man,channel.sol} "$out/"
sed -e 's/^years = 1$/years = 16/' -e 's|../../tests/fixtures/channel-runon/||g;s|../delicate-game/||g' \
    examples/run-files/pw0.run.toml >"$out/pw0.run.toml"
cd "$out"
"$bin" hillslopes output p1.run.toml
"$bin" watershed pw0.run.toml output
"$reader" output/H1.hbp >output/bins.csv
