c     Mallorca P56 year 18 day 269. First active EROD reach
c     entirely between adjacent reporting stations.
      program p56
      implicit none
      include 'pmxpln.inc'
      include 'cdist1.inc'
      include 'cends1.inc'
      include 'cinfco1.inc'
      include 'cstruc.inc'
      real xb,xe,a,b,eta,tauc,dl,ldlast,xdbeg
      integer ilast,ndep,i
      iplane=1
      do i=1,101
        xinput(i,1)=real(i-1)/100.
      enddo
      qostar=0.
      ktrato=0.910482407
      ilast=34
      xb=0.330900013
      xe=0.338099986
      a=-53.0400391
      b=19.4120293
      eta=0.0108490884
      tauc=0.369251847
      ldlast=3.59564001e-4
      dl=0.
      call erod(xb,xe,a,b,0.,a,b,0.,eta,tauc,0.,38.7542686,
     1          ilast,dl,ldlast,xdbeg,ndep)
      write(*,*) ilast,ndep,ldlast,dl
      if(ilast.ne.34.or.ndep.ne.0.or.ldlast.le.3.59564001e-4)
     1   stop 1
      end
