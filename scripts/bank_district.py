"""Faceted CMB envelope, CITIC lanterns, the shared street and plazas."""
from math import sin,cos,pi,dist
import numpy as np
import shapely as sp
from shapely.geometry import Point,LineString,box
from hq_site_streets import GROUP,MAPPED
from shenwan_courts import island,clean
from yuehai_streets import surface,flat
from atlas2_sites import slab,rim,parts,tree
from one_bay import panel
from bay_blocks import union,oval,rect
from cmb import GROUP as CMB
from hq_citic import BASE as CITIC

MAIN=CMB+'Main tower/'
ROAD=GROUP+'Mapped construction corridors'
REPLACE={ROAD,MAIN+'South scalloped curtain wall',MAIN+'Steel profiles and fine diagonals'}
CODES=('B3021 B2445 B2446 B2861 B2862 B2797 B2798 B2799 B2800 B2801 B2802 '
       'B3018 B2748 B1502 B1503 H0400').split()
BANK_PIC='https://www.arcgis.com/home/webmap/viewer.html?center=113.96512,22.52465&level=19&basemap=satellite'
FACADE='https://www.skyscrapercenter.com/building/china-merchants-bank-global-headquarters-main-tower/42765'


def trade(s,plans,rows,groups):
    edges=[1936.3,1947.9,1959.7,1971.8,1983.6,1995.6,2007.4]
    # Six round bays. A faceted inner surface with bevelled edges picks
    # up the alternating triangular panes visible in the Sanxin photographs.
    g=MAIN+'Folded glazing'
    for i,top in enumerate((300.,340.,393.,393.,340.,300.)):
        a,b=edges[i:i+2]
        width=(b-a)/2
        x=(a+b)*.5
        y=700.64 if i not in (2,3) else 707.39
        recess=([73,146,219] if i in (0,5) else [124,240] if i in (1,4) else [124,240,340])
        levels=sorted(set([.45,top,*np.arange(5,top,5),*[h for r in recess for h in (r,r+5.4)]]))
        def at(j,h,dr=0):
            t=(j/6-.5)*pi
            return x+(width+min(.015,dr))*sin(t),665.8-(5.18+dr)*cos(t),h
        for lo,hi in zip(levels,levels[1:]):
            hollow=any(z<=(lo+hi)/2<z+5.4 for z in recess)
            for j in range(6):
                if hollow:
                    s.mesh(g,'Bay2 glassD',[at(j,lo,-.8),at(j+1,lo,-.8),
                                            at(j+1,hi,-.8),at(j,hi,-.8)],[(0,1,2,3)])
                    for h in (lo,hi):
                        if h not in recess and h-5.4 not in recess:continue
                        s.mesh(g,'Bay2 stoneSilver',[at(j,h,-.8),at(j+1,h,-.8),
                                                     at(j+1,h,.03),at(j,h,.03)],[(0,1,2,3)])
                    continue
                p=[at(j,lo),at(j+1,lo),at(j+1,hi),at(j,hi)]
                c=at(j+.5,(lo+hi)*.5,.54)
                for k,key in enumerate(('bkSky','bkMid','bkDeep','bkSteel')):
                    u,v=p[k],p[(k+1)%4]
                    s.mesh(g,'Bay2 '+key,[u,v,c],[(0,1,2)])
                    # Bevel two edges of each half-cell instead of attaching
                    # a single coplanar decal to the round cylinder.
                    if k%2==0:
                        t=tuple(np.add(u,np.subtract(v,u)*.034))
                        bevel=np.array([u,c,t])-[0,.022,0]
                        s.mesh(g,'Bay2 bkEdge',bevel,[(0,1,2)])
            if hi<top-1:
                for j in (0,6):
                    s.rod(g,'Bay2 bkEdge',at(j,lo),at(j,hi),.155,6)
        for j in range(1,7):
            xx=a+j*(b-a)/7
            panel(s,g,'Bay2 bkEdge',(b,y),(a,y),.45,top,.15,(b-xx)/ (b-a),(b-xx+.105)/(b-a))
        for z in range(5,int(top)-1,5):
            panel(s,g,'Bay2 bkEdge',(b,y),(a,y),z,z+.19,.15)
        for side in (-1,1):
            adj=i+side
            start=(300.,340.,393.,393.,340.,300.)[adj] if 0<=adj<6 else 2
            if start>=top:continue
            xx=b if side==1 else a
            for yy in range(667,int(y),3):
                s.rod(g,'Bay2 stoneSilver',(xx+.17*side,yy,start),(xx+.17*side,yy,top-.28),.135,5)
            for z in range(int(start)+4,int(top)-1,5):
                s.mesh(g,'Bay2 bkEdge',[(xx+.2*side,t,h) for t,h in [(666,z),(y,z),(y,z+.24),(666,z+.24)]],[(0,1,2,3)])
        roof=box(a+.73,666,b-.73,y-.77).union(oval(x,666,width-.81,4.4))
        rim(s,g,roof,top-.24,'bkEdge',.48,.24)
        if i in (2,3):
            inner=box(a+1.23,667,b-1.23,y-1)
            flat(s,g,'roofSea',inner,top-.09)
            for j in range(10):
                flat(s,g,'bkEdge',rect(x,669+3.6*j,8,.35),top-.035)
            for z in range(383,393,2):
                panel(s,g,'Bay2 bkSteel',(b,y),(a,y),z,z+.47,.28)
        else:
            inner=box(a+1.23,667,b-1.23,y-1.64)
            flat(s,g,'courtFern',inner,top+.09)
            flat(s,g,'stoneSilver',rect(x,682,1.22,31),top+.12)
            for yy in (673,685,693):
                slab(s,g,'bkEdge',rect(x-2,yy,2.95,4.12),top+.09,top+.61)
                flat(s,g,'roofSea',rect(x-2,yy,2.6,3.83),top+.64)
    for k in CODES[1:11]:
        p=sp.orient_polygons(plans[k])
        g=groups[k]+'/Screen and roof garden'
        h=rows[k][5]
        high=h>30
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            length=dist(a,b)
            if length<.7:continue
            n=max(1,round(length/2.3))
            for j in range(n):
                panel(s,g,'Bay2 bkEdge',a,b,1.25,h-.08,.32,j/n,(j+.082)/n)
            for z in range(4,round(h),4):
                panel(s,g,'Bay2 siteWhite',a,b,z-.43,z+.11,.37)
                if high:panel(s,g,'Bay2 glassD',a,b,z+.14,z+.52,.34)
        interior=clean(p.buffer(-.76))
        flat(s,g,'stoneSilver',interior,h+.05)
        for q in parts(interior.buffer(-.73)):
            flat(s,g,'roofSea' if high else 'courtLeaf',q,h+.085)
            if high:
                x,y=q.centroid.coords[0]
                for dx in (-10.71,0,10.71):
                    shade=rect(x+dx,y,8.4,31.7).intersection(q.buffer(-.52))
                    flat(s,g,'glassD',shade,h+.135)
                    for j in range(-13,14,2):
                        flat(s,g,'stoneSilver',rect(x+dx,y+j,8.5,.21).intersection(shade),h+.174)
            else:rim(s,g,q,h+.08,'houseIvory',.42,.10)


