c     Re-evaluate B2 snapshots with Forest DRAIN and the WATBAL scan.
      program b2_drain
      include 'pmxnsl.inc'
      include 'pmxpnd.inc'
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'pntype.inc'
      include 'ccdrain.inc'
      include 'ccons.inc'
      include 'cstruc.inc'
      include 'cparame.inc'
      include 'cwater.inc'
      include 'cwint.inc'
      real hours,watbl,threshold
      integer i
      iplane=1
      nsl(1)=8
      drseq(1,1)=1
      do
        read(*,*,end=10) hours,ddrain(1),drainc(1),drdiam(1),
     1    sdrain(1),(solthk(i,1),dg(i,1),st(i,1),frzw(i,1),
     2    fc(i,1),coca(i,1),ssc(i,1),i=1,8)
        watbl=0.
        do i=8,1,-1
          threshold=max(0.,fc(i,1)+(1.-coca(i,1))*dg(i,1)
     1      -frzw(i,1))
          if(st(i,1).lt.threshold) exit
          watbl=watbl+dg(i,1)
        enddo
        drainq(1)=0.
        call drain(solthk(8,1),1,watbl,hours)
        print *,drainq(1),watbl,(st(i,1),i=1,8)
      enddo
 10   end
