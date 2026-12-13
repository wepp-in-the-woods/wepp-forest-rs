      program reference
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
      real hours,watbl
      integer i
      iplane=1
      nsl(1)=4
      drseq(1,1)=1
      sdrain(1)=8.
      drdiam(1)=0.1
      do
        read(*,*,end=10) hours,ddrain(1),drainc(1),watbl,
     1    (st(i,1),i=1,4)
        do i=1,4
          fc(i,1)=0.05
          coca(i,1)=0.96
          dg(i,1)=0.25
          solthk(i,1)=0.25*i
          frzw(i,1)=0.
          ssc(i,1)=i*0.00001
        enddo
        drainq(1)=0.
        call drain(1.,1,watbl,hours)
        print *, drainq(1),watbl,(st(i,1),i=1,4)
      enddo
 10   end
