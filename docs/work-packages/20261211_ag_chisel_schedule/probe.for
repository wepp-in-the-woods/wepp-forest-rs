      program probe
      include 'pmxpln.inc'
      include 'pmxtil.inc'
      include 'pmxtls.inc'
      include 'cupdate.inc'
      integer oldind
      mdate(1:6,1) = (/105,258,258,263,263,268/)
      sdate = 258
      indxy(1) = 2
      call newtil(1,6,1,oldind)
      print *, 'completed, next, next date:',
     1  oldind,indxy(1),mdate(indxy(1),1)
      end
