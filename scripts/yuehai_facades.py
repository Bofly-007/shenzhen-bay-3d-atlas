"""Architectural revisions in Yuehai. Reuse the atlas projection and storey heights."""
import math
import shapely as sp
from shapely.affinity import scale
import numpy as np
from atlas2_audit import shape
from atlas2_sites import parts,rim,slab,tree
from yuehai_streets import flat,line
from one_bay import panel
from mixc import GROUP as MALL

TOWER='Landmarks/Lakefront skyline/'
HOTEL='Landmarks/Andaz Shenzhen Bay'
HOMES=['I0322','I0323','I0324','I0325']
ECO=['B2666','B2390','B2667','B2706','B2735','B2708','B2840']
HENG=['B2925','B2919','B2916']
LENOVO=['B2881','B2908']
RETAIL=['B2816','B2593','B1501','B2787','B2812','B1559','B1537','B1560']
PHASE1={'B2816','B2593','B1501','B2787'}
NEW_MALL=MALL+'/Terraces'
STYLES={'porcelain':'ece9dc','chalk':'d7d3c6','home':'b9b3a3','soffit':'73796e','frame':'c6d0cd',
        'grille':'798688','blue':'587681','indent':'465e68','glass':'819ca6','hotel':'5d7787',
        'suite':'77909d','bronze':'a77e55','screen':'bfc3ba','skin':'739697','tile2':'9b9a91',
        'roofglass':'728b8c','grass':'93ad70','solar':'566d79','patio':'d3c7ad'}


def material(s):
    for k,v in STYLES.items():
        shiny=k in ('bronze','glass','skin','hotel','blue','frame','suite')
        s.mat('Bay2 '+k,'#'+v,.21 if shiny else .03,.39 if shiny else .7)


def sides(p):
    for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
        L=math.dist(a,b)
        if L>.06:yield a,b,L


def desk(s,g,a,b,t,w,z,d,h,m,offset=0):
    dx,dy=b[0]-a[0],b[1]-a[1]
    L=math.hypot(dx,dy)
    s.box(g,'Bay2 '+m,a[0]+dx*t+dy/L*offset,a[1]+dy*t-dx/L*offset,z,w,d,h,
          math.degrees(math.atan2(dy,dx)))


def plant(s,g,p,h,profile):
    """Keep equipment contained in the cap and below the recorded top elevation."""
    rim(s,g,p,h,'chalk',.36,.83)
    inner=p.buffer(-1.35,join_style='mitre')
    if inner.is_empty:return
    flat(s,g,'tile2',inner,h+.08)
    cx,cy=p.centroid.coords[0]
    a,b,L=max(sides(p.minimum_rotated_rectangle),key=lambda edge:edge[2])
    angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    short=p.minimum_rotated_rectangle.area/L
    def local(x,y):
        c=math.cos(math.radians(angle));q=math.sin(math.radians(angle))
        return cx+x*c-y*q,cy+x*q+y*c
    def block(x,y,w,d,lo,H,m):
        x,y=local(x,y)
        if not inner.contains(sp.Point(x,y).buffer(math.hypot(w,d)/2)):return
        s.box(g,'Bay2 '+m,x,y,h+lo,w,d,H,angle)
    if profile=='home':
        block(0,0,6.5,6.4,.09,2.36,'home')
        block(0,0,6.95,6.85,2.45,.29,'porcelain')
        for i in range(-2,3):block(i,0,.68,4.7,2.74,.12,'grille')
        for i in (-1,1):block(0,5.3*i,3,1.8,.1,1.18,'chalk')
        return
    block(0,0,min(12,L*.30),min(7,short*.28),.09,2.35,'wall')
    block(0,0,min(12,L*.30)+.4,min(7,short*.28)+.4,2.44,.29,'chalk')
    for sign in (-1,1):
        for i in range(-2,3):
            x=i*min(4.3,L/7)
            y=sign*short*.305
            block(x,y,3.05,2.9,.12,1.22,'grille')
            block(x,y,2.47,2.42,1.34,.19,'screen')
            block(x,y,1.53,1.52,1.53,.13,'indent')
        for i in range(-2,3):
            block(sign*L*.345,i*1.51,3.2,1.31,.12,.45,'solar')
    if profile=='tech':
        for a,b,L in sides(p.buffer(-.82,join_style='mitre')):
            line(s,g,[a,b],'frame',h+3.23,.19)
            for t in (.03,.5,.97):desk(s,g,a,b,t,.22,h+.2,.23,3,'frame')


