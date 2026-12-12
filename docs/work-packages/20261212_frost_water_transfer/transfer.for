      program transfer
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
      real target
      iplane=1
      nsl(1)=1
      nfine(1)=10
      dg(1,1)=0.200000048
      thetdr(1,1)=0.0810000002
      slsw(1:10,1,1)=0.457634181
      slsic(1:10,1,1)=0.
      slfsd(1:10,1,1)=0.
      nwfrzz(1,1)=0.
      call frwatc(0)
      read(*,*) target
      st(1,1)=target
      write(*,*) 'initial, target, change (m)',yst(1,1),target,
     1  target-yst(1,1)
      call frwatc(1)
      write(*,*) 'cell theta',slsw(1,1,1)
      call frwatc(0)
      write(*,*) 'returned (m), error (mm)',st(1,1),
     1  (st(1,1)-target)*1000.
      if (abs(st(1,1)-target).gt.3.e-8) stop 2
      end
