c     Fractious Injustice P144, 2009/353 hour 22.
c     State after surface thaw and before bottom thaw.
      program empty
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
      iplane=1
      nsl(1)=1
      nfine(1)=10
      flnbtm=10
      dg(1,1)=0.1
      solthk(1,1)=0.1
      bdcons(1,1)=1300.
      ksoilf=1.
      thetdr(1,1)=0.134
      ul(1,1)=(0.520894170-thetdr(1,1))*dg(1,1)
      frzflg=3
      frdp(1)=1.25098298e-3
      qdry=6.24087811
      fgfrst(1,1,1)=0
      slsic(1,1,1)=0.
      slfsd(1,1,1)=0.
      slsw(1,1,1)=0.111082487
      watpdg(1)=1.10338919e-3
      nwfrzz(1,1)=1.05734536e-4
      frozen(1,1)=1.95834343e-3
      call mltbtm(22)
      write(*,*) nwfrzz(1,1),frozen(1,1),slsw(1,1,1),watpdg(1)
      if(nwfrzz(1,1).lt.0..or.frozen(1,1).lt.0.) stop 1
      end
