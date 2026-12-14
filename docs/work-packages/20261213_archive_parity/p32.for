c     Mallorca P32 year 18 day 269. Match the load recorded at
c     x=0.81 then cross capacity before the x=0.8125 slope break.
      program p32
      implicit none
      include 'pmxpln.inc'
      include 'cdist1.inc'
      include 'cends1.inc'
      include 'cinfco1.inc'
      include 'cstruc.inc'
      real xb,xe,a,b,supply,dl,ldlast,xdbeg,initial
      integer ilast,ndep,i,j
      iplane=1
      do i=1,101
        xinput(i,1)=real(i-1)/100.
      enddo
      qostar=0.
      ktrato=0.786391199
      xb=0.8
      a=-59.4732666
      b=48.5078812
      supply=0.258643776
      initial=0.165997386-supply*(0.81-xb)
      do j=1,2
        xe=0.8125
        if(j.eq.2) xe=0.82
        ilast=81
        ldlast=initial
        dl=0.
        call erod(xb,xe,a,b,0.,a,b,0.,0.,2.55065966,
     1       supply,19.8152065,ilast,dl,ldlast,xdbeg,ndep)
        write(*,*) xe,ilast,ndep,xdbeg,ldlast,dl
        if(ilast.ne.82.or.ndep.ne.1.or.dl.ne.0.) stop 1
        if(abs(ldlast-(initial+supply*(xdbeg-xb))).gt.
     1       epsilon(ldlast)) stop 2
      enddo
      end
