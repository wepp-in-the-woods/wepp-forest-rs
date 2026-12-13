      program sprinkler
c     P2 year 1, day 180. Run with the production Forest DISAG.
      implicit none
      include 'pmxelm.inc'
      include 'pmxhil.inc'
      include 'pmxpln.inc'
      include 'pmxnsl.inc'
      include 'pmxtil.inc'
      include 'pmxtls.inc'
      include 'cdiss1.inc'
      include 'cdiss2.inc'
      include 'cdiss3.inc'
      include 'chydrol.inc'
      include 'cirriga.inc'
      include 'cirspri.inc'
      include 'cstruc.inc'
      include 'cupdate.inc'
      include 'cwint.inc'
      include 'cxmxint.inc'
      integer k,j
      double precision supplied,integral,depth
      logical failed
      failed = .false.
      iplane = 1
      year = 1
      sdate = 180
      do k=1,3
        rain(1) = 0.0003
        irdept(1) = 0.025
        irint(1) = 0.000005
        if (k.eq.1) then
          irdept(1) = 0.
          irint(1) = 0.
        endif
        if (k.eq.2) rain(1) = 0.
        irdur = 0.
        if (irint(1).gt.0.) irdur = irdept(1)/irint(1)
        wmelt(1) = 0.
        stmdur = 26172.
        avrint = rain(1)/stmdur
        timep = 0.01
        ip = 11.01
        xmxint(1) = ip*avrint
        supplied = 1000.d0*(dble(rain(1))+dble(irdept(1)))
        call disag(1.)
        integral = 0.d0
        do j=1,ninten(1)-1
          depth = 1000.d0*dble(intsty(j))*
     1            (dble(timem(j+1))-dble(timem(j)))
          integral = integral+depth
        enddo
        write(*,'(i2,3f14.6)') k,supplied,integral,depth
        if (.not.(abs(integral-supplied).lt.1.d-4))
     1    failed = .true.
      enddo
      if (failed) error stop 'DISAG water conservation'
      end
