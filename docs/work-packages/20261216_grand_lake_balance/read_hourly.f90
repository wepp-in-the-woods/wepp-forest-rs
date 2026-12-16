! Extract only the operands used by this one-hill channel fixture.
program read_hourly
  use hillslope_binary_pass_reader
  implicit none
  type(hbp_reader_status) :: status
  integer :: day, counts(4)
  real :: x(1,14), sed(5,1), fractions(5,1), components(27,1)
  logical :: active(1), hourly(1)
  call hbp_reader_open_paths(1,["H1.hbp"],status)
  if (.not.status%ok) error stop trim(status%message)
  do day=1,365
    call hbp_reader_load_next_day(counts(1),counts(2),counts(3),counts(4), &
      x(:,1),x(:,2),x(:,3),x(:,4),x(:,5),x(:,6),x(:,7),x(:,8),x(:,9),x(:,10), &
      x(:,11),x(:,12),sed,fractions,x(:,13),x(:,14),status,1,day,.true., &
      active,components,hourly,include_dry_profiles=.true.)
    if (.not.status%ok) error stop trim(status%message)
    if (.not.hourly(1).or.active(1)) error stop 'expected paired hourly profile'
    if (any(components(6:,1)/=0.).or.x(1,13)/=0.) error stop 'unexpected source'
    write(*,*) "HILL",day,x(1,5),x(1,7)+x(1,9),components(4:5,1)
  end do
end program
