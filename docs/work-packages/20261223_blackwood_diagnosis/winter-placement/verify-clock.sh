#!/usr/bin/env bash
# Call production STMTIM from the historical source for every day/length.
set -euo pipefail
forest=$(realpath "$1")
tree=$(realpath "$2")
rev=${3:-dac3c950}
case "$rev" in
    dac3c950) generator='207,227p;234,236p' ;;
    56e47a6c) generator='210,230p;237,239p' ;;
    *) exit 2 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
for f in winter.for stmtim.for pmxpln.inc pmxhil.inc cclim.inc; do
    git -C "$forest" show "$rev:src/$f" > "$f"
done
cat > probe.for <<'F'
      program probe
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'cclim.inc'
      integer k(4),hour,rnhrs,snohrs,day,n,slot,first
      real wnttim
      do day=1,366
      i=day
F
sed -n "$generator" winter.for >> probe.for
cat >> probe.for <<'F'
      slot=int(wnttim)
      do n=1,24
      wnttim=slot
      rst=-1.
      hrtemp=-0.5
      newsnw=100.
      rnhrs=0
      snohrs=0
      first=0
      rans=0.
      do hour=1,24
      call stmtim(.001*n,3600.*n,hour,wnttim,rans,0.,rnhrs,
     1            snohrs,-.5)
      if (hrrain(hour).gt.0.) then
        if(first.eq.0) first=hour
        if(hour.ne.first+rnhrs-1) stop 1
      endif
      enddo
      if (rnhrs.ne.n.or.first.ne.int(wnttim)) stop 2
      write(*,'(I0,4(",",I0))') day,n,slot,first,rnhrs
      enddo
      enddo
      end
F
gfortran -std=legacy probe.for stmtim.for -o probe
./probe > native.csv
sed -n '/^const RANDOM_/p; /^pub fn winter_random_start_hour(/,/^}/p' "$tree/src/continuous/solar.rs" > clock.rs
cat >> clock.rs <<'R'
fn main() {
    for j in 1..=366 {
        for duration in 1..=24_usize {
R
sed -n '/let start_slot = if duration == 24 {/,/let hours = duration.min(24 - start);/p' "$tree/src/continuous/winter.rs" >> clock.rs
cat >> clock.rs <<'R'
            println!("{j},{duration},{},{start_slot},{hours}",winter_random_start_hour(j) as usize);
        }
    }
}
R
rustc --edition=2024 clock.rs
./clock > historical.csv
cmp native.csv historical.csv
awk -F, '$1==24 && ($2<=3||$2==24) {print} END {print NR,"matched"}' native.csv
