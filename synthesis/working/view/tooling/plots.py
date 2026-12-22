"""Report plots from the analytical step response and the Engee temperature log."""
import csv
import gzip
import math
import subprocess


def render(data, tmp):
    with gzip.open(data, "rt") as stream:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(stream)]
    assert len(rows) == 60001 and all(abs(r["time"]-i/100) < 1e-6 for i,r in enumerate(rows))
    colors = ["#16558b", "#ba4625", "#078169", "#73388d"]
    styles = ["none", "18 8", "5 7", "25 6 5 6"]

    def draw(name, xt, yt, series):
        x = lambda t: 105 + 1210*(t-xt[0])/(xt[-1]-xt[0])
        y = lambda T: 500 - 386*(T-yt[0])/(yt[-1]-yt[0])
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="575">',
                 '<rect width="1440" height="575" fill="white"/>']
        def label(a,b,s,anchor="middle"):
            parts.append(f'<text x="{a}" y="{b}" font-family="Times New Roman" font-size="34" text-anchor="{anchor}" fill="#172d3e">{s}</text>')
        def line(a,b,c,d,color="#ccd6df",w=2,dash="none"):
            parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
        if name != "reaction":
            parts.append(f'<rect x="105" y="{y(62)}" width="1210" height="{y(58)-y(62)}" fill="#d8f2e9"/>')
        for t in xt:
            line(x(t),114,x(t),500)
            label(x(t),543,t)
        for T in yt:
            line(105,y(T),1315,y(T))
            label(85,y(T)+11,T,"end")
        line(105,114,105,500,"#26384b",3)
        line(105,500,1315,500,"#26384b",3)
        label(26,85,"T, °C","start")
        label(1420,543,"t, с","end")
        if name != "reaction":
            line(105,y(60),1315,y(60),"#435465",3,"11 9")
        for i,(key,title) in enumerate(series):
            a = 165 + i*1190/len(series)
            line(a,47,a+78,47,colors[i],6,styles[i])
            label(a+94,58,title,"start")
            if name == "reaction":
                f = lambda t: 120-100*(100*math.exp(-t/100)-5*math.exp(-t/5))/95
                ts = 500/95*math.log(20)
                m = math.exp(-ts/100)
                L = ts-(f(ts)-20)/m
                if i:
                    line(x(L),500,x(40),y(20+m*(40-L)),colors[i],5,styles[i])
                    line(x(ts),y(f(ts)),x(ts),500,"#374858",2,"6 6")
                    for t,T in [(ts,f(ts)),(L,20)]:
                        parts.append(f'<circle cx="{x(t)}" cy="{y(T)}" r="8" fill="#172d3e"/>')
                    label(x(L),543,"L")
                    label(x(ts),543,"t∗")
                    continue
                points = [(t/10,f(t/10)) for t in range(401)]
            else:
                points = [(r["time"],r[key]) for r in rows[xt[0]*100:xt[-1]*100+1:max(1,(xt[-1]-xt[0])//20)]]
            coords = " ".join(f"{x(t):.2f},{y(T):.2f}" for t,T in points)
            parts.append(f'<polyline points="{coords}" stroke="{colors[i]}" stroke-width="5" stroke-dasharray="{styles[i]}" fill="none"/>')
        subprocess.run(["rsvg-convert","-w","2400","-o",tmp/f"{name}.png"],
                       input=("".join(parts)+"</svg>").encode(),check=True)

    draw("reaction",range(0,41,10),range(20,56,5),[("", "Кривая разгона"),("", "Касательная")])
    draw("manual",range(0,211,30),range(20,71,10),
         [("p","П"),("pi","ПИ (0,8)"),("pi2","ПИ (0,4)"),("manual","ПИД")])
    draw("corrected",range(0,421,60),range(20,101,10),
         [("zn","До корректировки"),("adjusted","После корректировки")])
    draw("comparison",range(50,101,5),range(56,64),
         [("manual","Ручная"),("adjusted","С корректировкой"),("auto","Автоматическая")])


def render_search(data, tmp):
    with data.open() as stream:
        scores = [float(row["loss"]) for row in csv.DictReader(stream)]
    assert len(scores) == 40 and all(math.isfinite(v) for v in scores)
    # log(1 + J) spaces the ticks so that small improvements remain visible.
    top = math.ceil(max(scores))
    def x(i):
        return 108 + (i-1)*1260/39
    def y(v):
        return 495 - 380*math.log1p(v)/math.log1p(top)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="610">',
             '<rect width="1440" height="610" fill="white"/>']
    def label(a,b,text,color="#172d3e"):
        parts.append(f'<text x="{a}" y="{b}" text-anchor="middle" font-family="Times New Roman" font-size="34" fill="{color}">{text}</text>')
    def line(a,b,c,d,color="#ccd6df",stroke=2):
        parts.append(f'<path d="M{a},{b} L{c},{d}" stroke="{color}" stroke-width="{stroke}"/>')
    parts.append(f'<rect x="92" y="106" width="{x(8.5)-92}" height="389" fill="#e9f1f9"/>')
    label(215,81,"Начальная выборка")
    label(855,81,"Последовательный выбор настроек")
    label(55,94,"J")
    for v in [0,0.5,1,2,4,8,12]:
        if v <= top:
            line(92,y(v),1380,y(v))
            label(54,y(v)+10,str(v).replace(".",","))
    line(92,495,1380,495,"#203653",3)
    line(92,106,92,495,"#203653",3)
    for i in [1,4,8,12,16,20,24,28,32,36,40]:
        label(x(i),539,i)
    label(736,589,"Номер расчёта")
    best = scores[0]
    for i,v in enumerate(scores,1):
        if i>1:
            line(x(i-1),y(best),x(i),y(best),"#ba4625",5)
            line(x(i),y(best),x(i),y(min(v,best)),"#ba4625",5)
        best = min(v,best)
    for i,v in enumerate(scores,1):
        parts.append(f'<circle cx="{x(i)}" cy="{y(v)}" r="8" fill="#16558b" stroke="white" stroke-width="2"/>')
    subprocess.run(["rsvg-convert","-w","2400","-o",tmp/"search.png"],
                   input=("".join(parts)+"</svg>").encode(),check=True)
