      program contact
      include 'pmxnsl.inc'
      include 'pmxpln.inc'
      include 'pmxhil.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'cstruc.inc'
      include 'cwater.inc'
      include 'cwint.inc'
      include 'ctemp.inc'
      include 'cupdate.inc'
      include 'wathour.inc'
      integer i,j
      real tests(4),expect,err
      nplane=1
      iplane=1
      nsl=2
      ui_run=1
      ui_LFtstp=24
      frzw=0.
      frdp=0.
      ul=0.03125
      fc=.010
      fc(2,1)=ul(2,1)
      dg=.1
      ssc=1.e-8
      hk=4.
      tests(1)=.50
      tests(2)=nearest(.95,-1.)
      tests(3)=.95
      tests(4)=nearest(.95,1.)
      print '(a)','donor_ratio,lower_ratio,expected_m,actual_m'
      do i=1,4
        do j=1,4
          st(1,1)=tests(i)*ul(1,1)
          st(2,1)=tests(j)*ul(2,1)
          expect=3600.*ssc(1,1)
          if (i.lt.3.and.j.lt.3) expect=expect*tests(i)**4
          call purk
          err=tests(i)*ul(1,1)-st(1,1)
          if(abs(err-expect).gt.spacing(ul(1,1))) stop 1
          if(abs(st(2,1)-tests(j)*ul(2,1)-expect)
     1       .gt.spacing(ul(2,1))) stop 2
          if(sep(1).ne.0.) stop 3
          print '(3(es17.9,","),es17.9)',tests(i),tests(j),
     1       expect,err
        enddo
      enddo
      end
