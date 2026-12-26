"""Original vector figures from the observed ledgers. Run from repo root."""
from pathlib import Path
import json
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle,Circle
import numpy as np
from experiments.decision_code import Code
from experiments.decision_network import hist_size,width


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"paper/kbs/figures"
mpl.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.titlesize":8.6,
 "axes.labelsize":8,"axes.titleweight":"bold","axes.titlelocation":"left","axes.labelcolor":"#222831",
 "xtick.labelsize":7.4,"ytick.labelsize":7.4,"axes.spines.top":False,"axes.spines.right":False,
 "axes.linewidth":.55,"axes.edgecolor":"#626672","axes.axisbelow":True,
 "pdf.fonttype":42,"xtick.major.width":.55,"ytick.major.width":.55,
 "xtick.major.size":2.5,"ytick.major.size":2.5,"legend.frameon":False,
 "lines.linewidth":1.4,"savefig.dpi":300,"savefig.facecolor":"white"})
navy="#203966"
slate="#566E99"
ink="#182940"
grey="#606A79"
purple="#8570B5"
salmon="#DB8E7C"
green="#54A77D"
light="#E2E6EC"


def read(path):
    return json.loads((ROOT/"results"/path).read_bytes())


def save(fig,name):
    OUT.mkdir(exist_ok=True, parents=True)
    fig.savefig(OUT/(name+".pdf"),metadata={"CreationDate":None,"ModDate":None,
                "Title":name.replace("_"," ").title(),"Author":"Xiaotang Yang, Junsheng Wang"})
    plt.close(fig)


def diagram():
    fig=plt.figure(figsize=(7.1,3.04))
    ax=fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,710),ylim=(0,304))
    ax.axis("off")
    def tx(x,y,msg,size=10,c=ink,bold=False,align="center",**kw):
        ax.text(x,y,msg,ha=align,va="center",color=c,weight="bold" if bold else "normal",
                fontsize=size,**kw)
    def box(x,y,w,h,c="#F5F7FA",line=light):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=3",
              fc=c,ec=line,lw=.65))
    def arrow(x0,y0,x1,y1,c=slate):
        ax.annotate("",xy=(x1,y1),xytext=(x0,y0),arrowprops={"arrowstyle":"->",
                    "color":c,"lw":.9,"shrinkA":0,"shrinkB":0,"mutation_scale":8})
    for i,(x,title) in enumerate(zip((5,245,485),("Local votes","State sent to parent","Actions returned"))):
        ax.add_patch(Circle((x+10,288),9,fc=navy))
        tx(x+10,288,str(i+1),8,"white",True)
        tx(x+26,288,title,9.8,navy,True,"left")
    for j,minor in enumerate(("B","C")):
        y=254-j*34
        for i,letter in enumerate(("A","A","A",minor)):
            c=purple if i<3 else (salmon if j else green)
            ax.add_patch(Circle((24+32*i,y),11,fc=c,ec=ink,lw=.35))
            tx(24+32*i,y,letter,8.2,"white" if i<3 else ink,True)
        tx(178,y,"(3, 1, 0)" if j==0 else "(3, 0, 1)",8.9)
        arrow(218,y,259,237)
    box(261,211,189,52,"#EFF2FA",slate)
    tx(355,249,"A needs 5 of 6 votes",9.1,navy,True)
    tx(355,227,"B and C cannot reach 8",8.3)
    for y,msg,c in ((254,"Confirm A",green),(220,"Review",salmon)):
        arrow(452,237,500,y)
        box(502,y-12,135,24,c,c)
        tx(569,y,msg,8.6,ink,True)
        tx(663,y,"1" if y==254 else "0",9.4,navy,True)
    tx(111,189,"Two four-vote subtrees",8.2,grey)
    tx(356,189,"One decision class",8.2,grey)
    tx(588,189,"One reply bit",8.2,grey)
    ax.plot([4,706],[171,171],c=light,lw=.7)
    groups=[(4,"I   Calibrate",navy,["Fit the two uplink codes","Price both reply rules"]),
            (245,"II   Place the root",slate,["Compare feasible roots","Fix choices before evaluation"]),
            (486,"III   Evaluate","#7589AD",["Reuse votes on every tree","Verify all node actions"])]
    for j,(x,label,c,body) in enumerate(groups):
        box(x,83,219,76,"#FCFCFD",c)
        ax.add_patch(Rectangle((x,135),219,24,fc=c))
        tx(x+109.5,147,label,8.6,"white",True)
        tx(x+109.5,117,body[0],8.2)
        tx(x+109.5,97,body[1],8.2)
        if j<2:
            arrow(x+221,117,x+238,117)
    box(4,38,342,34,"#F2F4F8",light)
    box(360,38,345,34,"#F2F4F8",light)
    tx(175,55,"FER+    /    1,664 held-out panels",8.4,navy,True)
    tx(532,55,"Digits    /    512 held-out predictions",8.4,navy,True)
    tx(355,17,"106 tree shapes     |     32 decisions per batch     |     18 packets per tree and batch",8.3,ink)
    save(fig,"protocol")


