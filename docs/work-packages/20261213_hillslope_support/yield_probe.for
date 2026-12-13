c     Forest TILAGE -> YLDOPT, with the P2 barley and climate inputs.
      program yieldprobe
      implicit none
      include 'pmxcrp.inc'
      include 'pmxpln.inc'
      include 'pmxres.inc'
      include 'pmxtil.inc'
      include 'pmxtls.inc'
      include 'pntype.inc'
      include 'ccrpprm.inc'
      include 'ccrpvr3.inc'
      include 'ccrpgro.inc'
      include 'cobclim.inc'
      integer i,mode
      itype(1,1)=1
      beinp(1)=35.
      btemp(1)=4.
      otemp(1)=15.
      xmxlai(1)=5.
      dlai(1)=0.8
      hi(1)=0.42
      extnct(1)=0.65
      obmaxt=(/3.4,7.3,12.3,16.9,21.7,26.5,31.9,31.3,26.,17.6,
     1         8.4,3.1/)
      obmint=(/-4.1,-2.5,-0.4,2.2,5.1,8.5,11.3,10.8,6.5,1.7,
     1         -1.2,-4.4/)
      radave=(/93.,178.,282.,395.,491.,562.,599.,515.,377.,
     1         228.,110.,74./)
      do i=1,7
        mode=1
        jdplt(1,1)=100
        jdharv(1,1)=227
        gddmax(1)=1700.
        yld(1)=0.30
        if(i.eq.1)yld(1)=0.
        if(i.eq.3)yld(1)=0.60
        if(i.ge.4)gddmax(1)=0.
        if(i.eq.5)jdplt(1,1)=288
        if(i.eq.6)mode=2
        if(i.eq.7)gddmax(1)=55.
        call yldopt(1,1,1,mode)
        write(*,*) 'CAL',i,gddmax(1),be(1)
      enddo
      end