def credit(s,plans,rows,groups):
    for k in ('B3018','B2748'):
        h=rows[k][5]
        z0=rows[k][6]
        g=groups[k]+'/Silver crown'
        p=sp.orient_polygons(plans[k])
        x,y=p.centroid.coords[0]
        # Crown has an inner frame and a radial maintenance lattice.
        inner=p.buffer(-1.24)
        flat(s,g,'bkDeep',inner,h-.16)
        head=rect(x,y,21.5 if h>200 else 13.2,18.3 if h>200 else 11.6).buffer(1.73)
        flat(s,g,'stoneSilver',head,h-.035)
        for t in range(0,360,10):
            dx,dy=cos(t*pi/180),sin(t*pi/180)
            segment=LineString([(x,y),(x+45*dx,y+45*dy)]).intersection(inner.difference(head))
            flat(s,g,'bkEdge',segment.buffer(.181),h-.018)
        for b in [0,1,2]:
            rim(s,g,inner.buffer(-b*1.17),h-.13,'bkEdge',.25,.13)
        # Keep the cylindrical corners; repeat a deep fin on the flat
        # inter-window axes and a sunshade every fourth spandrel.
        for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
            n=max(1,round(dist(a,b)/2.67))
            for j in range(n):
                panel(s,g,'Bay2 bkSteel',a,b,z0+.24,h-.3,.162,j/n,(j+.12)/n)
                panel(s,g,'Bay2 bkEdge',a,b,h-6.82,h,.34,j/n,(j+.21)/n)
            for z in range(round(z0)+4,int(h)-4,4):
                if k=='B3018' and z<72 and min(a[1],b[1])<669:continue
                panel(s,g,'Bay2 bkSteel' if z%12 else 'Bay2 bkEdge',a,b,z,z+.255,.223)
                if z%12==0:panel(s,g,'Bay2 bkDeep',a,b,z+.32,z+.84,.209)
            for frac in ([.29,.55,.77] if k=='B3018' else [.30,.67]):
                z=round(h*frac)
                for j in range(4):panel(s,g,'Bay2 bkEdge',a,b,z+j*.47,z+.11+j*.47,.32)
    # A second rib lattice follows the same bent roof sections as the
    # existing atrium. Stop short of the highest point (72 metres).
    g=groups['H0400']+'/Vault supports'
    rows0=[(667.55,1790.3,1838.6,71.89),(665,1790.2,1838.5,62),(660,1790.1,1838.8,51),
           (651,1790,1839,40.8),(639,1790.2,1839.7,34.5),(627.5,1790.6,1840.1,32.1),
           (620.2,1791,1840.3,31.5),(618.2,1791.2,1840.35,30),(604.2,1792.2,1840.1,29.1),
           (596.5,1792.8,1838.9,28.65),(594.8,1793,1838,27.65),(581.2,1793.6,1833.3,27),
           (570.8,1794.3,1832.8,26.7),(560,1795.4,1832.3,26.2)]
    def pt(r,i):
        y,a,b,h=r
        return a+(b-a)*i/11,y,h-.3*abs(2*i/11-1)-.38
    for j,(a,b) in enumerate(zip(rows0,rows0[1:])):
        for i in range(12):
            s.rod(g,'Bay2 bkEdge',pt(a,i),pt(b,i),.248 if i in (0,11) else .101,6)
            if i<11 and j%2==0:s.rod(g,'Bay2 bkSteel',pt(a,i),pt(b,i+1),.118,5)
    for k in ['B1502','B1503']:
        g=groups[k]+'/Court terraces'
        roof=clean(plans[k].buffer(-1.12).difference(union(plans['B2748'],plans['H0400']).buffer(.36)))
        flat(s,g,'stoneSilver',roof,15.052)
        for p in parts(roof.buffer(-.82)):
            plant=p.difference(p.buffer(-1.81))
            flat(s,g,'courtLeaf',plant,15.096)
            for i in range(0,int(p.exterior.length),6):
                x,y=p.exterior.interpolate(i).coords[0]
                if not roof.covers(Point(x,y).buffer(.6)):continue
                flat(s,g,'hedge',oval(x,y,.68,.61),15.135)
        for x,y,dx,dy in [(1810,514,9,28),(1859,514,10,27),(1837,534,26,5),(1796,564,5.5,32)]:
            plate=rect(x,y,dx,dy).intersection(roof)
            flat(s,g,'roofSea',plate,15.119)
            for i in range(int(-dy/2),int(dy/2),2):
                flat(s,g,'siteWhite',rect(x,y+i,dx,.27).intersection(plate),15.154)


