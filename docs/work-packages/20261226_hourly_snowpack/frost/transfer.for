c     Supply one captured soil profile to unmodified Forest FRWATC.
c     Available liquid includes the reserve. No hour or flux intervenes.
      program exchange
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
      integer i,j
      double precision before,after
      iplane=1
      read(*,*) nsl(1)
      before=0.d0
      do i=1,nsl(1)
         read(*,*) nfine(i),dg(i,1),thetdr(i,1),saxfc(i,1),
     1    ul(i,1),yst(i,1),st(i,1),frzw(i,1),frozen(i,1),
     2    nwfrzz(i,1)
         do j=1,nfine(i)
            read(*,*) slfsd(j,i,1),slsic(j,i,1),slsw(j,i,1)
         enddo
         before=before+dble(st(i,1))+dble(frzw(i,1))
      enddo
      call frwatc(1)
      call frwatc(0)
      after=0.d0
      do i=1,nsl(1)
         after=after+dble(st(i,1))+dble(frzw(i,1))
      enddo
      write(*,*) before,after,after-before
      end
