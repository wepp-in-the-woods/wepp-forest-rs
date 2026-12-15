c     Blackwood 1984 day 281 element 592, first detaching span.
      program probe
      implicit none
      include 'pmxprt.inc'
      include 'pmxelm.inc'
      include 'cchcon.inc'
      include 'cchprt.inc'
      real qs(mxpart),tc(mxpart),du(5)
      cnpart=5
      agrav=32.2
      msdh2o=1.94
      knvis=1.05e-05
      yalcon=.635
      crdia(1:5,1)=(/6.562e-6,3.281e-5,9.843e-5,9.843e-4,6.562e-4/)
      crspg(1:5)=(/2.6,2.65,1.8,1.6,2.65/)
      du=(/-2.81480834e-5,-1.78472655e-5,-3.65187448e-5,
     1     -4.72507719e-5,-7.60212728e-6/)
      qs(:5)=du*95.050537109375/2./.025312547293551174
      print *, 'POTLD before',qs(:5)
      call trncap(.17200918,qs,1,tc)
      print *, 'POTLD after',qs(:5)
      print *, 'capacity',tc(:5)
      if(any(qs(:5).ne.1.e-31)) error stop 1
      if(.not.all(tc(:5).ge.qs(:5))) error stop 2
      end
