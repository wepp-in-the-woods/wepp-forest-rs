      program matched_swu
      include 'pntype.inc'
      include 'pmxpln.inc'
      include 'pmxres.inc'
      include 'ptilty.inc'
      include 'pmxcrp.inc'
      include 'pmxtls.inc'
      include 'pmxtil.inc'
      include 'pmxhil.inc'
      include 'pmxnsl.inc'
      include 'cclim.inc'
      include 'ccrpout.inc'
      include 'ccrpprm.inc'
      include 'ccrpvr1.inc'
      include 'cstruc.inc'
      include 'cwater.inc'
c     P2, year 1, day 147 before SWU. Depths and stocks in m.
      iplane = 1
      itype(1,1) = 1
      pltol(1) = 0.25
      plaint(1) = 0.
      pintlv(1) = 0.
      rtd(1) = 0.286784887
      nsl(1) = 3
      solthk(1:3,1) = (/0.1, 0.2, 0.4/)
      st(1:3,1) = (/0., 0.00369185768, 0.0224006958/)
      ul(1:3,1) = (/0.0426841751, 0.0426841751, 0.085426949/)
      ep(1) = 0.00261317287
      call swu(1)
      print *, ep(1), st(1:3,1)
      if (ep(1).ne.0.00261317333.or.st(1,1).ne.0. .or.
     1    st(2,1).ne.0.00285539101.or.st(3,1).ne.0.0206239894)
     2    error stop 1
      end
