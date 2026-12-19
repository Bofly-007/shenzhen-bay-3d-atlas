"""Roof and wing estimates for five large map polygons. Model coordinates in metres."""
from math import cos, sin, radians, dist
from shapely.geometry import Point, box, Polygon
from shapely.affinity import rotate
from atlas2_sites import slab, parts, rim
from bay_blocks import rect
from yuehai_streets import flat
from one_bay import panel

NOTES = {
    'B0136': (21, '圆形南翼保留弧形退台与两处粉色运动场，北翼按长条采光顶和横向屋架估绘。楼高和两翼高差待核。'),
    'B0574': (26, '按深色大屋面可见分区估绘，北侧连续分跨、中部小型构件阵列、南侧三排设备及圆形风口。高度未实测。'),
    'B1094': (17, '临湖弧形东翼按影像的放射形分格、白色挑檐和内庭估绘，西侧低楼保留两行长条采光顶。高差待核。'),
    'B0721': (19, '保留院内空地和中部短翼。屋顶区分浅青色长翼、红棕色东翼和北侧高出部分。层数及坡度估绘。'),
    'B1044': (17, '两翼沿底图折转，保留浅棕屋面、转角格架及面向内院的窗带。高度和材料为估绘。'),
}


def shell(s,g,p,h,floors,z=.2,wall='stone'):
    slab(s,g,wall,p,z,h)
    for region in parts(p):
        for ring in [region.exterior,*region.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=dist(a,b)
                if length<1:continue
                pitch=(h-z)/floors
                for j in range(floors):
                    e=z+j*pitch
                    panel(s,g,'Bay2 glaze',a,b,e+.22*pitch,e+.82*pitch,.072,.018,.982)
                    panel(s,g,'Bay2 edge',a,b,e+.83*pitch,e+.91*pitch,.135)
                n=max(1,round(length/3.4))
                for j in range(1,n):
                    panel(s,g,'Bay2 trim',a,b,z+.24,h-.15,.135,(j-.04)/n,(j+.04)/n)
    rim(s,g,p,h,'edge',.35,.4)


def grate(s,g,p,x,y,w,d,z,yaw=0):
    cap=rect(x,y,w,d,yaw).intersection(p)
    slab(s,g,'glaze',cap,z,z+.42)
    for j in range(1,round(w/2)+1):
        q=rotate(rect(x-w/2+2*j,y,.14,d),yaw,(x,y))
        flat(s,g,'edge',cap.intersection(q),z+.46)
    for j in range(1,round(d/3)+1):
        q=rotate(rect(x,y-d/2+3*j,w,.13),yaw,(x,y))
        flat(s,g,'trim',cap.intersection(q),z+.48)


def circular(s,g,p):
    shell(s,g,p,9.8,3)
    # The south arc wraps around the roof courts. Keep its open southeast end.
    inner=Point(-2287,-1164).buffer(28,quad_segs=18)
    west=p.difference(inner).intersection(box(-2340,-1197,-2299,-1123))
    shell(s,g,west,16.6,2,9.8)
    flat(s,g,'greyWing',west.buffer(-.62),16.72)
    north=p.intersection(Polygon([(-2300,-1122),(-2310,-1072),(-2230,-1078),(-2244,-1143),(-2298,-1132)]))
    shell(s,g,north,19,3,9.8)
    grate(s,g,north.buffer(-.55),-2271,-1109,26,34,19.3,-11)
    for j in range(7):
        q=rect(-2298+7*j,-1128-1.32*j,.57,9,-11).intersection(north)
        slab(s,g,'edge',q,19,21)
    # Two adjacent courts, parallel with the rotated northern wing.
    for x,y in [(-2281,-1166),(-2283.9,-1180.5)]:
        pad=rect(x,y,26.5,14,-11)
        slab(s,g,'reveal',pad,9.81,9.93)
        inside=pad.buffer(-1.1)
        flat(s,g,'courtWing',inside,9.97)
        flat(s,g,'edge',inside.difference(inside.buffer(-.14)),10.02)
        flat(s,g,'edge',rect(x,y,.14,12,-11),10.05)
        flat(s,g,'edge',rect(x,y,24,.13,-11),10.05)


def plant(s,g,p):
    shell(s,g,p,22.6,6)
    deck=p.buffer(-1.1)
    flat(s,g,'greyWing',deck,22.7)
    for i in range(10):
        q=rect(-999+i*7.8,2910,7.35,8,1.2).intersection(deck)
        slab(s,g,'wall',q,22.7,23.58)
        flat(s,g,'greyWing',q.buffer(-.38),23.64)
    for row in range(6):
        n=13 if row%2==0 else 20
        for j in range(n):
            x=-1002+j*72/n
            y=2900-row*4.7+.019*(x+1002)
            q=rect(x,y,1.65,1.66).intersection(deck)
            slab(s,g,'trim',q,22.7,23.41)
            flat(s,g,'edge',q.buffer(-.21),23.47)
    for row in range(3):
        for col in range(8):
            x,y=-988+8.75*col,2866-12*row
            q=rect(x,y,8.1,10.5)
            if not deck.covers(q):continue
            slab(s,g,'tile',q,22.7,24)
            flat(s,g,'reveal',q.buffer(-.51),24.05)
            if row==2 and col in (5,6):
                fan=Point(x,y).buffer(2.65,quad_segs=5)
                slab(s,g,'stone',fan,24.08,26)
                flat(s,g,'greyWing',fan.buffer(-.42),26)
            else:
                slab(s,g,'stone',rect(x-3.72,y,.44,10),24,25.16)


def lakeside(s,g,p):
    shell(s,g,p,10.25,3)
    flat(s,g,'edge',p.buffer(-.44),10.39)
    for x,y,w,d in [(3719,768,43,10),(3717,779,22,5)]:
        grate(s,g,p.buffer(-1),x,y,w,d,10.45)
    ox,oy=3755.8,805.5
    inner=Point(ox,oy).buffer(19,quad_segs=22)
    gallery=p.intersection(box(3751,755,3810,860)).difference(inner)
    shell(s,g,gallery,15.8,2,10.25)
    flat(s,g,'edge',gallery.buffer(-.36),15.96)
    def ray(deg,r):
        t=radians(deg)
        return (ox+r*cos(t),oy+r*sin(t))
    for i in range(-66,65,9):
        bay=Polygon([ray(i,24),ray(i,39),ray(i+7.5,39),ray(i+7.5,24)])
        slab(s,g,'clear',bay.intersection(gallery),15.98,16.63)
        rail=Polygon([ray(i,20),ray(i,43),ray(i+1.1,43),ray(i+1.1,20)])
        slab(s,g,'edge',rail.intersection(gallery),15.97,17)
    rim(s,g,inner.intersection(p),10.45,'edge',.55,.72)


def courtyard(s,g,p):
    shell(s,g,p,15.8,5)
    deck=p.buffer(-.66,join_style='mitre')
    flat(s,g,'mintWing',deck,15.98)
    # Distinguish the reddish hipped east roof from the cyan northern roof.
    x0,x1,y0,y1=2200.3,2211.9,1665.6,1707.2
    cx=(x0+x1)/2
    s.mesh(g,'Bay2 brick',[(x0,y0,15.96),(x1,y0,15.96),(x1,y1,15.96),(x0,y1,15.96),
                           (cx,y0+4,19),(cx,y1-4,19)],
           [(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)])
    for j in range(7):
        y=1670+5.31*j
        slab(s,g,'copperWing',rect(2210,y,1.3,1.7),16.18,17.3)
    grate(s,g,deck,2161,1714,21,13,16.23)
    for j in range(4):
        slab(s,g,'copperWing',rect(2135.1,1669+15*j,8,.71),16.01,16.65)
    for j in range(8):
        slab(s,g,'edge',rect(2146+4*j,1697.1,.43,4),16.02,16.53)


def angle(s,g,p):
    shell(s,g,p,15.8,4)
    deck=p.buffer(-.42,join_style='mitre')
    flat(s,g,'copperWing',deck,15.94)
    glass=rect(3352.2,2492.2,27,32,40.5).intersection(deck)
    grate(s,g,glass,3352.2,2492.2,27,32,16.01,40.5)
    rim(s,g,glass,16.1,'edge',.46,.9)
    for x,y,w,d,t in [(3386,2529,84,.42,40.5),(3376,2463,66,.45,-49.5)]:
        q=rect(x,y,w,d,t).intersection(deck)
        slab(s,g,'edge',q,15.94,16.53)


def draw(s,g,k,p):
    for name,colour in {'greyWing':'555c5e','courtWing':'bd7b8f','mintWing':'86bcbc','copperWing':'b48d71'}.items():
        s.mat('Bay2 '+name,colour,.06,.65)
    {'B0136':circular,'B0574':plant,'B1094':lakeside,'B0721':courtyard,'B1044':angle}[k](s,g,p)
