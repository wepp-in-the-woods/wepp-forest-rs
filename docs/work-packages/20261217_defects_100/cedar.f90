! Matched Cedar 298 segment from 1993 day 341, OFE 3 hour 19.
! Link the unmodified DEPEND file and the DEPVAL and DEPEM1 routines.
program cedar
  implicit none
  real, external :: depbis, depend
  real, parameter :: xu=0.1999, xl=0.3001, q=0., a=5.4129414383785175, b=-0.28680543359105826
  real, parameter :: k=0.0032008892103700276, phi=1448.219770225785, theta=0.005472332358138918
  real, parameter :: du=-0.0029248326237793255
  real :: x
  real(8) :: rate, deriv, entering, leaving, supply
  character(12) :: mode
  call get_command_argument(1,mode)
  if (mode == 'depend') then
    x=depend(xu,xl,a,b,du,phi,theta,k,q)
  else
    x=depbis(xu,xl,a,b,du,phi,theta,k,q)
  endif
  call depval(xu,x,a,b,phi,theta,du,k,q,rate,deriv,.true.)
  entering=capacity(xu)-dble(du)*xu/phi
  supply=entering+dble(theta)*(dble(x)-xu)
  leaving=capacity(x)-rate*x/phi
  print '(a,5es24.15)', 'x, rate, supply, exit, excess ',x,rate,supply,leaving,leaving-supply
contains
  real(8) function capacity(v)
    real, intent(in) :: v
    capacity=dble(k)*v*(dble(a)*v+b)
  end function
end program
