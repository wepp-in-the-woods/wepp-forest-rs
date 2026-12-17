"""Plot a modeled storm and the paired sediment comparisons."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out=Path(sys.argv[1])
event=pd.read_csv(out/"p4.csv")
cases=pd.read_csv(out/"events.csv")
r=cases.query("id==1487 and year==2079 and j==197").iloc[0]
q=event.peak_mm_h.fillna(0).to_numpy()
wave=event.wave_mm_h.to_numpy()
assert np.isclose(q.sum()/12,r.runoff) and np.isclose(wave.max(),r.wave5)
blue,orange,ink,green="#2563A1","#BA481F","#172F42","#00776A"
plt.rcParams.update({"text.color":ink,"axes.labelcolor":ink,"xtick.color":ink,"ytick.color":ink,
                     "font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                     "axes.spines.left":False,"axes.edgecolor":"#A3B7C3"})
fig,(ax,b)=plt.subplots(1,2,figsize=(12,5.4),gridspec_kw={"width_ratios":[1.55,1]})
fig.subplots_adjust(left=.072,right=.95,wspace=.36,top=.74,bottom=.21)
fig.text(.025,.915,"One storm, three estimates of peak runoff",size=19,weight="bold")
fig.text(.025,.845,"McKenzie P4  ·  Modeled 16 July 2079  ·  56.57 mm of direct runoff  ·  High-severity burn on clay loam",size=11.5)
for a in (ax,b):
    a.grid(axis="y",c="#DEE5EB")
    a.set_axisbelow(True)
    a.tick_params(axis="y",length=0)
ax.stairs(q[:36],np.arange(0,181,5),color=orange,lw=2.2,label=f"5 min generated   {r.p5:.1f}")
ax.stairs(wave[:36],np.arange(0,181,5),color=green,lw=2,label=f"5 min routed         {r.wave5:.1f}")
ax.stairs(q[:36].reshape(3,12).mean(axis=1),[0,60,120,180],color=blue,lw=2.2,label=f"Hourly generated   {r.p60:.1f}")
ax.set(xlim=(0,180),ylim=(0,122),xticks=np.arange(0,181,30),xlabel="Minutes from modeled storm start",ylabel="Runoff rate (mm/h)")
ax.legend(loc="upper right",frameon=False,fontsize=10,title="Peak (mm/h)")
values=[r.m60,r.mrectangle,r.m15,r.m5,r.m1]
bars=b.bar(np.arange(5),values,color=[blue,"#64768A",orange,orange,orange],width=.73)
b.set(ylim=(0,43),ylabel="Sediment export (kg/m)",xticks=np.arange(5),
      xticklabels=["60 min","Peak*","15 min","5 min","1 min"])
b.tick_params(axis="x",labelsize=10)
b.bar_label(bars,fmt="%.2f",padding=3,fontsize=10)
fig.text(.025,.047,"* One pulse per hour at its five-minute maximum, with hourly rain intensity. All sediment calculations use unrouted flow.",size=10)
fig.savefig(out/"storm.png",dpi=160,facecolor="white")
