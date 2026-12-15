"""Image-guided sports grounds on the northern and south-east margins of Shahe."""
import math
import shapely as sp
from shapely.geometry import Point,Polygon,LineString,box
from atlas2_sites import slab,rim
from bay_blocks import rect,union
from one_bay import panel
from yuehai_streets import flat,surface

ROOT='Buildings/Shahe course/'
GROUND='Landscape/Shahe athletics/'
COLOURS={'shMembrane':'819d9a','shPanel':'92adaa','shRib':'a7bdb8',
         'shClay':'d38856','shOrange':'cc7144','shCobalt':'476db1','shBlue':'5f84b9',
         'shDark':'4c5960','shLead':'7e9498','shInk':'335685','shDeck':'93bad8',
         'shField':'388043','shLight':'4f944a','shGreen':'4e7847','shSeat':'e2b150'}


def frame(x,y,angle):
    a=math.radians(angle)
    c,r=math.cos(a),math.sin(a)
    return lambda u,v:(x+c*u-r*v,y+r*u+c*v)


def hall(s,g,x,y,w,d,angle,h):
    # Smooth rectangular inflated envelope with rounded ends and a low skirt.
    pt=frame(x,y,angle)
    p=rect(x,y,w,d,angle)
    slab(s,g,'shDark',p,.2,2.35)
    def point(i,j):
        a=i/14
        b=j/10
        u=w*.5*math.sin(math.pi*a/2)
        v=d*.5*math.sin(math.pi*b/2)
        f=max(0,(1-(u*2/w)**4)*(1-(v*2/d)**4))**.5
        return (*pt(u,v),2.35+f*(h-2.35))
    for i in range(-14,14):
        for j in range(-10,10):
            q=[point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)]
            m='shMembrane' if (i+j)%2 else 'shPanel'
            if d>39 and -2<=i<2 and -1<=j<1:m='frost'
            s.mesh(g,'Bay2 '+m,q,[(0,1,2,3)])
    for i in range(-10,11,2):
        if abs(i)<4:continue
        for j in range(-10,10):
            s.rod(g,'Bay2 shRib',point(i,j),point(i,j+1),.045,4)


def service(s,g,p,h,cap):
    body=h-1.65
    slab(s,g,'sandstone',p,.21,body)
    for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
        length=math.dist(a,b)
        if length<2:continue
        n=max(1,round(body/3.5))
        step=body/n
        for j in range(n):
            panel(s,g,'Bay2 blueglass',a,b,(j+.25)*step,(j+.81)*step,.055,.04,.96)
            panel(s,g,'Bay2 frost',a,b,(j+.82)*step,(j+.98)*step,.19,.01,.99)
        bays=max(1,round(length/3.65))
        for i in range(1,bays):
            t=.12/length
            panel(s,g,'Bay2 stone',a,b,.5,body,.13,i/bays-t,i/bays+t)
    rim(s,g,p,body,'frost',.6,.75)
    inside=p.buffer(-.64,join_style='mitre')
    flat(s,g,cap,inside,body+.08)
    x,y=sp.maximum_inscribed_circle(inside).coords[0]
    ax,ay=p.bounds[:2]
    x=x*.33+(ax+5)*.67 if p.bounds[2]-ax>35 else x
    y=y*.33+(ay+5)*.67 if p.bounds[3]-ay>33 else y
    pad=rect(x,y,8,4.7).intersection(inside)
    if pad.area<6:
        pad=rect(*sp.maximum_inscribed_circle(inside).coords[0],5,3)
    slab(s,g,'haze',pad,body+.1,h-.23)
    slab(s,g,'frost',pad,h-.23,h)