def boulevard(s,plans,d):
    lanes=[LineString(p) for _,_,_,p in MAPPED]
    west,east,link=lanes
    shell=union(west.buffer(4,cap_style='flat'),east.buffer(4,cap_style='flat'),
                link.buffer(3.25,cap_style='flat'))
    cross=surface(d,'road',(1880,421,2100,783))
    span=sp.Polygon([*west.coords,*east.coords])
    gaps=union(cross.buffer(2.4),link.buffer(6.9),box(2036,449,2070,467),box(2036,730,2070,767))
    median=clean(span.difference(shell.buffer(.23)).difference(gaps).buffer(-.86).buffer(.86))
    approach=box(2047.7,447.95,2062,453.5)
    avenue=clean(union(span,shell,approach).buffer(2.83).buffer(-2.83))
    walk=clean(avenue.buffer(1.85,join_style='round').difference(avenue).difference(cross.buffer(.68)))
    buildings=sp.union_all([p for p in plans.values() if p.intersects(avenue.buffer(4))])
    assert avenue.intersection(buildings).area<.01
    walk=clean(walk.difference(buildings.buffer(.58)))
    # Match both endpoints to the surrounding pair of through roads.
    flat(s,ROAD,'roadGrey',avenue,1.845)
    flat(s,ROAD,'roadside',walk,1.865)
    slab(s,ROAD,'stoneSilver',median,1.84,2.03)
    flat(s,ROAD,'courtFern',median.buffer(-.24),2.055)
    count=0
    for p in parts(median.buffer(-.91)):
        x,y,X,Y=p.bounds
        for b in np.arange(y+3,Y-2,12.25):
            seg=LineString([(2029,b),(2075,b)]).intersection(p)
            if seg.length<.38:continue
            tree(s,ROAD,seg.centroid.x,b,2.08,1.35,count)
            count+=1
    for line in lanes:
        for i in range(8,int(line.length)-5,8):
            a,b=line.interpolate(i),line.interpolate(i+3.3)
            segment=LineString([a,b]).buffer(.105,cap_style='flat')
            if line is link:
                if a.x>2039 or a.x<1907:continue
            elif segment.intersects(gaps):continue
            flat(s,ROAD,'lineWhite',segment,1.905)
        for sign in (-1,1):
            margin=line.offset_curve(sign*(2.94 if line is link else 3.77)).buffer(.089)
            flat(s,ROAD,'roadside',margin.difference(cross.buffer(1.1)).difference(
                    box(2038,620,2068,642)),1.912)
    for y in [465,623,641,731]:
        for i in range(12):
            x=2044+i*1.85
            q=rect(x,y,.77,3.1).intersection(shell)
            flat(s,ROAD,'lineWhite',q,1.92)
    for line in lanes[:2]:
        for xy in [line.coords[0],line.coords[-1]]:assert cross.distance(Point(xy))<.1
    return union(avenue,walk),dict(median_trees=count,building_overlap_m2=round(avenue.intersection(buildings).area,3),
        joined_endpoints=4)


