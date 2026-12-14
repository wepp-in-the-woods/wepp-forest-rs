c     COVCAL with the P126 areas and standing cover, 2020/032.
c     One equivalent pool holds each summed area at unit CF.
      program p126
      implicit none
      include 'pmxcrp.inc'
      include 'pmxcut.inc'
      include 'pmxnsl.inc'
      include 'pmxpln.inc'
      include 'pmxres.inc'
      include 'pmxtil.inc'
      include 'pmxtls.inc'
      include 'pntype.inc'
      include 'ccover.inc'
      include 'ccrpout.inc'
      include 'ccrpvr1.inc'
      include 'ccrpvr2.inc'
      include 'ccrpvr5.inc'
      include 'cperen.inc'
      include 'cridge.inc'
      include 'cends4.inc'
      integer iresd(mxres,mxplan),iplane
      iplane=1
      iresd=0
      iresd(1,1)=1
      cf(1)=1.
      rmagt(1)=1.
      srmhav(1)=1.
      basmat(1)=4.66200028e-4
      rigrm(1,1)=5.39858294
      rilrm(1,1)=5.39858294
      rspace(1)=1.
      width(1)=6.72533289e-2
      call covcal(iresd,iplane)
      write(*,*) inrcov(1),rilcov(1),rescov(1)
      if (rescov(1).ne.0.995943189) stop 1
      end
