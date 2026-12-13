#!/usr/bin/env bash
# From wepp-forest-rs, supply the Forest and WEPP-WQ git repositories.
set -euo pipefail
export PATH=/usr/bin:/bin:$PATH
unset COLD HOLD BURY SHOOT WQ_RESEARCH_REV
forest=$(realpath "${1:?Forest git repository}")
wq=$(realpath "${2:?WEPP-WQ git repository}")
here=$(realpath "$(dirname "$0")")
scratch=$(mktemp -d)
echo "Retained runs in $scratch"
git -C "$forest" archive d636f4e43c2ac2eb9993b7c80d25e957a4d5d393 src tools fpm-src | tar -xC "$scratch"
git -C "$forest" diff 4c46152c 86924d1f7 -- src/contin.for src/wepp_wq/forest-coupling.patch \
    src/wepp_wq/forest_wq_state.f90 | patch -d "$scratch" -p1 --batch
sed -i '/^module forest_wq_budget$/a\    use forest_wq_state, only: wq_snow_n
s/+ plantn(ofe)$/+ plantn(ofe) + sum(wq_snow_n(:,ofe))/' "$scratch/src/wepp_wq/forest_wq_budget.f90"
mkdir "$scratch/rust"
git archive 3c25b2190ea92b18c3e8c45ac0a96aee80dbfbbe src Cargo.toml Cargo.lock examples third_party | tar -xC "$scratch/rust"
PYTHONPATH=tools python3 -c 'import sys; from pathlib import Path; from replay_wq import stage; stage(Path(sys.argv[1]),Path(sys.argv[2]))' "$scratch/decks" "$forest"
cd "$scratch"
bash tools/build_wepp_wq_library.sh "$wq" "$scratch/lib" >library.log 2>&1
patch -p1 --batch <"$here/trace.patch"
(cd lib && gfortran -O2 -g -fbacktrace -fcheck=bounds -ffree-line-length-none -finit-local-zero \
    -ffpe-trap=invalid,zero,overflow -I../src -Itoml-build/include -c ../src/wepp_wq/forest_wq_coupled.f90 SRC/chemical.f90 &&
    ar r libweppwq.a forest_wq_coupled.o chemical.o)
make -C src -j8 FC=/usr/bin/gfortran LINKER=/usr/bin/gfortran WQ_LIBDIR="$scratch/lib" wepp_hill >link.log 2>&1
(cd rust && cargo build --locked --release >../cargo.log 2>&1)
cp "$here/same.rs" .
rustc --edition=2021 -Awarnings -O same.rs
for case in annual silage; do
    for mode in F R C H B S HB HS BS HBS; do
        dest="$scratch/$case-$mode"
        mkdir -p "$dest/output"
        cp -r "decks/$case/runs" "$dest/"
        (
            cd "$dest/runs"
            sed -i 's/model = "stock"/model = "coupled"/' p1.wq
            export WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$dest/ledger.csv" WEPP_WQ_CARBON_FILE="$dest/carbon.csv"
            if [[ $mode = F ]]; then
                "$scratch/src/wepp_hill" <p1.run >../log 2>&1
                grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../log
            else
                [[ $mode = C ]] && export COLD=1
                [[ $mode = *H* ]] && export HOLD=1
                [[ $mode = *B* ]] && export BURY=1
                [[ $mode = *S* ]] && export SHOOT=1
                "$scratch/rust/target/release/wepp-forest-rs" run p1.run >../daily 2>../log
            fi
        )
    done
done
cat annual-F/log silage-F/log | ./same
python3 "$here/report.py"
