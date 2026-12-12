      program cutprobe
      use rap_state, only: cc_run
      implicit none
      include 'pntype.inc'
      include 'pmxnsl.inc'
      include 'pmxgrz.inc'
      include 'pmxpln.inc'
      include 'pmxres.inc'
      include 'pmxcrp.inc'
      include 'pmxcut.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'pmxhil.inc'
      include 'ccrpvr2.inc'
      include 'ccrpvr3.inc'
      include 'ccrpout.inc'
      include 'ccrpprm.inc'
      include 'ccover.inc'
      include 'cdecvar.inc'
      include 'cperen.inc'
      include 'cflags.inc'
      include 'crout.inc'
      include 'cstruc.inc'
      include 'cupdate.inc'
      include 'cyield.inc'
      real entering
      iplane = 1
      year = 1
      sdate = 152
      cc_run = 0
      itype(1,1) = 2
      jdplt(1,1) = 0
      jdstop(1,1) = 0
      jdharv(1,1) = sdate
      mgtopt(1,1) = 1
      yldflg = 1
      open(46,status='scratch')
      entering = 0.0601725802
      vdmt(1) = entering
      tlive(1) = entering
      canhgt(1) = 0.599616826
      cuthgt(2) = 0.149990007
      hmax(2) = 0.800109982
      bbb(2) = 23.
      bb(2) = 14.
      xmxlai(2) = 6.
      call ptgrp(1)
      print *, 'exported, retained, interception live mass (kg/m2)'
      print *, sumyld(2,1),vdmt(1),tlive(1)
      if (abs(sumyld(2,1)-0.0511468276).gt.1.e-7) stop 1
      if (abs(vdmt(1)+sumyld(2,1)-entering).gt.1.e-7) stop 2
      if (abs(tlive(1)+sumyld(2,1)-entering).gt.1.e-7) stop 3
      end
      subroutine grow
      error stop 'unexpected grow branch on cutting day'
      end
      subroutine grow_rap
      error stop 'unexpected grow_rap branch on cutting day'
      end
      subroutine initgr
      error stop 'unexpected initgr branch on cutting day'
      end
      subroutine resup
      error stop 'unexpected resup branch on cutting day'
      end
      subroutine scurv
      error stop 'unexpected scurv branch on cutting day'
      end