def dwelling(s,g,p,top,which):
    h=top-2.94
    slab(s,g,'home',p,.23,h)
    levels=22
    for j,(a,b,L) in enumerate(sides(p)):
        if L<3.7:continue
        columns=max(2,round(L/3.65))
        face=abs((b[0]-a[0])/L)>.5
        balcony=face and L>6.8
        for c in range(columns):
            t=(c+.5)/columns
            panel(s,g,'Bay2 blue',a,b,3.92,h-.51,.035,(c+.13)/columns,(c+.87)/columns)
            if c==0 or c==columns-1:
                desk(s,g,a,b,(c+.055)/columns,.26,3.9,.21,h-3.91,'porcelain',.115)
            panel(s,g,'Bay2 frame',a,b,4,h-.47,.064,t-.054/L,t+.054/L)
        for i in range(levels):
            z=3.88+i*(h-4.15)/levels
            panel(s,g,'Bay2 chalk',a,b,z,z+.68,.11)
            if balcony:
                w=min(L*.83,9.45)
                t=.49 if which<2 else (.39 if j%2 else .61)
                desk(s,g,a,b,t,w,z,.96,.23,'porcelain',.47)
                panel(s,g,'Bay2 screen',a,b,z+.23,z+1.01,.929,t-w/L*.48,t+w/L*.48)
                panel(s,g,'Bay2 porcelain',a,b,z+.99,z+1.14,.956,t-w/L*.5,t+w/L*.5)
        if balcony:
            desk(s,g,a,b,.5,L*.87,h-.37,1.23,.34,'porcelain',.52)
    plant(s,g,p,h,'home')


