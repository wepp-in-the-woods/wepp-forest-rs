# Verify the packaged executables in fresh scratch without a service network.
set -euo pipefail
common=(--rm --pull never --network none --user "$(id -u):$(id -g)" -w /case)
mkdir hill
cp -L "$X/C/333"/{*.txt,*.man,*.slp,*.cli,*.yaml,run.toml} hill/
docker run "${common[@]}" -v "$PWD/hill:/case" --entrypoint /opt/r9/forest_hill "$image" \
    hillslopes /case/output /case/run.toml --threads 1 >hill/log 2>&1 &
proc=$!
for hill in 549 581 591; do
    for profile in daily hourly; do
        f="$hill-Daymet-$profile"
        src="$X/weather/$f"
        mkdir "$f"
        cp -L "$src"/{inp.yaml,daily.prn.parquet,station.par} "$f/"
        if [[ "$profile" = hourly ]]; then cp -L "$src/hourly.parquet" "$f/"; fi
        docker run "${common[@]}" -v "$PWD/$f:/case" --entrypoint /opt/r9/cligen "$image" \
            run inp.yaml > "$f/log" 2>&1
        for file in site.cli site.cli.parquet; do
            cmp "$f/$file" "$Z/regenerated/$f/$file"
        done
        echo "$f passed"
    done
done
wait "$proc"
diff -qr "$Z/recheck/new-C/333/output" hill/output
echo '333 passed'
