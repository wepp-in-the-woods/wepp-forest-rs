      program front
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
      include 'csaxp.inc'
      include 'cwater.inc'
      include 'ccons.inc'
      real depth,theta
      read(*,*) depth,theta,surtmp(1),qdry
      iplane=1
      nsl(1)=1
      dg(1,1)=0.1
      solthk(1,1)=0.1
      nfine(1)=10
      bdcons(1,1)=1200.
      thetdr(1,1)=0.096
      ksoilf=1.
      kftill=1.75
      kfutil=2.1
      tilld(1)=0.2
      frzflg=1
      lnfrst=1
      flnfrs=1
      frdp(1)=depth
      slsw(1:10,1,1)=theta
      slfsd(1,1,1)=depth
      slsic(1,1,1)=depth*theta
      if (depth.gt.0.) fgfrst(1,1,1)=2
c     No migration. SAXFUN returns a nonpositive water potential.
      saxpor(1,1)=0.5
      saxfc(1,1)=0.25
      saxwp(1,1)=0.096
c     FROSTN_HOUR applies a half-cell minimum to the starting path.
      dmfrsn=0.
      qoutdm=max(depth,0.005)/kftill
      call frzng(1)
      write(*,*) qoutdm,qhtout,sum(slfsd(1:10,1,1)),qwet
      if (abs(qoutdm-0.01/kftill).gt.1.e-8) stop 2
      end
