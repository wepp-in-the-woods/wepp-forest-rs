#!/usr/bin/env bash
# Matched operands for the unmodified production routines in scratch.
set -euo pipefail
forest=${1:?supply path to Forest checkout}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$forest" archive b96bfced25b7388e930100693f5549df93375a99 'src/*.inc' src/{irrig,furrun}.for | tar -xf - -C "$work"
cd "$work/src"
{
    echo '      program probe'
    grep '^      include' irrig.for
    cat <<'FORTRAN'
      integer crops(mxplan)
      real pmax,rmax
      nplane=1
      irsyst=1
      irschd(1)=2
      iplane=1
      ifsver=95.7
      imodel=1
      sdate=150
      irday(1)=150
      iryr(1)=1
      open(14,status='scratch')
      write(14,*) 1.e-7,0.020,1.
      write(14,*) 1,0,0
      rewind(14)
      call irrig(1,crops,pmax,rmax)
      print *,sdate,irdur,irdept(1)
      sdate=151
      call irrig(1,crops,pmax,rmax)
      print *,sdate,irdur,irdept(1)
      call tail
      end
      subroutine deplet
      stop 1
      end
      subroutine furrow
      stop 2
      end
      subroutine tail
FORTRAN
    grep '^      include' furrun.for
    cat <<'FORTRAN'
      integer flag,imax
      real pmax,rmax
      nplane=1
      iplane=1
      irofe=1
      srg=1
      surge=1
      imax=xsteps
      efflen(1)=135.9
      slplen(1)=135.9
      spavz=0.65
      qspply(1)=0.003
      tstart(1)=82800.
      tend(1)=86400.
      xpostn(xsteps)=135.9
c     Integral-equivalent infiltration. Collapse the quadrature onto
c     the final panel to isolate the FURRUN division and duration.
      infltr(:,2)=(0.003*3600.-0.006182743*135.9*1.2)/135.9
      tadvan(xsteps)=84850.4375
      trec(xsteps)=tadvan(xsteps)+2173.734375
      call furrun(xsteps,1.2,imax,pmax,rmax,flag)
      print *,irapld(1),infvlm(1),runoff(1),peakro(1),effdrn(1)
      end
FORTRAN
} >probe.for
gfortran -std=legacy -o probe probe.for furrun.for irrig.for
./probe
