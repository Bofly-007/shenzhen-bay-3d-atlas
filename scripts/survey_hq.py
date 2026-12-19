"""Site-specific envelope corrections. All lengths in local metres."""
import math
import shapely as sp
from shapely.geometry import Point, Polygon, LineString, box
from shenwan_courts import flat, slab, rim, tree, oval, rect, union, curve, parts, clean, panel, groves
from super_campus import belt
from hq_terraces import ANNEXES, mullions, GROUP, SHELL
from hq_registration import PARTS, key

BANK='Projects/CMB Headquarters/'
REMOVE={GROUP+'/South entrance',SHELL+'South gallery returns'}
HOMES='B3011 B2694 B2542 B2543 B2886 B2665'.split()
OFFICE=['B3013','B3014']
LOW='B2791 B2792 B2793 B2794 B2946 B2224'.split()
HUI=[*HOMES,*OFFICE,*LOW,'B1411','B2555','B2761']
LINK='https://www.gooood.cn/china-merchants-bank-hq-tops-out-by-foster-partners.htm'
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.9643,22.5271&level=19&basemap=satellite'


def colors(s):
    for k,col in dict(colonnade='d9d9d2',cmbMetal='e5e4df',cmbGlass='698697',cmbTint='536e7d',
            cmbGarden='628052',unitRoof='b3b8b6',vent='768387',aqua='709d9d',copper='a89068',
            cloudGrey='8f9da0',soil='b4ab94',cedar='799257',brownStone='b99b7e').items():
        s.mat('Bay2 '+k,col,.12,.48)


def banks(s,d,groups,plans):
    # The registered pick areas are the hulls of the three strips, so using
    # the hull itself as a floor plate loses both the lobes and the skyline.
    result={}
    for code in ANNEXES:
        g=groups[code]
        data=[]
        for h,lo,_,center,rings,_,_ in d['buildings']:
            if 'CMB/'+g.rsplit('/',1)[1]!=PARTS.get(key(*center,h,lo)):continue
            p=Polygon(rings[0],rings[1:])
            data.append((108.8 if h==107 else h,p))
        assert len(data)==3
        data.sort(key=lambda item:-item[0])
        result[code]=[h for h,_ in data]
        assert all(abs(p.centroid.x-1971.85)>abs(q.centroid.x-1971.85)
                   for (_,p),(_,q) in zip(data,data[1:]))
        # Mapped sections overlap slightly. Keep only the exposed skin and
        # the planted part of each roof, including the rounded ends.
        covered=Polygon()
        for n,(h,p) in enumerate(data):
            part=g+'/Parallel bay '+str(n+1)
            p=sp.orient_polygons(p)
            assert p.difference(plans[code].buffer(.35)).area<.1
            shell=p.buffer(-.13,quad_segs=4).difference(covered)
            glass=p.buffer(-.47).difference(covered.buffer(-.25))
            slab(s,part,'cmbGlass' if n!=1 else 'cmbTint',glass,.24,h-.94)
            mullions(s,part,glass,1.1,h-.93,1.95,'colonnade',.118,.09)
            # Repeat the horizontal blades at the actual height of each strip.
            floors=round(h/4.1)
            for j in range(1,floors):
                z=(h-1.05)*j/floors
                for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
                    panel(s,part,'Bay2 cmbMetal',a,b,z-.36,z+.12,.027)
                    panel(s,part,'Bay2 cmbTint',a,b,z-.79,z-.36,-.092)
            slab(s,part,'cmbMetal',shell,h-1.04,h-.36)
            rim(s,part,shell,h-.37,'tin',.29,.37)
            roof=shell.buffer(-.65)
            flat(s,part,'cmbGarden' if n else 'vent',roof,h-.32)
            if not n:
                x,y=p.centroid.coords[0]
                flat(s,part,'shadowGlass',roof.buffer(-.88),h-.26)
                for j in range(-19,20,2):
                    flat(s,part,'cloudGrey',rect(x,y+j,8.13,.31).intersection(roof),h-.18)
            else:
                walk=LineString([(p.centroid.x,p.bounds[1]+3.5),(p.centroid.x,p.bounds[3]-3.5)])
                flat(s,part,'paver',walk.buffer(1.01).intersection(roof),h-.24)
                for j in range(8):
                    x,y=walk.interpolate(2.5+4.62*j).coords[0]
                    x+=2.35*(-1 if j%2 else 1)
                    if roof.contains(Point(x,y).buffer(.79)):
                        slab(s,part,'tea',oval(x,y,1,1.8).intersection(roof),h-.3,h-.06)
            covered=covered.union(p)
    assert list(result.values())==[[108.8,89,72],[108.8,89,72],[80,70,58],[80,70,56]]
    # Keep the central arcade and the through-walk open.
    g=BANK+'Internal retail street'
    walk=rect(1971.92,547,18.1,149)
    flat(s,g,'sand',walk,2.05)
    for x in [1965.3,1978.4]:
        for i in range(12):
            y=482+11.8*i
            p=rect(x,y,3.16,6.3).buffer(.22)
            slab(s,g,'chalk',p,2.01,2.44)
            flat(s,g,'moss',p.buffer(-.33),2.48)
            tree(s,g,x,y,2.48,2.46,i)
    return result


