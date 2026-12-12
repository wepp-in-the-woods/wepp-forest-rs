      write(*,*) 'PATH',year,sdate,hour,mltime,wklyn,wkflyn,
     1 thdp(iplane),surtmp(hour),resdep(iplane),ksoilf,
     1 qoutdm,qhtout,watpdg(iplane),
     1 (bdcons(i,iplane),dg(i,iplane),nwfrzz(i,iplane),
     1 (slsw(j,i,iplane),slfsd(j,i,iplane),slsic(j,i,iplane),
     1 fgfrst(j,i,iplane),j=1,nfine(i)),i=1,wklyn)
