#!/usr/bin/env bash
# Run native Forest BRKPT in isolation on the second date of the Rust fixture.
set -euo pipefail
forest=${1:?supply the path to a wepp-forest checkout}
revision=b96bfced25b7388e930100693f5549df93375a99
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$forest" archive "$revision" src/brkpt.for 'src/*.inc' | tar -xf - -C "$work"
tail -n 4 tests/fixtures/climate/midnight.cli > "$work/second-day"
cd "$work/src"
{
    echo '      program check_breakpoints'
    sed -n '/^      include/p' brkpt.for
    cat <<'FORTRAN'
      real mxint
      day = 2
      mon = 1
      year = 1
      open(13,file='points',status='old')
      call brkpt(4,mxint)
      print *, 'duration_s, prcp_m', stmdur, prcp
      end
FORTRAN
} > check.for
gfortran -std=legacy -o probe check.for brkpt.for
for last in "$(tail -n 1 ../second-day)" '0.75 3.6' '0.25 3.6' '0.75 5.6' '0.25 5.6'; do
    head -n 3 ../second-day > points
    echo "$last" >> points
    echo "Final point (h, mm) $last"
    ./probe
done
