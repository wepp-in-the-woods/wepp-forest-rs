#!/usr/bin/env bash
# Compare both phase controls with the archived 46-year hillslope passes.
set -euo pipefail
archive=$1
hp=$2
root=$3
mkdir "$root/zero"
for mode in distributed standard; do
    for rule in RST HP; do
        source="$archive/P25"
        if [[ $rule == HP ]]; then source=$hp; fi
        source="$source/full/$mode"
        check="$root/zero/$mode-$rule"
        mkdir "$check"
        cp -r "$source/runs" "$check/"
        (
            cd "$check"
            for setting in omitted explicit; do
                for hill in 195 417; do
                    deck="runs/p$hill.run.toml"
                    if [[ $setting == explicit ]]; then
                        printf '\nhp_phase_temperature_offset_c = 0.0\n' >> "$deck"
                    fi
                    "$root/model" hillslopes "$setting-$hill" "$deck" --threads 1
                    cmp "$setting-$hill/H$hill.hbp" "$source/output/H$hill.hbp"
                    diff -qr "$setting-$hill/interchange" "$source/hills/$hill/interchange"
                done
            done
            echo "Verified $mode $rule"
        ) &
    done
done
status=0
for job in $(jobs -p); do wait "$job" || status=1; done
exit "$status"
