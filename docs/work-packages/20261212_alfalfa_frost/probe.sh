#!/usr/bin/env bash
# Run the original liquid and ice accounting blocks on one recorded profile.
set -eu
pkg=$(cd "$(dirname "$0")" && pwd)
src=$1/src/watbal_hourly.for
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
cat <<'FOR'
      program probe
      integer iplane,nsl(1),i
      real dg(10,1),thetdr(10,1),frozen(10,1),frzw(10,1)
      real st(10,1),soilw(10,1),soilf(10,1),frdp(1),watcon(1)
      real frozwt,liquid(10),ice(10)
      iplane=1
      nsl=10
      read(*,*) frdp
      do i=1,10
        read(*,*) dg(i,1),thetdr(i,1),frozen(i,1),frzw(i,1),
     1            st(i,1),liquid(i),ice(i)
      enddo
FOR
sed -n '/^        do 90 i = 1, nsl(iplane)/,/^   90   continue/p' "$src" |
    sed '1i\        watcon(iplane) = 0.0'
sed -n '/^      frozwt = 0.0/,/^      endif/p' "$src"
cat <<'FOR'
      if(maxval(abs(soilw(:,1)-liquid)).gt.1.e-8) stop 1
      print *, 'ice, total (mm)',frozwt*1000.,
     1 (watcon(1)+frozwt)*1000.
      print *, 'fine ice, expected total (mm)',sum(ice)*1000.,
     1 (sum(dble(liquid))+sum(dble(ice)))*1000.d0
      if(abs(frozwt-sum(ice)).gt.1.e-9) stop 2
      end
FOR
} > "$tmp/probe.for"
gfortran -fcheck=all "$tmp/probe.for" -o "$tmp/probe"
"$tmp/probe" < "$pkg/stock.txt"
