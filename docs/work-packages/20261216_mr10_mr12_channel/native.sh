#!/usr/bin/env bash
# Matched 600 s source and Grand Lake reach. Compile only archived objects.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "${1:?Forest checkout}" archive b96bfced25b7388e930100693f5549df93375a99 src tests/native/mc_reference_driver.for | tar -x -C "$work"
cd "$work"
sed -n '/^      include /p; /integer pcase,pday/q' tests/native/mc_reference_driver.for > common.inc
sed '/^      integer jday/a\      real rates(0:144),source
/^      open(78/,$d' "$pkg/../20261216_grand_lake_balance/route.for" > probe.for
cat >> probe.for <<'FOR'
      sdate=1
      watdur(1)=3600.
      mixused(1)=.false.
      do jday=-1,1
        source=1.e-6
        if(jday.ne.0) source=nearest(source,real(jday))
        tmppkr(1)=source/3600.
        rates=0.
        call chrqin(source,rates,1,3)
        write(*,*) 'storm',source,sum(dble(rates))*600.
      enddo
      do jday=1,24,23
        mixused(1)=.true.
        mixdata(:,1)=0.
        mixdata(3,1)=36.
        mixdata(3+jday,1)=1.
        rates=0.
        call chrqin(36.,rates,1,3)
        write(*,*) 'hour,first,last',jday,
     1    sum(dble(rates(1:6)))*600.,sum(dble(rates(139:144)))*600.
      enddo
      mixused(1)=.false.
      tmpvol(1)=36.
      tmppkr(1)=0.01
      rvotop(2)=36.
      rvolon(2)=36.
      call wshchr
      write(*,*) 'opening,closing,outflow,residual',sinit(1),
     1  sfnl(1),runvol(2),36.-runvol(2)-sfnl(1)+sinit(1)
      end
FOR
gfortran -O2 -fno-align-commons -mcmodel=medium -ffixed-form -ffixed-line-length-72 \
    -finit-local-zero -ffpe-trap=invalid,zero,overflow -I. -Isrc probe.for \
    src/{wshchr,wshcqi,chrstate,chrqin,mixpass,eqroot,mann,wepp_observe}.for \
    -no-pie -o probe
./probe
