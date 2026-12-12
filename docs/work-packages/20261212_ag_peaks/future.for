      program future_roughness
      include 'pntype.inc'
      include 'pmxnsl.inc'
      include 'ptilty.inc'
      include 'pmxpln.inc'
      include 'pmxcrp.inc'
      include 'pmxelm.inc'
      include 'pmxres.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'pmxhil.inc'
      include 'pmxgrz.inc'
      include 'cffact.inc'
      include 'ccontcv.inc'
      include 'ccrpvr2.inc'
      include 'ccrpvr3.inc'
      include 'ccover.inc'
      include 'ccrpout.inc'
      include 'ccrpprm.inc'
      include 'cends.inc'
      include 'cfripas.inc'
      include 'crinpt1.inc'
      include 'crinpt6.inc'
      include 'cslinit.inc'
      include 'csolvar.inc'
      include 'cstruc.inc'
      include 'ctillge.inc'
      include 'cupdate.inc'
      integer prior, trial
      real baseline
      iplane = 1
      imodel = 1
      lanuse(1) = 1
      itype(1,1) = 1
      hmax(1) = 0.
      width(1) = 0.15
      rspace(1) = 1.
      inrcov(1) = 2.89505333e-5
      rilcov(1) = inrcov(1)
      rrc(1) = 0.020
      rrinit(1) = 0.020
      tilseq(1,1) = 1
      mdate(1,1) = 135
      surdis(1,1) = 1.
      resman(1,1) = 0
      do trial = 1,2
        rro(1,1) = 0.015
        if (trial.eq.2) rro(1,1) = 0.020
        indxy(1) = 0
        sdate = 0
        call newtil(1,1,1,prior)
        if (indxy(1).ne.1) error stop 'unexpected cursor'
        sdate = 8
        call frcfac(1)
        print *, 'day, next day, rro, friction',sdate,
     1    mdate(indxy(1),1),rro(1,1),frcteq(1)
        if (trial.eq.1) baseline = frcteq(1)
      end do
      if (abs(frcteq(1)-baseline).gt.1.e-6)
     1  error stop 'future tillage changed present friction'
      end
