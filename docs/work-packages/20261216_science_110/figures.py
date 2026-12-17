"""Draw the report figures from the published event and score tables."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

root = Path(__file__).resolve().parent
ink, blue, rust, grid = "#122F46", "#006F76", "#AF4922", "#DFE8ED"
mpl.rcParams.update({"font.family":"DejaVu Sans","font.size":11,
    "text.color":ink, "xtick.color":ink,"ytick.color":ink,"axes.edgecolor":grid,
    "axes.labelcolor":ink,"axes.spines.top":False,"axes.spines.right":False,
    "axes.spines.left":False,"xtick.major.size":0,"ytick.major.size":0})


def canvas(title,sub):
    fig, ax = plt.subplots(1,2,figsize=(12.2,5.4))
    fig.subplots_adjust(left=.068,right=.952,bottom=.245,top=.659,wspace=.28)
    fig.text(.045,.88,title,weight="bold",size=20)
    fig.text(.045,.797,sub,size=12)
    for a in ax:
        a.grid(axis="y",color=grid)
        a.set_axisbelow(True)
    return fig,*ax


def finish(fig,name,note):
    fig.text(.045,.055,note,size=10.7)
    fig.savefig(root/(name+".png"),dpi=155)
    plt.close(fig)


with (root/"p2.csv").open() as f:
    events = list(csv.DictReader(f))
fig,a,b = canvas("One irrigation, two estimates of soil loss",
    "P2 barley field   /   30.02 acres   /   3 L/s per furrow from 23:00 to midnight   /   9.46% average slope")
for name,col,style in [("Mixed",blue,"-"),("Spatial",rust,"--")]:
    data = [r for r in events if r["model"]==name]
    def vals(key):
        return np.array([float(r[key]) for r in data])
    t = np.r_[0,vals("elapsed_s")]/60
    if name=="Mixed":
        a.plot(t,np.r_[0,np.cumsum(vals("out_mm"))],c=ink,lw=3)
        a.text(45,6.43,"6.18 mm",weight="bold")
        a.annotate("First runoff\n23:34",xy=(t[np.nonzero(vals("out_mm"))[0][0]],0),
                   xytext=(18,2.2),arrowprops=dict(arrowstyle="->",color=ink))
    y = np.r_[0,vals("cumulative_ton_ac")]
    b.plot(t,y,c=col,lw=3,ls=style)
    b.text(29,y[-1]+.22,f"{name}   {y[-1]:.2f}",color=col,weight="bold")
for axis,title in [(a,"Cumulative runoff (mm)"),(b,"Cumulative export (US short tons/acre)")]:
    axis.set_title(title,loc="left",weight="bold",size=13,pad=10)
    axis.set(xlim=(0,74),ylim=(-.15,7.25),yticks=range(0,7,2),
        xticks=[0,20,40,60],xticklabels=["23:00","23:20","23:40","00:00"])
    axis.axvline(60,ls=":",color=ink,zorder=0)
    axis.axvspan(60,74,color="#e8f1f7",zorder=-1)
finish(fig,"irrigation","Simulated  •  The same 66.23 mm application feeds both methods. Runoff continues for 10 minutes after cutoff (shaded).")

with (root/"summary.csv").open() as f:
    results=list(csv.DictReader(f))
fig,a,b=canvas("The field comparison depends on soil parameters",
    "Kimberly, Idaho   /   21 held-out corn irrigations from 2005 onward   /   mean sediment export in kg per meter of field width")
for ax,par,title in [(a,"portneuf","Published Portneuf calibration"),(b,"baseline","Published baseline parameters")]:
    runs=[r for r in results if r["parameters"]==par and r["period"].startswith("2005")]
    vals=[float(runs[0]["mean_observed"])]+[float(r["mean_modeled"]) for r in runs]
    ax.bar(range(3),vals,width=.62,color=[ink,blue,rust])
    ax.set_title(title,loc="left",weight="bold",size=13,pad=10)
    ax.set(ylim=(0,125),xticks=range(3),xticklabels=["Observed","Mixed","Spatial"],yticks=[0,30,60,90,120])
    for i,v in enumerate(vals):
        ax.text(i,v+3,f"{v:.2f}",ha="center",weight="bold")
finish(fig,"field","USDA-ARS event totals  •  Both simulations use measured water volumes and advance time. Neither reproduces observed loads.")
