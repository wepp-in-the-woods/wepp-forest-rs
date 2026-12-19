#!/bin/sh
# Run the original annual P calculation in isolation, with identical carrier inputs.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "${1:-../wepp-forest}" archive 21b838a04a0ed49670af828da7b14c86168bd9b6 \
    src/annchn.for src/enrcmp.for 'src/*.inc' | tar -x -C "$tmp"
cd "$tmp/src"
{
    echo '      program checkp'
    grep '^      include ' annchn.for
    cat <<'FORTRAN'
      nhill=1
      nelmt=1
      watsum=1
      nruny=0
      wsarea(1)=92690.
      read(*,*) tmpsrp(1),tmpslfp(1),tmpbfp(1),tmpscp(1)
      read(*,*) hroy(1),sbrfty(1),hbfy(1),hsedy(1)
      open(38,status="scratch")
      inpart=5
      iyear=1
      call annchn(inpart,iyear,irain,rtotal,ipts,rlength,ix)
      print *,hsrp(1),hpp(1)
      end
FORTRAN
} > checkp.for
gfortran -std=legacy -fno-align-commons -mcmodel=medium -finit-local-zero \
    -o checkp checkp.for annchn.for enrcmp.for
for fluxes in '1000 500 200 1000' '3398.627685547 5180.199189663 0 16324.685988173838'
do
    printf '0.003 0.004 0.005 1000\n%s\n' "$fluxes" | ./checkp
done