def prices(data):
    fig,axes=plt.subplots(1,2,figsize=(7.15,2.53))
    fig.subplots_adjust(left=.076,right=.985,bottom=.2,top=.775,wspace=.29)
    for ax in axes:
        ax.grid(axis="y",color=light,lw=.55)
    ax=axes[0]
    s=np.arange(1,32)
    code=Code(32,10,24)
    full=[width(hist_size(int(j),10)) for j in s]
    opt=[code.widths(int(j))[0] for j in s]
    ax.axvspan(.5,9.5,color="#F0F1F6")
    ax.step(s,full,where="mid",c=purple,label="Full counts")
    ax.step(s,opt,where="mid",c=green,linestyle="--",label="Decision class")
    ax.set(xticks=[1,5,9,13,17,21,25,29],xlim=(.5,31.5),ylim=(0,32),
           ylabel="Uplink width (bits)",xlabel="Votes on the sending side")
    ax.set_title("(a)  Fixed widths, 24 of 32",pad=7)
    ax.annotate("16 to 8 bits\nat 16 votes" if full[15]==16 else f"{full[15]} to {opt[15]} bits\nat 16 votes",
                xy=(16,8),xytext=(22,14.8),ha="center",fontsize=7.25,color=ink,
                arrowprops={"arrowstyle":"->","lw":.7,"color":ink})
    ax.legend(loc="lower right",bbox_to_anchor=(1,.01),fontsize=6.9,borderpad=0,ncol=2,handlelength=1.6,columnspacing=1.15)
    ax=axes[1]
    for dataset,marker,style in (("FER","o","-"),("Digits","s","--")):
        tab=data[dataset]["8"]["cut"]
        for k,(values,col) in enumerate(zip(tab,[purple,green])):
            contrast=np.array(values[-1:-5:-1])-np.array(values[:4])
            label=("FER+" if dataset=="FER" else "Digits")+(", full" if k==0 else ", class")
            ax.plot(np.arange(1,5),contrast,marker=marker,color=col,linestyle=style,
                    label=label,ms=4,mec=col,mfc=col if dataset=="FER" else "white")
    ax.set_title("(b)  Reversing a cut, 8 of 10",pad=7)
    ax.axhline(0,c=ink,lw=.55)
    ax.set(xlim=(.8,4.2),xticks=[1,2,3,4],xlabel="Votes on the smaller side, $s$",
           ylabel="$c(10-s)-c(s)$ (bytes)",ylim=(-11,21))
    ax.legend(loc="upper right",ncol=1,fontsize=6.6,handlelength=1.7,borderpad=.1,labelspacing=.26)
    save(fig,"prices")


