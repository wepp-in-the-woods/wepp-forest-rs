program compare_surface
    use iso_fortran_env, only: dp => real64, iostat_end
    use forest_wq_surface
    use forest_wq_coupled, only: kinetics
    implicit none
    type(litter), allocatable, target :: sites(:)
    type(litter), pointer :: s
    type(composition) :: p
    real(dp) :: dry,n,activity,soil(3),expected(3),f,m(2),day(17)
    integer :: count,code,i,year,jd,ios,k
    character(512) :: line
    read(*,*) count,p
    allocate(sites(count))
    do
        read(*,'(a)',iostat=ios) line
        if (ios == iostat_end) exit
        if (ios /= 0) error stop 'invalid input'
        read(line,*) code
        select case(code)
        case(0)
            read(line,*) code,i,dry
            call add(sites(i),p,dry,dry*p%nitrogen,m)
        case(1)
            read(line,*) code,i,year,jd
            s => sites(i)
            day = 0
            day(1:2) = stock(s)
        case(2)
            read(line,*) code,activity,soil
        case(3)
            read(line,*) code,f
            call decay(s,f)
        case(4,6)
            read(line,*) code,f
            call withdraw(s,f,m)
            k = merge(7,9,code == 4)
            day(k:k+1) = day(k:k+1)+m
        case(5)
            read(line,*) code,dry
            call add(s,p,dry,dry*p%nitrogen,m)
            day(3:4) = day(3:4)+m
        case(7)
            read(line,*) code,expected
            call react(s,p,activity,soil(1),soil(2),soil(3),day(11:12),day(13),day(14),day(15),day(16),day(17))
            if (any(abs(soil-expected)>1.e-12_dp*max(1._dp,abs(expected)))) then
                print *,i,year,jd,soil,expected
                error stop 'top soil'
            end if
        case(8)
            read(line,*) code,dry,n
            call add(s,p,dry,n,day(5:6))
        case(9)
            write(*,'(3(i0,1x),*(es26.17e3,1x))') i,year,jd,day,s%fast,s%slow,s%pending, &
                s%live*kinetics%microbial_cn,s%live,s%unresolved,stock(s)
        case default
            error stop 'unknown event'
        end select
    end do
end program
