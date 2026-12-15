#!/usr/bin/env bash
# Supply an executable built at 1cd46bb5, a new scratch directory and,
# optionally, the archived Blackwood forest-assignment project.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")/../../.."
old=$(realpath -e "$1")
work=$(realpath -m "$2")
mkdir "$work"
export TMPDIR="$work" LC_ALL=C
bin="$PWD/target/release/wepp-forest-rs"
sha256sum "$old" "$bin"
mkdir "$work/runs"
cp examples/delicate-game/{p1.man,p1.sol,p1.slp,pmetpara.txt,snow.txt,wepp_ui.txt} "$work/runs/"
cp examples/run-files/{p1.cli,pw0.str,pw0.slp,pw0.chn,chan.inp} "$work/runs/"
cp tests/fixtures/channel-runon/{channel.man,channel.sol} "$work/runs/"
sed '6cH1.hbp' examples/delicate-game/p1.run | sed '/^3$/s/3/1/' > "$work/runs/p1.run"
printf '%s\n' M Yes 1 2 1 M Y ../old/H1.hbp pw0.str pw0.chn pw0.imp channel.man pw0.slp p1.cli channel.sol 0 1 > "$work/runs/pw0.run"
"$old" hillslopes "$work/old" --write-pass 1 "$work/runs/p1.run"
"$old" watershed "$work/runs/pw0.run" "$work/old" --parquet
"$old" watershed "$work/runs/pw0.run" "$work/text-old"
mkdir "$work/examples"
ln -s "$PWD/examples/delicate-game" "$work/examples/delicate-game"
ln -s "$PWD/tests" "$work/tests"
case_dir="$work/examples/run-files"
# Avoid copying a user's previously generated output into the comparison.
mkdir "$case_dir"
cp examples/run-files/{*.toml,*.cli,*.chn,*.slp,*.str,*.inp} "$case_dir/"
"$bin" hillslopes "$case_dir/output" "$case_dir/p1.run.toml"
"$bin" watershed "$case_dir/pw0.run.toml" "$case_dir/output"
sed 's/format = "parquet"/format = "text"/' "$case_dir/pw0.run.toml" > "$case_dir/text.toml"
"$bin" watershed "$case_dir/text.toml" "$work/text-new"
diff -qr "$work/text-old" "$work/text-new"
cmp "$work/old/H1.hbp" "$case_dir/output/H1.hbp"
diff -qr "$work/old/interchange" "$case_dir/output/interchange"
for file in sediment_budget.csv bed_storage.csv sediment_steps.csv; do
    cmp "$work/text-old/$file" "$case_dir/output/$file"
done
echo "Storm pass, interchange, text and sediment CSV files match."
if [[ $# == 2 ]]; then exit 0; fi
black=$(realpath -e "$3")
runs="$work/black/runs"
mkdir -p "$runs"
ln -s "$black/output" "$work/black/output"
ln -s "$black/runs/"* "$runs/"
(cd "$runs" && sha256sum pw0.{run,str,chn,slp,cli,man,sol} chan.inp gwcoeff.txt pmetpara.txt snow.txt tc.txt ../output/H*.hbp | sha256sum)
python3 tools/convert_run.py "$runs/p1.run" "$runs/pw0.run"
"$old" run "$runs/p1.run" > "$work/p1-old.csv"
"$bin" run "$runs/p1.run.toml" > "$work/p1-new.csv"
cmp "$work/p1-old.csv" "$work/p1-new.csv"
"$old" pass-boundary "$runs/pw0.run" | sha256sum > "$work/boundary-old"
"$bin" pass-boundary "$runs/pw0.run.toml" | sha256sum > "$work/boundary-new"
cmp "$work/boundary-old" "$work/boundary-new"
"$old" watershed "$runs/pw0.run" "$work/ws-old" --threads 8 --parquet
"$bin" watershed "$runs/pw0.run.toml" "$work/ws-new" --threads 8
diff -qr "$work/ws-old" "$work/ws-new"
(cd "$work/ws-new" && sha256sum interchange/* | sha256sum)
echo "Blackwood P1, boundary and watershed files match."