def grid():
    d=read("scale_grid/summary.json")["grid"]
    fig,axes=plt.subplots(1,2,figsize=(7.05,2.39))
    fig.subplots_adjust(left=.072,right=.98,bottom=.20,top=.79,wspace=.21)
    for ax,b,label in zip(axes,[1,32],["(a)  Single query","(b)  Batch of 32"]):
        cells=np.array([[r["gain"]*100 for r in d if r["n"]==n and r["pct"]==75 and r["slack"]==1 and r["b"]==b]
                        for n in [8,16,32,64,128]])
        cmap=mpl.colors.LinearSegmentedColormap.from_list("s",["#F6F8FB","#ABC4DF","#526F9C",navy])
        ax.imshow(cells,cmap=cmap,vmin=0,vmax=27,aspect="auto")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
        ax.set(xticks=range(6),xticklabels=[2,3,5,10,20,50],yticks=range(5),yticklabels=[8,16,32,64,128],
               xlabel="Categories",ylabel="Nodes")
        ax.set_title(label,pad=7)
        for (i,j),v in np.ndenumerate(cells):
            ax.text(j,i,f"{v:.1f}",ha="center",va="center",fontsize=7.6,color=ink if v<15 else "white")
    save(fig,"scale")


def panels(data):
    fig,axes=plt.subplots(1,2,figsize=(7.05,2.68))
    fig.subplots_adjust(left=.07,right=.98,bottom=.19,top=.82,wspace=.28)
    for j,(ax,ds,lab) in enumerate(zip(axes,["FER","Digits"],["(a)  FER+ confirmation","(b)  Digits test"])):
        rows=data[ds]["8"]["shifts"][0]["details"]
        d=sorted(rows,key=lambda v:1-v["cost"][2]/v["cost"][0])
        same=[100*(1-v["cost"][1]/v["cost"][0]) for v in d]
        own=[100*(1-v["cost"][2]/v["cost"][0]) for v in d]
        ax.axhline(0,color=ink,lw=.55)
        ax.grid(axis="y",color=light,lw=.6)
        ax.set_title(lab,pad=8)
        x=np.arange(1,107)
        ax.scatter(x,same,s=7,c=purple,alpha=.68,label="Full-count root",edgecolors="none")
        ax.plot(x,own,lw=1.55,c="#148162",label="Selected root")
        ax.set(xlim=(0,107),xticks=[1,25,50,75,106],xlabel="Tree rank within dataset",
               ylabel="Application bytes saved (%)",ylim=(-.65,11) if j==0 else (-.7,4.4))
        if j==0: ax.axhline(5,c=salmon,lw=.85,linestyle="--")
        if j==0: ax.legend(loc="upper left",fontsize=7.2,markerscale=1.6)
    save(fig,"paired")


def trade(data):
    fig,axes=plt.subplots(1,2,figsize=(7.08,2.54))
    fig.subplots_adjust(left=.08,right=.98,bottom=.20,top=.795,wspace=.30)
    for j,(ax,title) in enumerate(zip(axes,["(a)  Communication","(b)  Automatic confirmation"])):
        ax.grid(axis="y",color=light,lw=.55)
        ax.set_title(title,pad=7)
        for ds,n,col,mark in (("FER",1664,purple,"o"),("Digits",512,green,"s")):
            ticks=[6,7,8,9,10]
            d=[data[ds][str(t)] for t in ticks]
            values=[100*r["shifts"][0]["gain"] if j==0 else 100*r["confirmed"]/n for r in d]
            ax.plot(ticks,values,marker=mark,lw=1.55,ms=4,c=col,label="FER+" if ds=="FER" else ds)
        ax.set(xticks=ticks,xlim=(5.82,10.18),xlabel="Required votes out of 10",
               ylabel="Application bytes saved (%)" if j==0 else "Coverage (%)",ylim=(0,18) if j==0 else (0,104))
        if j==0: ax.legend(loc="upper left",fontsize=7.7)
    save(fig,"quorum")


if __name__=="__main__":
    d=read("threshold_audit/summary.json")["data"]
    diagram()
    prices(d)
    grid()
    panels(d)
    trade(d)
