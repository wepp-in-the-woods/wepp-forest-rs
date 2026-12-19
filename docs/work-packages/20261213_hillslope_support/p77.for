      program palouse77
c     P77 1995 day 12 hour 6. OFE 1, second slope interval.
c     Input from the complete Rust history, rounded to native REAL.
c     Compile against the production EROD and DEPOS routines.
      implicit none
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'cdist1.inc'
      include 'cends1.inc'
      include 'cerdva1.inc'
      include 'cinfco1.inc'
      include 'cstruc.inc'
      real a,b,du,phi,theta,xu,xl,dl,out,xb,depcap,start,supply
      integer i,ilast,ndep
      iplane=1
      do i=1,101
        xinput(i,1)=real(i-1)*0.01
      enddo
      ilast=45
      xu=0.4444
      xl=0.8888
      a=0.6680456435124407
      b=0.7849068783215851
      ktrato=1.
      phi=100000.
      theta=1.5808133237099344
      qostar=0.
      out=0.4748599592302383
      start=out
      dl=0.
c     ROUTE label 110. Stress remains below the critical shear.
      call erod(xu,xl,a,b,0.,a,b,0.,0.,973.1965072416125,theta,
     1          phi,ilast,dl,out,xb,ndep)
      if(ndep.eq.0) stop 2
      write(*,*) 'onset x, load',xb,out
c     ROUTE label 160, wet boundary at zero inflow.
      du=real(dble(phi)*(dble(depcap(a,b,0.,xb))-out)/xb)
      supply=out+theta*(xl-xb)
      call depos(xb,xl,du,a,b,0.,phi,theta,ilast,dl,out)
      write(*,*) 'rate, load, supply',dl,out,supply
      write(*,*) 'whole segment supply',start+theta*(xl-xu)
      if(out.gt.supply) stop 1
      end
