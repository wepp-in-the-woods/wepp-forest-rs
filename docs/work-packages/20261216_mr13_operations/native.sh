#!/usr/bin/env bash
# Run the unmodified Forest assembly's production routines in a scratch tree.
set -euo pipefail
root=${1:?supply a new scratch directory}
mkdir -p "$root/forest"
git -C /workdir/wepp-forest archive b96bfced25b7388e930100693f5549df93375a99 src tools | tar -xC "$root/forest"
bash "$root/forest/tools/build_wepp_wq_library.sh" /workdir/WEPP-WQ "$root/lib"
cd "$root/lib"
cat > probe.f90 <<'F90'
program matched
use parm
implicit none
verbose=.false.
iofe=1
numofe=1
numsl=1
mxnp=1
allocate(pstflg(1),soilwaterst(1,1),sol_kp(1,1,1),drybulkdensity(1,1),soilthickness(1,1))
allocate(verticalflow(1,1),lateralflow(1,1),surfaceflow(1),percop(1),wsol(1))
allocate(sol_pst(1,1,1),mobilepesticide(1,1,1),runoffpesticide(1,1))
allocate(verticalpesticide(1,1,1),lateralpesticide(1,1,1),tiledrainpesticide(1,1),tiledrainflow(1))
allocate(sedimentpesticide(1,1),enrichmentratio(1),sedimentyieldofe(1),areaofe(1))
pstflg=1
soilwaterst=50.
sol_kp=1.
drybulkdensity=1.5
soilthickness=100.
verticalflow=0.
lateralflow=0.
tiledrainflow=0.
surfaceflow=0.15478964
percop=0.5
wsol=1.
sol_pst=6.
call computeSolublePesticideTransport
print *, "dissolved kg/ha, remaining",runoffpesticide,sol_pst
if (abs(runoffpesticide(1,1)-0.005*surfaceflow(1)) > epsilon(1.)*0.001) error stop
sol_pst=6.
enrichmentratio=1.
areaofe=1.
sedimentyieldofe=100.
call computeSedimentPesticideTransport
print *, "attached kg/ha, remaining",sedimentpesticide,sol_pst
if (abs(sedimentpesticide(1,1)-0.3) > epsilon(1.)) error stop
end program
F90
/usr/bin/gfortran -fcheck=all probe.f90 libweppwq.a -o probe
./probe
