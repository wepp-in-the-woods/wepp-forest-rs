c     Grand Lake, one top hill. Prescribe Rust's pre-routing water
c     fluxes. Production WSHCHR calls CHRQIN and MC4OUT unmodified.
      program grandlake
      include 'common.inc'
      integer jday
      real resid
      ipeak=4
      mofapp=1
      ichan=1
      ielmt=2
      iplane=1
      year=1
      iwsbyr=1
      dtchr=600.
      ntchr=144
      q1(:,1)=-1.e6
      chnlen(1)=894.
      chnwid(1)=0.7
      ishape(1)=3
      chnz(1)=19.99
      chnslp(1,1)=0.03
      chnn(1)=0.04
      charea(1)=chnlen(1)*chnwid(1)
      lr_bf=0
      cbase=0.
      nhtop(2)=1
      mixdata(:,1)=0.
      open(78,file='samples',form='unformatted',access='stream')
      do jday=1,365
        sdate=jday
        read(*,*) tmpvol(1),tmpsbv(1),chnvol(2),rtrans(2),
     1    mixdata(4:5,1)
        hourused(1)=.true.
        volint(1)=0.
        rvotop(2)=tmpvol(1)+tmpsbv(1)
        rvolon(2)=rvotop(2)
        rvolat(2)=0.
        call wshchr
        write(78) q1(0:ntchr,1)
        resid=rvolon(2)+chnvol(2)-runvol(2)-
     1    (sfnl(1)-sinit(1))-rtrans(2)
        write(*,*) year,sdate,ielmt,sinit(1),sfnl(1),
     1    runvol(2),resid
      enddo
      end