def office(s,g,p,top,kind,k):
    h=top-3.6
    count={'B2925':66,'B2916':52,'B2919':52,'B2908':42,'B2881':28,'B2917':57,
           'I0327':13}.get(k,max(9,round(h/4.25)))
    base={'tech':'skin','heng':'glass','hotel':'hotel','lenovo':'blue','utility':'chalk'}[kind]
    slab(s,g,base,p,.23,h)
    for a,b,L in sides(p):
        if L<1.5:continue
        bays=max(2,round(L/({'hotel':4.25,'tech':3.45,'heng':2.66,'utility':2.4}.get(kind,3.2))))
        if L<5:
            panel(s,g,'Bay2 frame',a,b,.5,h,.055)
            continue
        panel(s,g,'Bay2 indent',a,b,.3,6.15,.035)
        for i in range(bays):
            start=i/bays;end=(i+1)/bays
            if kind=='hotel':
                panel(s,g,'Bay2 suite',a,b,83,h-.34,.042,start+.06/bays,start+.46/bays)
                for z,span in [(19,9.5),(60.4,5.7),(92,5),(176,4.5),(222,5.3),(237,5.25)]:
                    panel(s,g,'Bay2 indent',a,b,z,z+span,.115,start+.1/bays,end-.1/bays)
            elif kind=='utility':
                panel(s,g,'Bay2 glass',a,b,3.9,h-.65,.05,start+.1/bays,end-.1/bays)
            elif kind=='heng' and i%4 in (0,3):
                panel(s,g,'Bay2 suite',a,b,6,h-.4,.044,start,end)
            elif kind=='tech' and i%3==0:
                panel(s,g,'Bay2 glass',a,b,6,h-.31,.046,start,end)
            elif kind=='lenovo' and i%5==1:
                panel(s,g,'Bay2 skin',a,b,6,h-.23,.05,start,end)
            w=.26 if kind=='hotel' else .16
            desk(s,g,a,b,(i+.06)/bays,w,.45,.28,h-.48,'frame' if kind!='utility' else 'porcelain',.16)
            if kind=='hotel':
                for t in (.36,.66):
                    panel(s,g,'Bay2 frame',a,b,6,h,.148,start+(t-.012)/bays,start+(t+.012)/bays)
        for level in range(1,count):
            z=6+(h-7)*(level-1)/(count-1)
            wide=kind not in ('hotel','utility') and level in [count//3,2*count//3]
            color='porcelain' if kind=='utility' else 'indent' if wide else 'frame' if kind in ('tech','heng') else 'blue'
            depth=.93 if kind=='utility' else 1.28 if wide else .18
            panel(s,g,'Bay2 '+color,a,b,z,z+depth,.089)
        if kind in ('heng','hotel','lenovo'):
            for t in (.025,.975):desk(s,g,a,b,t,.55,.61,.46,h-.65,'frame',.22)
        if kind=='tech':
            for t in (.08,.92):
                desk(s,g,a,b,t,.58,6,.52,h-6,'porcelain',.24)
    plant(s,g,p,h,kind)
    if kind!='tech':
        for a,b,L in sides(p):
            panel(s,g,'Bay2 grille',a,b,h-.02,top-.37,.03)
            if L>6:
                for i in range(3):panel(s,g,'Bay2 screen',a,b,h+.57+i, h+.77+i,.064)
        rim(s,g,p,top-.37,'frame',.61,.37)


def retail(s,e):
    polys={k:shape(v) for k,v in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    for j,k in enumerate(RETAIL):
        p=sp.orient_polygons(polys[k]); h=rows[k][5]
        g=NEW_MALL+('/East' if k in PHASE1 else '/West')
        occupied=sp.union_all([q for i,q in polys.items() if i!=k and rows[i][5]>=h and p.intersects(q)])
        usable=p.difference(occupied.buffer(1.1)).buffer(-.52,join_style='mitre')
        if usable.is_empty:continue
        flat(s,g,'tile2',usable,h+.075)
        rim(s,g,usable,h+.09,'porcelain',.43,.59)
        for a,b,L in sides(p):
            if L<15:continue
            # Projecting shopfront eaves, held back at the corners.
            if not occupied.intersects(sp.LineString([a,b])):
                desk(s,g,a,b,.5,L*.92,h-1.07,.83,.81,'chalk',.43)
                for t in (.18,.48,.78):
                    desk(s,g,a,b,t,L*.286,max(8.5,h*.54),.64,h*.34,'bronze',.39)
                desk(s,g,a,b,.5,L*.88,7.34,1.62,.41,'porcelain',.75)
        edge=usable.buffer(-1.6)
        beds=edge.difference(edge.buffer(-4.7))
        beds=beds.intersection(sp.union_all([sp.Point(a).buffer(11+6*(i%3),quad_segs=5)
                                             for i,a in enumerate(p.exterior.coords[:-1]) if i%2==0]))
        slab(s,g,'grass',beds,h+.08,h+.52)
        for i,bed in enumerate(parts(beds)):
            if bed.area<22:continue
            for n,d in enumerate(range(4,int(bed.exterior.length/2),12)):
                pt=bed.exterior.interpolate(d)
                if usable.contains(pt.buffer(1.37)):tree(s,g,pt.x,pt.y,h+.33,1.5,i+n+j)
        for bay in parts(usable.buffer(-6.5,join_style='mitre')):
            if bay.area<62:continue
            cluster=scale(bay,.44,.33,origin='centroid').intersection(bay)
            lawn=bay.difference(cluster.buffer(3.7)).buffer(-1.35)
            for strip in parts(lawn):
                if strip.area<45:continue
                slab(s,g,'patio',strip,h+.1,h+.31)
                flat(s,g,'grass',strip.buffer(-.44),h+.34)
                for i,d in enumerate(np.arange(2,strip.exterior.length,10.5)):
                    a=strip.exterior.interpolate(d)
                    if usable.contains(a.buffer(2.65)):
                        tree(s,g,a.x,a.y,h+.29,1.98,i)
            slab(s,g,'wall',cluster,h+.1,h+1.08)
            rim(s,g,cluster,h+1.08,'chalk',.36,.29)
            flat(s,g,'roofglass',cluster.buffer(-.55),h+1.11)
            for side in parts(cluster):
                x,y,X,Y=side.bounds
                for a in np.arange(x+1,X,3.5):
                    strip=sp.box(a,y,a+.22,Y).intersection(side)
                    flat(s,g,'screen',strip,h+1.2)


def refine(s,e):
    rows={r[0]:r for r in e['cityIndex']}
    changes={}
    for k in [*HOMES,'I0327',*ECO,*HENG,*LENOVO,'B2917']:
        r=rows[k]
        p=sp.orient_polygons(shape(e['footprints'][k]))
        if k.startswith('I'):g=e['districtRevisionProjects'][k]
        elif k in ECO:g='Buildings/Ecocity/'+k
        elif k=='B2917':g=HOTEL
        else:g=TOWER+r[1].split(' · ')[-1]
        kind='hotel' if k=='B2917' else 'utility' if k=='I0327' else 'tech' if k in ECO else 'heng' if k in HENG else 'lenovo'
        if k in HOMES:
            dwelling(s,g,p,r[5],HOMES.index(k))
            kind='home'
        else:office(s,g,p,r[5],kind,k)
        changes[k]=(g,kind)
    retail(s,e)
    return changes
