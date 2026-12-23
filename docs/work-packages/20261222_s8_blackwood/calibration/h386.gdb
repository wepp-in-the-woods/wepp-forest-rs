set confirm off
set pagination off
set print elements 32
set disable-randomization off
directory ..
tbreak contin.for:648 if jyear == 18
run < p386.run > ../stdout
p jyear
p lyear
tbreak melt.for:224 if iplane == 10
continue
p windh
p adj
p vwind
p hrtemp
p cancov(iplane)
tbreak watbal_hourly.for:378 if iplane == 10
continue
p year
p sdate
p iplane
p slplen(10)
p efflen(9)
p efflen(10)
p fwidth(10)
p rain(10)
p wmelt(10)
p plaint(10)
p resint(10)
p runoffin(10)
p runoff(9)
p surdra(9)
p runoff(10)
p ui_hurunf
p ui_hcrunf
p fin
p ui_surunf
p ui_lfurf
tbreak watbal_hourly.for:382
tbreak watbal_hourly.for:434
continue
p fin
continue
p fin
p subrin
tbreak watbal_hourly.for:1152
continue
p runoff(10)
p surdra(10)
p sbrunf(10)
p watcon(10)
p sdate
p iplane
quit
