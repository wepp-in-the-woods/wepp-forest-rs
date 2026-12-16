#!/usr/bin/env bash
# Unmodified production routines, unit length and alpha, 60 minute endpoints.
set -euo pipefail
forest=${1:?supply the path to a wepp-forest checkout}
revision=b96bfced25b7388e930100693f5549df93375a99
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$forest" archive "$revision" 'src/*.inc' src/{grna,newton,reid,depsto,qinf}.for |
    tar -xf - -C "$work"
cd "$work/src"
{
    echo '      program probe'
    sed -n '/^      include .*pmxelm/,/^      include .*ccntour/p' grna.for | grep -v '^c'
    cat <<'FORTRAN'
      integer j,i
      real q
      iplane=1
      nowcrp=1
      ul(1:2,1)=1.
      st(1:2,1)=0.
      frzw(1:2,1)=0.
      slplen(1)=1.
      efflen(1)=1.
      sscmin(1)=0.
      iuprun(1)=0
      contrs(1,1)=0
      wmelt(1)=0.
      aveks(1)=1.e-6
      nf=61
      dur=3600.
      rr(1)=0.
      tr(1)=0.
      r(1:nf)=0.080/3600.
      do i=2,nf
        tr(i)=(i-1)*60.
        rr(i)=rr(i-1)+60.*r(i-1)
      enddo
      print *, "case, time_s, excess_m, ff_m, final_q_m"
      do j=1,3
        avesm(1)=merge(0.01,0.,j.eq.1)
        aveksm=aveks(1)*avesm(1)
        avedep=merge(0.001,0.,j.eq.3)
        call grna(nowcrp,aveksm,avedep,nstemp,tf,re,effdrr,durre)
        q=runoff(1)
        call qinf(1.5,1.,1.,aveks(1),durre,f(nstemp-1),q)
        do i=1,nstemp
          if(tf(i).eq.1800.or.tf(i).eq.1860.or.tf(i).eq.3600)
     1    print *,j,tf(i),merge(runoff(1),recum(i)-avedep,
     2    i.eq.nstemp),ff(i),q
        enddo
      enddo
      end
FORTRAN
} > probe.for
# The steady store is full at both intermediate samples. Use GRNA's
# actual post-DEPSTO runoff and terminal FF for the final one.
gfortran -O2 -o probe probe.for grna.for newton.for reid.for depsto.for qinf.for
./probe
