#!/usr/bin/env bash
# Compare the production SHEARS and YALIN operands with mr09_native_operands.
set -euo pipefail
forest=${1:?supply the path to a wepp-forest checkout}
revision=b96bfced25b7388e930100693f5549df93375a99
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$forest" archive "$revision" 'src/*.inc' src/{shears,yalin,shield}.for | tar -xf - -C "$work"
cd "$work/src"
{
    echo '      program probe'
    grep '^      include' shears.for
    grep -E '(pmxprt|cpart|ctcfrac).inc' yalin.for | grep -vFxf <(grep '^      include' shears.for)
    cat <<'FORTRAN'
      real qrate,grade,tau,tc
      iplane=1
      accgav=9.807
      wtdens=9807.
      kinvis=1.e-6
      msdens=1000.
      rwflag(1)=1
      width(1)=0.15
      rspace(1)=1.
      frcsol(1)=1.11
      frctrl(1)=1.11
      npart=5
      dia(1:5,1)=(/2.e-6,3.e-5,7.e-5,3.e-4,5.e-4/)
      spg(1:5)=(/2.6,2.65,1.8,1.6,2.65/)
      frac(1:5,1)=(/0.05,0.10,0.15,0.20,0.50/)
      sand(1,1)=0.4
      qrate=0.002
      grade=0.1
      call shears(qrate,grade,tau)
      call yalin(tau,tc)
      print *,width(1),tau,tc
      print *,tcf1(1:5,1)
      end
FORTRAN
} >probe.for
gfortran -std=legacy -o probe probe.for shears.for yalin.for shield.for
./probe
