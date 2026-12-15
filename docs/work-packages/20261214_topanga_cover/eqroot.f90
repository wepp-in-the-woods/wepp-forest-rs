! Link to the unmodified Forest eqroot_hill.o for identical REAL operands.
program probe
  implicit none
  integer :: err, i, j
  real :: a, u, boundary
  real, parameter :: branches(*) = [0.06, 0.2, 0.5, 0.94]
  do j=1,size(branches)
    boundary = branches(j)
    do i=-1,1
      a = boundary
      if (i /= 0) a = nearest(boundary,real(i))
      call eqroot(a,err,u)
      if (err /= 0) error stop
      print '(2(es24.16,1x),z8.8)',a,u,transfer(u,0)
    end do
  end do
end program
