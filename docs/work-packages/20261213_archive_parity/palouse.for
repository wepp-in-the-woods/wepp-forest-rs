      program thaw
      implicit none
      include 'pmxhil.inc'
      include 'pmxnsl.inc'
      include 'pmxpln.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'cstruc.inc'
      include 'cwater.inc'
      include 'cwint.inc'
      include 'cflgfs.inc'
      include 'ccons.inc'
      include 'cpfrst.inc'
      include 'ctcurv.inc'
c     One exposed 10 mm cell. Inputs in m, m, m3/m3 and W/m2.
      integer cell
      real thickness,ice,theta,flux,dz
      read(*,*) cell,thickness,ice,theta,flux
      iplane=1
      nsl(1)=1
      dg(1,1)=0.1
      ul(1,1)=0.5*dg(1,1)
      solthk(1,1)=dg(1,1)
      nfine(1)=10
      flnbtm=10
      dz=dg(1,1)/nfine(1)
      bdcons(1,1)=1300.
      ksoilf=1.
      slsw(cell,1,1)=theta
      slsic(cell,1,1)=ice
      slfsd(cell,1,1)=thickness
      fgfrst(cell,1,1)=1
      if (thickness.lt.dz) fgfrst(cell,1,1)=2
      frdp(1)=dz*(cell-1)+thickness
      frzflg=3
      if (cell.eq.1) then
        surtmp(1)=flux*(0.005/1.75)
        call mlttp(1)
        flux=qhtout
      else
        qdry=flux
        call mltbtm(1)
      endif
      write(*,*) flux*3600.,slfsd(cell,1,1),slsic(cell,1,1),
     1    slsw(cell,1,1),watpdg(1)+watbtm(1)
      end
