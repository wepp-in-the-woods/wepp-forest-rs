set pagination off
set confirm off
break chnrt.for:887
commands
silent
printf "MASS %d %d %.10g %.10g %.12g %.12g %.12g\n", year,sdate,runvol(ielmt),peakot(ielmt),(ggs(1,ielmt)+ggs(2,ielmt)+ggs(3,ielmt)+ggs(4,ielmt)+ggs(5,ielmt))*0.4536,cdett(ielmt)*0.4536,-cdept(ielmt)*0.4536
continue
end
run <pw0.run
