set confirm off
set pagination off
set disable-randomization off
directory ..
tbreak contin.for:648 if jyear == 26
run < p417.run > ../stdout
tbreak watbal_hourly.for:344 if sdate == 139
continue
python
def val(key):
    return gdb.parse_and_eval(key)
def layer(variable):
    return [float(val(f'{variable}({i},iplane)')) for i in range(1,int(val("nsl(iplane)"))+1)]
class Record(gdb.Breakpoint):
    def stop(self):
        global opening
        if int(val("sdate")) != 139:
            return True
        if self.location.endswith('774'):
            opening = layer('st')
        else:
            closing = layer("st")
            capacity = layer("ul")
            for i,(a,b,c) in enumerate(zip(opening,closing,capacity),1):
                print("TRACE",int(val("year")),int(val("sdate")),int(val("iplane")),int(val("ii")),float(val('fin')),float(val("ui_lfcrf(ii)")),i,a,b,c,int(i==len(capacity) or opening[i]>=capacity[i]))
            return int(val("iplane"))==2 and int(val("ii"))==24
        return False
Record("watbal_hourly.for:774")
Record("watbal_hourly.for:843")
end
continue
