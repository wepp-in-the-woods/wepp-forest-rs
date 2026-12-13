! Port of src/continuous/wq/surface.rs. Pairs are C and N in kg/ha.
module forest_wq_surface
    use iso_fortran_env, only: dp => real64
    use forest_wq_coupled, only: kinetics, coupled_supply
    implicit none
    private
    public :: litter, composition, stock, add, withdraw, decay, react
    type composition
        real(dp) :: carbon, nitrogen, fast_c, fast_n, rate
    end type
    type litter
        real(dp) :: fast(2)=0, slow(2)=0, pending(2)=0, live=0, unresolved=0
    end type
contains
    function stock(s) result(total)
        type(litter), intent(in) :: s
        real(dp) :: total(2)
        total = s%fast+s%slow+s%pending+[s%live*kinetics%microbial_cn+s%unresolved,s%live]
    end function

    subroutine add(s,p,dry,n,mass)
        type(litter), intent(inout) :: s
        type(composition), intent(in) :: p
        real(dp), intent(in) :: dry,n
        real(dp), intent(out) :: mass(2)
        real(dp) :: fast(2)
        mass = [dry*p%carbon,n]
        fast = mass*[p%fast_c,p%fast_n]
        s%fast = s%fast+fast
        s%slow = s%slow+(mass-fast)
    end subroutine

    subroutine withdraw(s,f,mass)
        type(litter), intent(inout) :: s
        real(dp), intent(in) :: f
        real(dp), intent(out) :: mass(2)
        real(dp) :: fast(2),slow(2)
        fast = s%fast*f
        slow = s%slow*f
        s%fast = s%fast-fast
        s%slow = s%slow-slow
        mass = fast+slow
    end subroutine

    subroutine decay(s,f)
        type(litter), intent(inout) :: s
        real(dp), intent(in) :: f
        real(dp) :: loss,rest,fast(2),slow(2)
        if (f == 0) return
        loss = (s%fast(1)+s%slow(1))*f
        fast = s%fast
        if (loss < s%fast(1)) fast = s%fast*(loss/s%fast(1))
        rest = max(0._dp,loss-fast(1))
        slow = s%slow
        if (f /= 1 .and. rest < s%slow(1)) slow = s%slow*(rest/s%slow(1))
        s%fast = s%fast-fast
        s%slow = s%slow-slow
        s%pending = s%pending+fast+slow
    end subroutine

    subroutine react(s,p,activity,no3,nh4,active,processed,mineral,credit,uptake,turnover,respired)
        type(litter), intent(inout) :: s
        type(composition), intent(in) :: p
        real(dp), intent(in) :: activity
        real(dp), intent(inout) :: no3,nh4,active
        real(dp), intent(out) :: processed(2),mineral,credit,uptake,turnover,respired
        real(dp) :: supplied3,supplied4,demand,take3,take4
        processed=0
        mineral=0
        credit=0
        uptake=0
        turnover=0
        respired=0
        if (activity <= 0) return
        processed = s%pending
        s%pending = 0
        turnover = p%rate*activity*s%live
        call coupled_supply(processed(2),turnover,supplied3,supplied4)
        mineral = supplied3+supplied4
        credit = kinetics%fresh_retained*processed(2)+(1-kinetics%turnover_return)*turnover
        no3 = no3+supplied3
        nh4 = nh4+supplied4
        demand = kinetics%efficiency*processed(1)/kinetics%microbial_cn
        take4 = min(demand,nh4)
        take3 = min(demand-take4,no3)
        uptake = take3+take4
        respired = max(0._dp,processed(1)-kinetics%microbial_cn*uptake)
        s%live = (s%live-turnover)+uptake
        s%unresolved = s%unresolved+turnover*kinetics%microbial_cn
        active = active+credit
        no3 = no3-take3
        nh4 = nh4-take4
    end subroutine
end module
