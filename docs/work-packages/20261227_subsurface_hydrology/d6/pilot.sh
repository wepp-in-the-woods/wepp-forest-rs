#!/usr/bin/env bash
set -eu
work=$(realpath "$1")
binary=/workdir/scratch/forest-d5-thaw.eqITBd/model/target/release/wepp-forest-rs
pilot(){
  local path="$work/pilot/$1/$2"
  mkdir -p "$path"
  (
    cd "$path"
    printf 'partial\n' >study-arm
    printf 'same\n' >inflow
    printf 'room\n' >trial
    printf '0.5 8 integrated\n' >sync
    ln -s "$work/decks/$1/$2/D" runs
    /usr/bin/time -f "cost %e %U %S %M" "$binary" hillslopes "$path/hills/$2" "$path/runs/p$2.run.toml" --threads 1 >out 2>err
  )
}
pilot blackwood 61 &
pilot blackwood 41 &
pilot cedar 381 &
pilot blackwood 581 &
pilot cedar 1 &
wait
