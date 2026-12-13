! Single N-only addition to DSSAT PARTIT_C. No other DSSAT code is linked.
module ModuleDefs
  implicit none
  integer, parameter :: NL=1, NELEM=3, N=1
end module

program partition_probe
  use ModuleDefs
  implicit none
  integer :: layer
  real :: mineral, depth, carbon, nitrogen, lignin
  real :: aminrl(NL,3), cedam(3), cestr(3), dlayr(NL), frdae(3)
  real :: frlres(0:NL), resc(0:NL), resce(0:NL,3), rese(0:NL,3)
  real :: ligc(0:NL), metc(0:NL), mete(0:NL,3), strc(0:NL), stre(0:NL,3), immob(0:NL,NELEM)
  logical :: added, capped

  read(*,*) layer, mineral, depth, carbon, nitrogen, lignin
  aminrl = 0.
  aminrl(1,N) = mineral
  dlayr = depth
  frlres = 0.
  frlres(layer) = lignin
  resc = 0.
  resc(layer) = carbon
  resce = 0.
  resce(layer,N) = carbon / nitrogen
  rese = 0.
  ligc = 0.
  metc = 0.
  mete = 0.
  strc = 0.
  stre = 0.
  immob = 0.
  ! N parameters from Data/StandardData/SOMFX048.SDA.
  cedam = 15.
  cestr = 150.
  frdae = .02
  call PARTIT_C(aminrl, cedam, cestr, dlayr, frdae, frlres, .85, .013, layer, 1, &
                resc, resce, 1000., ligc, metc, mete, strc, stre, immob, rese, added, capped)
  write(*,*) immob(layer,N), metc(layer), strc(layer), ligc(layer), mete(layer,N), stre(layer,N)
end program
