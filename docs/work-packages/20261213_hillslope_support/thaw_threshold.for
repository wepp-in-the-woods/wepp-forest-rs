c     Match Rust thaw_front at the exact 1 mm partial retreat.
c     One hour, 33801.5 J/m2 at either edge of a frozen layer.
      program threshold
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
      integer j,edge,cell
      real dz,stock,held,energy
      energy=33801.5
      iplane=1
      nsl(1)=1
      dg(1,1)=0.1
      solthk(1,1)=dg(1,1)
      nfine(1)=10
      flnbtm=10
      dz=dg(1,1)/nfine(1)
      bdcons(1,1)=1200.
      ksoilf=1.
      resdep(1)=0.00360364793
      do edge=1,2
         frdp(1)=0.1
         thdp(1)=0.
         frzflg=3
         watpdg(1)=0.
         watbtm(1)=0.
         nwfrzz(1,1)=0.
         do j=1,10
            slsw(j,1,1)=0.096
            slsic(j,1,1)=0.001009
            slfsd(j,1,1)=dz
            fgfrst(j,1,1)=1
         enddo
         if(energy/(3.35e8*slsic(1,1,1))*dz.ne.0.001)stop 1
         if(edge.eq.1)then
            cell=1
            surtmp(1)=0.703541577
            call mlttp(1)
            if(qhtout*3600.ne.energy)stop 2
            held=watpdg(1)
         else
            cell=10
            qdry=energy/3600.
            call mltbtm(1)
            held=watbtm(1)
         endif
         stock=slsic(cell,1,1)+held
         write(*,*) cell,slfsd(cell,1,1),slsic(cell,1,1),held
         if(abs(stock-0.001009).gt.1.e-9)stop 3
         if(slfsd(cell,1,1).ne.dz)stop 4
         if(held.ne.0.001009*0.1)stop 5
      enddo
      end
