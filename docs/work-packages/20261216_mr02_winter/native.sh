#!/usr/bin/env bash
# Copy the pinned generator statements and call unedited production STMTIM.
set -euo pipefail
forest=$(realpath "${1:-/workdir/wepp-forest}")
rev=b96bfced25b7388e930100693f5549df93375a99
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
for name in winter.for stmtim.for cclim.inc pmxhil.inc pmxpln.inc; do
    git -C "$forest" show "$rev:src/$name" > "$name"
done
cat > probe.for <<'EOF'
      program probe
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'cclim.inc'
      integer k(4),hour,rnhrs,snohrs
      real wnttim
      i=24
EOF
sed -n '207,227p;234,236p' winter.for >> probe.for
cat >> probe.for <<'EOF'
      print *, 'selected', wnttim
      if (wnttim.ne.23.) stop 1
      hrtemp=-0.5
      rst=-1.
      newsnw=100.
      rnhrs=0
      snohrs=0
      rans=0.
      do hour=1,24
      call stmtim(.003,10800.,hour,wnttim,rans,0.,rnhrs,snohrs,-.5)
      if(hrrain(hour).gt.0.) print *,hour,wnttim,hrrain(hour)
      enddo
      if(wnttim.ne.21.or.rnhrs.ne.3) stop 2
      end
EOF
PATH=/usr/bin:/bin:$PATH gfortran -std=legacy probe.for stmtim.for -o probe
./probe
