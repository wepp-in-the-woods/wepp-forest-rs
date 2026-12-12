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
      iplane=1
      nsl(1)=1
      dg(1,1)=0.1
      solthk(1,1)=0.1
      nfine(1)=10
      flnbtm=10
      bdcons(1,1)=1200.
      ksoilf=1.
      resdep(1)=0.00541908201
      surtmp(10)=15.1642628
      thdp(1)=0.
      frdp(1)=0.01506095961
      slsw(1,1,1)=0.131873339
      slfsd(1,1,1)=0.01
      slsic(1,1,1)=0.000880677602
      fgfrst(1,1,1)=1
      slsw(2,1,1)=0.152819306
      slfsd(2,1,1)=0.00506095961
      slsic(2,1,1)=0.000673222006
      fgfrst(2,1,1)=2
      call mlttp(10)
      write(*,*) qoutdm,qhtout,slsic(2,1,1)*1000.
      if (slsic(1,1,1).ne.0.) stop 1
      if (abs(slsic(2,1,1)*1000.-0.14336183).gt.1.e-5) stop 2
      end
