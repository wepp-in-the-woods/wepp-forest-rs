      program thaw
      implicit none
      include 'pmxtil.inc'
      include 'pmxtls.inc'
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'pmxnsl.inc'
      include 'cstruc.inc'
      include 'cwint.inc'
      include 'cflgfs.inc'
      include 'cpfrst.inc'
      include 'cwater.inc'
      include 'ccons.inc'
      real crossing
      iplane=1
      nsl(1)=1
      dg(1,1)=0.1
      solthk(1,1)=0.1
      nfine(1)=10
      flnbtm=10
      bdcons(1,1)=1200.
      ksoilf=1.
      resdep(1)=0.00537146302
      surtmp(13)=8.82621574
      thdp(1)=0.00774303265
      frdp(1)=0.02
      slsw(1,1,1)=0.259235233
      slfsd(1,1,1)=0.00225696689
      read(*,*) slsic(1,1,1)
      fgfrst(1,1,1)=3
      slsw(2,1,1)=0.254438132
      slfsd(2,1,1)=0.01
      slsic(2,1,1)=0.00231112028
      fgfrst(2,1,1)=1
      call mlttp(13)
      crossing=qoutdm
      write(*,*) 'crossing',slsw(1,1,1),crossing,qhtout,
     1 slsic(2,1,1)*1000.
c     Replay just the second flux with its full incoming ice.
      thdp(1)=0.01
      slsw(2,1,1)=0.254438132
      slfsd(2,1,1)=0.01
      slsic(2,1,1)=0.00231112028
      fgfrst(2,1,1)=1
      call mlttp(13)
      write(*,*) 'fresh',qoutdm,qhtout
      if (abs(crossing-qoutdm).gt.5.e-8) stop 2
      end