def court(s,source):
    # Use the existing south entrance axis. Reconstruct slab edges directly
    # from the previous model to attach stairs without adding another wing.
    import numpy as np
    from city_detail import indexed,points
    g=GROUP+'/South court edges'
    spine=LineString([(2176,799),(2159,842),(2156,864),(2155,884)])
    path=spine.buffer(4.92,cap_style='flat')
    flat(s,g,'chalk',path,2.055)
    for offset in (-3.6,3.6):
        flat(s,g,'tin',spine.offset_curve(offset).buffer(.112),2.065)
    plates=[]
    for n,m,p in indexed(source):
        if n!=GROUP+'/Southeast garden wing' or m!='Bay2 path':continue
        a=points(source,p,3)
        for z in (5.36,9.08,12.80):
            tri=a[np.all(np.abs(a[:,:,1]-z)<.005,axis=1)]
            plates.append(sp.union_all(sp.polygons(tri[:,:,[0,2]])).buffer(0))
    assert len(plates)==3 and all(q.area>370 for q in plates)
    base=plates[0]
    zone=box(2169,807,2197,834).difference(path.buffer(.58))
    rise=(5.36-2.04)/20
    for j in range(20):
        a=base.buffer((20-j)*.382)
        q=a.difference(base.buffer((19-j)*.382)).intersection(zone)
        slab(s,g,'sand',q,1.9,2.04+rise*(j+1))
        flat(s,g,'chalk',q.buffer(-.082),2.05+rise*(j+1))
    for plate,z in zip(plates,(5.36,9.08,12.8)):
        # Recessed shopfront and a narrow metallic drip edge on existing slabs.
        q=plate.buffer(-1.52)
        mullions(s,g,q,z-3.65,z-.62,2.05,'brass',.19,.059)
        edge=plate.buffer(.085).difference(plate.buffer(-.1))
        slab(s,g,'copper',edge,z-.42,z-.28)
    skylight=oval(2211,820,12.36,4.48,-7).intersection(plates[-1].buffer(-2.42))
    slab(s,g,'cloudGlass',skylight,12.88,13.57)
    rim(s,g,skylight,13.56,'tin',.26,.18)
    for x in range(2200,2224,2):
        flat(s,g,'satin',rect(x,820,.16,13).intersection(skylight),13.61)
    for x,y,a,b in [(2114,810,26,4),(2144,820,9,3)]:
        bed=oval(x,y,a,b).difference(path)
        slab(s,g,'paver',bed,1.84,2.45)
        flat(s,g,'tea',bed.buffer(-.5),2.51)
        for u in range(x-a+4,x+a-2,7):
            if bed.covers(Point(u,y).buffer(1.8)):tree(s,g,u,y,2.5,1.73,u)
    assert base.intersection(path).area<.001
    return dict(walk_design_width_m=9.84,overhead_crossings=0,terrace_tiers=3,stair_top_m=5.36)


