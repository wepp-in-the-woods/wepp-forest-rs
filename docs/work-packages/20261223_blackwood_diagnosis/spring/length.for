c     Compile beside unmodified Forest dac3c950 src/xinflo.for.
      program drycheck
      implicit none
      include 'includes.inc'
      integer hill, ios
      iplane = 6
      itype(1,iplane) = 1
      conseq(1,iplane) = 0
      irsyst = 0
      irofe = 0
      lanuse(iplane) = 1
      rspace(iplane) = 2.
      avgslp(iplane) = 0.32575
      nslpts(iplane) = 2
      a(2,iplane) = 0.14581735
      b(2,iplane) = 0.92709135
      peakro(iplane) = 0.
   10 read(*,*,iostat=ios) hill,slplen(iplane),qout
      if (ios.ne.0) stop
      efflen(iplane) = slplen(iplane)
      call xinflo(1)
      if (qin.le.0.or.qout.ne.0.or.qostar.ne.-1.) stop 1
      write(*,*) hill,slplen(iplane),qostar
      goto 10
      end
