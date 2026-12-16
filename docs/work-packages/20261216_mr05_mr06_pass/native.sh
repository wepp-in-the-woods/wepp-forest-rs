#!/usr/bin/env bash
# Compile only the WSHPAS admission statements with the same REAL inputs.
set -euo pipefail
forest=$(realpath "${1:-/workdir/wepp-forest}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
git -C "$forest" show b96bfced25b7388e930100693f5549df93375a99:src/wshpas.for > wshpas.for
cat > probe.for <<'EOF'
      program probe
      implicit none
      integer nplane,i
      real runoff(1),sbrunf(1),slplen(1),fwidth(1),sbrunv(1)
      real drainq(1),surface(10),lateral(10)
      character*8 event(1)
      nplane=1
      slplen=100.
      fwidth=10.
      surface=(/.0015,.00075,.00075,0.,0.,0.,.0015,
     1 nearest(.001,-1.),.001,nearest(.001,1.)/)
      lateral=(/0.,0.,0.,.012,.006,.006,.006,0.,0.,0./)
      do i=1,10
        runoff=surface(i)
        sbrunf=lateral(i)/1000.
        drainq=0.
        if(i.eq.6) drainq=.002/1000.
        sbrunv=0.
EOF
sed -n '170,181p;260,265p;272,273p;278,284p;292,294p;299p' wshpas.for >> probe.for
cat >> probe.for <<'EOF'
        print *,i,runoff,sbrunv,drainq,event
        if(i.eq.1.or.i.eq.7.or.i.ge.9) then
          if(event(1).ne.'EVENT') stop 1
        else if(i.eq.4.or.i.eq.6) then
          if(event(1).ne.'SUBEVENT') stop 2
        else
          if(event(1).ne.'NO EVENT') stop 3
        endif
      enddo
      end
EOF
PATH=/usr/bin:/bin:$PATH gfortran -std=legacy probe.for -o probe
./probe
