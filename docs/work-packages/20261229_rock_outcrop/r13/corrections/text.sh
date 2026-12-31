# Test the legacy text reader separately from the typed weather comparison.
set -eu
mkdir "$Z/text"
base="$X/A-Daymet-daily/591"
for path in "$base"/p591.* "$base/pmetpara.txt" "$base/frost.txt"; do
    ln -s "$path" "$Z/text/"
done
sed 's/site.cli.parquet/site.cli/' "$base/run.toml" >"$Z/text/run.toml"
ln -s "$Z/regenerated/591-Daymet-daily/site.cli" "$Z/text/site.cli"
target/release/wepp-forest-rs hillslopes "$Z/text/output" "$Z/text/run.toml" --threads 1 >"$Z/text/log" 2>&1
grep '^balance=hill days=16802 ' "$Z/text/log"
