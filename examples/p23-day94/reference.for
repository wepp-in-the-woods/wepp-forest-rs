      program reference
      implicit none
      include 'pmxelm.inc'
      include 'pmxnsl.inc'
      include 'pmxtim.inc'
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'pmxcrp.inc'
      include 'cdata.inc'
      include 'cdiss1.inc'
      include 'chydrol.inc'
      include 'cavepar.inc'
      include 'cstruc.inc'
      include 'cwater.inc'
      include 'cwint.inc'
      include 'cdist2.inc'
      include 'cefflen.inc'
      real tf(mxtime),re(mxtime),effdrr(mxplan),durre
      real aveksm,dep,m,alpha,storm
      integer i,nstemp
      iplane=1
      read(*,*) nf,dur,aveks(1),avesm(1),aveksm,dep,
     1          efflen(1),wmelt(1)
      read(*,*) (ul(i,1),frzw(i,1),st(i,1),i=1,2),sscmin(1)
      read(*,*) m,alpha
      do i=1,nf
        read(*,*) tr(i),rr(i),r(i)
      enddo
      slplen(1)=efflen(1)
      ninten(1)=1
      call grna(1,aveksm,dep,nstemp,tf,re,effdrr,durre,.false.)
c     Day 94 has zero depression storage and ends at the last wet row.
      if(dep.ne.0..or.nstemp.ne.nf.or.tf(nf).ne.tr(nf)) stop 1
      do i=1,nstemp
        write(*,*) 'ROW',tf(i),rcum(i),ff(i),recum(i)
      enddo
      storm=runoff(1)
      call qinf(m,alpha,efflen(1),aveks(1),durre,f(nstemp-1),
     1          runoff(1))
      write(*,*) 'DAILY',storm*1000.,runoff(1)*1000.
      end