def sport(s,g,x,y,w,d,a,base,colour,kind):
    at=frame(x,y,a)
    pad=rect(x,y,w,d,a)
    flat(s,g,base,pad,1.66)
    def mark(coords):
        for p,q in zip(coords,coords[1:]):
            ax,ay=at(*p)
            bx,by=at(*q)
            size=math.hypot(bx-ax,by-ay)
            dx,dy=.09*(ay-by)/size,.09*(bx-ax)/size
            s.mesh(g,'Bay2 ivory',[(u+t*dx,v+t*dy,1.76)
                   for u,v,t in [(ax,ay,1),(ax,ay,-1),(bx,by,-1),(bx,by,1)]],[(3,2,1,0)])
    def rod(p,q,m='frost',r=.089):
        s.rod(g,'Bay2 '+m,(*at(*p[:2]),p[2]+1.66),(*at(*q[:2]),q[2]+1.66),r,5)
    if kind=='football':
        b,l=w/2-3,d/2-3
        for i in range(0,16,2):
            flat(s,g,colour,rect(*at(0,(i-7.5)*d/16),w,d/16,a),1.69)
        mark([(9.15*math.cos(j*math.tau/48),9.15*math.sin(j*math.tau/48))for j in range(49)])
        for side in (-1,1):
            for u,v in [(19.8,16.35),(9.2,5.45)]:
                z=side*l;t=side*(l-v)
                mark([(-u,z),(-u,t),(u,t),(u,z)])
            rod((-3.66,z,2.45),(3.66,z,2.45))
            for u in (-3.66,3.66):
                rod((u,z,0),(u,z,2.45))
                rod((u,z+1.5*side,0),(u,z,2.45))
            for i in range(-4,5):rod((.75*i,z+side*1.5,0),(.75*i,z,2.45),'edge',.033)
    else:
        b,l=(3.04,6.7) if kind=='short' else (5.4,11.8)
        flat(s,g,colour,rect(x,y,2*b,2*l,a),1.71)
        for sign in (-1,1):
            if kind=='short':
                mark([(-b,sign*2.15),(b,sign*2.15)])
                mark([(0,sign*2.15),(0,sign*l)])
            else:
                mark([(sign*.75*b,-l),(sign*.75*b,l)])
                mark([(-.75*b,sign*6.38),(.75*b,sign*6.38)])
            rod((sign*(b+.4),0,0),(sign*(b+.4),0,1.05),'slate')
        if kind!='short':mark([(0,-6.38),(0,6.38)])
        for j in range(1,6):rod((-b-.4,0,.18*j),(b+.4,0,.18*j),'slate',.043)
        rod((-b-.4,0,1),(b+.4,0,1))
    mark([(-b,-l),(b,-l),(b,l),(-b,l),(-b,-l)])
    mark([(-b,0),(b,0)])
    if kind!='short':
        for p,q in zip(pad.exterior.coords,pad.exterior.coords[1:]):
            n=math.ceil(math.dist(p,q)/7)
            for i in range(n):
                u,v=[t+(r-t)*i/n for t,r in zip(p,q)]
                s.rod(g,'Bay2 steel',(u,v,1.66),(u,v,5.18),.08,5)
            for z in (2.35,5.15):s.rod(g,'Bay2 slate',(*p,z),(*q,z),.06,5)
    return pad