def relocate(base,d,plans):
    """Move whole matched crowns and trunks away from the realigned intersections."""
    from city_detail import indexed
    from replace_mapped_parts import _array
    from hq_site_streets import surfaces
    roads=union(surface(d,'road',(1990,400,2110,808)),*surfaces())
    targets=[(2053.9,754.4),(2053.9,460.1),(2057.8,736.2),(2054,443.7),(2057.7,752.6)]
    to=[(2034,727),(2037,475),(2069,718),(2037,484),(2069,730)]
    for x,y in to:
        assert roads.distance(Point(x,y))>2.7 and all(p.distance(Point(x,y))>2.7 for p in plans.values())
    counts=np.zeros(len(targets),int)
    for n,m,p in indexed(base):
        if n!='Landscape/Street canopy':continue
        size=16 if m=='Urban bark' else 77
        v=_array(*base,p['attributes']['POSITION']).reshape(-1,size,3)
        assert v.flags.writeable
        xy=v.mean(axis=1)[:,[0,2]]*[1,-1]
        for i,(a,b) in enumerate(zip(targets,to)):
            match=np.flatnonzero(np.linalg.norm(xy-a,axis=1)<.21)
            for j in match:
                v[j]+=np.array([b[0]-a[0],0,a[1]-b[1]])
                counts[i]+=1
    assert (counts==2).all(),counts
    return len(to)


def build(s,plans,rows,d,groups):
    for k,c in dict(bkDeep='35596d',bkMid='66899d',bkSky='8da9b9',
                    bkSteel='849ca6',bkEdge='d7e1df').items():
        s.mat('Bay2 '+k,c,.2,.39)
    trade(s,plans,rows,groups)
    credit(s,plans,rows,groups)
    roads,stats=boulevard(s,plans,d)
    roads=union(roads,surface(d,'road',(1750,411,2077,767)))
    built=union(*(p for p in plans.values() if p.intersects(box(1750,411,2077,767))))
    land=box(1777,461,2038,736)
    paths=[([(1889,451),(1888,510),(1890,603),(1887,669),(1888,742)],4.3),
           ([(1971,453),(1971,503),(1973,552),(1972,616),(1971,653),(1951,665)],3.95),
           ([(1900,550),(1947,548),(1972,558),(2010,547),(2039,553)],2.31),
           ([(1782,479),(1820,479),(1853,476),(1881,478),(1914,465),(2025,466)],2.36),
           ([(1780,667),(1844,660),(1886,678),(1930,683),(2009,703),(2038,722)],2.7)]
    stats['garden_trees']=island(s,'Landscape/Bank courts',land,roads,built,paths,
        land.difference(built.buffer(5.15)),588,z=1.78,density=6.48)
    return stats