def plant_room(s,g,p,z,kind):
    # Derive equipment and the roof access pad from the usable inner roof.
    p=clean(p.buffer(-1.1,join_style='mitre'))
    for q in parts(p):
        if q.area<19:continue
        x,y=q.representative_point().coords[0]
        w,d=(10,6.2) if kind=='home' else (7.2,11)
        if q.bounds[2]-q.bounds[0]>42:w,d=d,w
        core=rect(x,y,w,d).intersection(q)
        slab(s,g,'colonnade',core,z,z+1.62)
        flat(s,g,'vent',core.buffer(-.51),z+1.69)
        for i in range(1,int(w),2):
            flat(s,g,'tin',rect(x-w/2+i,y,.34,d).intersection(core),z+1.72)
        for u in (-1,1):
            for v in (-1,1):
                hood=rect(x+u*(w*.5+2.44),y+v*(d*.5+1.68),3.6,3.2)
                if q.covers(hood):
                    slab(s,g,'tin',hood,z,z+.9)
                    for dx in [-.79,.79]:
                        flat(s,g,'shadowGlass',oval(hood.centroid.x+dx,hood.centroid.y,.69,.73),z+.94)


def huiyun(s,plans,rows,groups,d):
    for k in [*HOMES,*OFFICE,*LOW]:
        g=groups[k]+'/Street and roof detail'
        p=plans[k]
        z=rows[k][5]
        home=k in HOMES
        tower=home or k in OFFICE
        base=rows[k][6]
        # Hold the roof equipment inside the actual footprint.
        q=p.buffer(-.34,join_style='mitre')
        flat(s,g,'unitRoof',q,z+.09)
        rim(s,g,q,z+.08,'colonnade',.39,.81)
        flat(s,g,'vent',q.buffer(-1.29).difference(q.buffer(-1.83)),z+.124)
        plant_room(s,g,q,z+.13,'home' if home else 'office')
        if k in LOW:
            for part in parts(q.buffer(-1.85)):
                x,y,X,Y=part.bounds
                for a in range(int(x)+3,int(X),13):
                    for b in range(int(y)+4,int(Y),14):
                        p0=rect(a,b,7,5)
                        if not part.covers(p0):continue
                        slab(s,g,'satin',p0,z+.13,z+.57)
                        flat(s,g,'tinted',p0.buffer(-.39),z+.61)
                        for i in [-2,0,2]:flat(s,g,'satin',rect(a+i,b,.19,5),z+.68)
        for part in parts(p):
            for a,b in zip(part.exterior.coords,part.exterior.coords[1:]):
                L=math.dist(a,b)
                if L<3.5:continue
                n=max(1,round(L/(4.6 if home else 3.06)))
                for j in range(n):
                    panel(s,g,'Bay2 colonnade',a,b,base+.45,z-.22,.28,j/n,(j+.094)/n)
                floors=max(2,round((z-base)/(3.35 if home else 4.23)))
                for j in range(1,floors):
                    h=base+(z-base)*j/floors
                    panel(s,g,'Bay2 '+('satin' if home or j%3==0 else 'tin'),a,b,h-.27,h+.11,.35)
                    if home and L>=9.25 and abs(b[0]-a[0])>abs(b[1]-a[1]):
                        # The shaded south/north bays have a deeper balcony reveal.
                        panel(s,g,'Bay2 cmbTint',a,b,h+.2,h+1.03,.44,.14,.86)
                        panel(s,g,'Bay2 colonnade',a,b,h+.98,h+1.11,.48,.14,.86)
                    if k in OFFICE and j%5==0:
                        panel(s,g,'Bay2 tinted',a,b,h+.14,h+.98,.31)
    for k,members in [('B1411',HOMES),('B2555',LOW[:4]),('B2224',OFFICE),('B2946',['B2761'])]:
        g=groups[k]+'/Roof court'
        z=rows[k][5]+.18
        p=plans[k].buffer(-.47).difference(sp.union_all([plans[n] for n in members]).buffer(.55))
        if k in ('B2224','B2946'):p=p.difference(plans['B2761'].buffer(.78))
        if k=='B1411':
            flat(s,g,'paver',p,z)
            # Open residential deck and curved walking loop between the two rows.
            path=union(oval(1796,894,39,21,-7).boundary.buffer(1.35),
                       belt([(1744,887),(1783,890),(1825,907),(1857,896)],4.7),
                       belt([(1791,834),(1801,887),(1798,921),(1809,951)],3.76))
            lawn=clean(p.buffer(-1.65).difference(path).buffer(-1.38).buffer(1.32))
            flat(s,g,'tea',lawn,z+.05)
            flat(s,g,'sand',path.intersection(p),z+.09)
            groves(s,g,lawn,610,5.54,z+.12,.73)
            for x,y in [(1770,905),(1822,882),(1790,879)]:
                q=oval(x,y,6.4,3.2,-24).intersection(p)
                slab(s,g,'chalk',q,z+.08,z+.67)
                flat(s,g,'waterGlass',q.buffer(-.48),z+.71)
        else:
            # Short edge planters and service courtyards are clear of the tower bases.
            flat(s,g,'basalt',p.difference(p.buffer(-1.63)),z+.1)
            flat(s,g,'cedar',p.buffer(-1.91).difference(p.buffer(-3.81)),z+.14)
    # The measured roof surface inside the folded crown ends at 357.63 m.
    g=groups['B2761']+'/Crown service deck'
    cx,cy=1990.91,867.02
    hub=oval(cx,cy,10.13,10.13)
    slab(s,g,'tin',hub,357.63,358.08)
    flat(s,g,'satin',hub.buffer(-1.21),358.14)
    rim(s,g,hub,358.04,'colonnade',.38,.5)
    for j in range(32):
        t=math.tau*j/32
        u,v=math.cos(t),math.sin(t)
        s.rod(g,'Bay2 colonnade',(cx+10.22*u,cy+10.22*v,357.71),
              (cx+17.75*u,cy+17.75*v,358.61),.17,6)
        if j%2:
            q=rect(cx+14*u,cy+14*v,4.72,2.81,360*j/32)
            slab(s,g,'vent',q,357.62,358.18)
            flat(s,g,'tin',q.buffer(-.42),358.23)
    bounds=(1720,769,2054,980)
    from yuehai_streets import surface
    roads=union(*(surface(d,k,bounds) for k in ('road','viaduct','path')))
    mask=sp.union_all([p for p in plans.values() if p.intersects(box(*bounds))])
    region=union(box(1737,777,1888,970),box(1894,777,2037,970))
    clear=clean(region.difference(union(roads.buffer(.52),mask.buffer(1.25))))
    g='Landscape/Huiyun public realm'
    walks=union(*(belt(p,4.8) for p in [[(1742,827),(1850,828),(2021,828)],[(1738,959),(1888,959)],
                   [(1847,893),(1912,892)],[(1992,782),(1984,820),(1999,845)],[(2028,792),(2023,949)]]))
    beds=clean(clear.difference(walks.buffer(.79)).buffer(-2).buffer(1.92))
    flat(s,g,'sand',clear,2.06)
    flat(s,g,'grassland',beds,2.13)
    flat(s,g,'chalk',walks.intersection(clear),2.19)
    return dict(buildings=len(HUI),trees=groves(s,g,beds,261,6.95,2.14,.84))