def build(s,d,plans):
    for m,c in COLOURS.items():s.mat('Bay2 '+m,c,.03,.69)
    entries=[];pads=[];counts={'football':0,'tennis':0,'short':0}
    def reserve(label,p,h):
        k='SH'+str(101+len(entries))
        g=ROOT+k
        entries.append((k,'沙河'+label+' '+str(len(entries)+1).zfill(2),sp.orient_polygons(p),float(h),g))
        return g
    for args in [(856,1727,63,49,-8,16),(925,1717,63,50,-8,16),(846,1679,62,32,-8,12)]:
        g=reserve('北侧球场拱顶馆',rect(*args[:5]),args[-1])
        hall(s,g,*args)
    main=union(rect(625,1697,31,49,-7),rect(678,1700,78,20,-7),rect(674,1707,24,13,-7))
    for p,h,c in [(main,13,'turf'),(rect(736,1765,43,10,-6),8,'soft'),
                  (rect(724,1727,43,10,-6),7,'clay'),(rect(766,1713,13,38,-22),6,'frost'),
                  (rect(1022,1723,42,17,-8),9,'frost'),(rect(1255,1688,64,13,-7),8,'frost'),
                  (rect(1261,672,23,80,-3),10,'shGreen')]:
        g=reserve('北侧运动场配套' if p.centroid.y>1500 else '东南运动场绿顶配套',p,h)
        service(s,g,sp.orient_polygons(p),h,c)
    for x,y,w,b,a,h in [(1166,1707,56,9,-8,4.5),(1161,1692,57,9,-8,4.5),
                         (1154,1677,59,9,-8,4.5),(1148,1665,59,7,-7,4.5),
                         *[(597-j*2,1722-j*15,20,11,-6,5.8)for j in range(4)]]:
        p=rect(x,y,w,b,a)
        g=reserve('北侧条形棚',p,h)
        pt=frame(x,y,a)
        for sign in (-1,1):
            u=sign*b/2
            s.mesh(g,'Bay2 '+('slate' if w>30 else 'frost'),
                   [(*pt(t,v),z)for t,v,z in [(-w/2,0,h),(w/2,0,h),(w/2,u,h-.82),(-w/2,u,h-.82)]],[(0,1,2,3)])
            n=math.ceil(w/7)
            for i in range(n+1):
                xy=pt((w-.5)*(i/n-.5),u*.92)
                s.rod(g,'Bay2 steel',(*xy,.22),(*xy,h-.7),.13,6)
    def court(x,y,w,b,a,m,c,kind='tennis'):
        counts[kind]+=1
        g=GROUND+('North ' if y>1500 else 'South ')+kind
        pads.append(sport(s,g,x,y,w,b,a,m,c,kind))
    court(571,1682,14,31,-7,'shBlue','shInk')
    for x,y in [(992,1687),(1011,1684)]:court(x,y,18,36,-8,'shClay','shOrange')
    for x,y in [(1030,1681),(1049,1678),(1058,1715),(1077,1712),(1095,1709)]:
        court(x,y,17,34,-8,'shGreen','shClay')
    court(1083,1681,15,34,82,'shGreen','shClay')
    for x,y in [(1222,1654),(1239,1651),(1256,1648),(1228,1617),(1245,1614),(1239,1579)]:
        court(x,y,16,33,-8,'shLead','shDark')
    court(1295,1612,60,101,-3,'shField','shLight','football')
    court(1192,604,71,100,0,'shField','shLight','football')
    for i,y in enumerate([528,526,524,522,529,529]):
        court(1044+i*18.5,y,17.2,34,0,'shBlue','shInk')
    for y in [674,693]:
        for j in range(6):
            court(1172+j*10, y,9.65,17,0,'shCobalt','shInk','short')
    pads.append(rect(1198,714,39,19).buffer(1.8))
    flat(s,GROUND+'South blue apron','shDeck',pads[-1],1.66)
    for y in (582,630):
        for j in range(5):
            p=rect(1229.1+j*.94,y,.9,26)
            slab(s,GROUND+'South stands','shSeat',p,.2,2+j*.34)
            pads.append(p)
    structures=union(*(e[2]for e in entries))
    courts=union(*pads)
    blocks=union(structures,courts)
    bounds=(530,485,1348,1795)
    protected=union(*[surface(d,k,bounds)for k in ('road','viaduct','pond','path')],
                    *[p for p in plans.values()if p.intersects(box(*bounds))])
    zone=union(box(530,1657,1328,1790),box(1180,1545,1330,1660),box(1035,485,1285,735))
    paving=union(blocks.buffer(3.3,quad_segs=3),
                rect(1197,685,69,35),rect(1296,1555,68,12,-3),rect(796,1718,26,75,-8),
                LineString([(565,1664),(734,1664),(756,1701)]).buffer(3.7))
    paving=paving.intersection(zone).difference(protected.buffer(.9)).difference(structures)
    flat(s,GROUND+'Aprons','concrete',paving,1.48)
    ground=union(paving,blocks)
    stats={**counts,'structures':len(entries),'ground_m2':round(ground.area),
           'encroachment_m2':round(ground.intersection(protected).area,4),
           'overlap_m2':round(sum(e[2].area for e in entries)+sum(p.area for p in pads)-blocks.area,4)}
    assert stats['encroachment_m2']==stats['overlap_m2']==0,stats
    for k,_,p,h,g in entries:
        assert p.is_valid and p.geom_type=='Polygon'
        assert abs(max(max(b.p[1::3])for b in s.groups[g].values())-h)<.01,k
    return entries,ground,stats
