"""Western headquarters. Preserve registered footprints and heights.
The stepped sections, truss spacing and public circulation are estimates.
"""
from math import dist, sin, pi
import numpy as np
from scipy.interpolate import PchipInterpolator
import shapely as sp
from shapely.geometry import Point, box
from shenwan_courts import flat, panel, rim, slab, parts, tree, union, oval, rect, curve, clean
from super_campus import belt
from ctower_court import GROUP, SHELL

ANNEXES=('B2445','B2446','B2861','B2862')
OLD_ROOF=('Swept north-south roof ribs','Transverse roof bars','Roof diagonals','Curved eave uprights',
          'Partial skylight glazing','Outer atrium side walls','Side transoms','Atrium supports','Vault supports')


def mullions(s,g,p,lo,hi,spacing=2.66,mat='satin',w=.13,d=.19):
    for q in parts(p):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            L=dist(a,b)
            if L<.36:continue
            n=max(1,round(L/spacing))
            for i in range(n):
                panel(s,g,'Bay2 '+mat,a,b,lo,hi,d,i/n,min((i+1)/n,i/n+w/L))


def annexes(s,groups,plans,rows):
    areas={}
    for k in ANNEXES:
        g=groups[k]+'/Stepped garden floors'
        p=plans[k]
        x,y,X,Y=p.bounds
        h=rows[k][5]
        # Recess the south edge and the face towards the pedestrian court.
        # The podium and the six low wings remain separate registered parts.
        east=k in ('B2446','B2862')
        levels=[.3,23.4,42.3,60.7,78.9,94.2,h] if h>90 else [.3,23.4,39.1,54.8,68.4,h]
        prev=None
        areas[k]=[]
        for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
            step=max(0,j-1)
            inset=step*2.77
            L=x+(inset if east else 0)
            R=X-(0 if east else inset)
            bottom=y+step*(5.45 if h>90 else 6.77)
            q=box(L,bottom,R,Y).buffer(-5.25).buffer(5.25,quad_segs=6).intersection(p)
            if prev is not None:
                q=q.intersection(prev)
            q=clean(q)
            areas[k].append(round(q.area))
            glazing=q.buffer(-.64,quad_segs=3)
            slab(s,g,'tinted',glazing,lo,hi-.44)
            mullions(s,g,glazing,lo,hi-.4,2.18,'satin',.145,.12)
            floors=round((hi-lo)/3.85)
            for i in range(1,floors+1):
                z=lo+(hi-lo)*i/floors
                slab(s,g,'satin',q,z-.53,z-.09)
                flat(s,g,'basalt',q,z-.07)
            if j>1:
                step_area=prev.difference(q)
                bed=prev.buffer(-.85).difference(prev.buffer(-2.68)).intersection(step_area.buffer(-.26))
                slab(s,g,'tea',bed,lo-.05,lo+.58)
                rim(s,g,prev,lo-.085,'clearSky',.18,1.02)
                for shift in [3.45,9.2,14.65,19.9,25.5]:
                    a,b=(L+shift if not east else R-shift),bottom-3.11
                    if step_area.contains(Point(a,b).buffer(1.3)):tree(s,g,a,b,lo,1.19,j+int(shift))
            prev=q
        assert all(a>b for a,b in zip(areas[k][1:],areas[k][2:]))
        x,y=q.centroid.coords[0]
        flat(s,g,'tea',q.buffer(-.6),h-.035)
        deck=rect(x,y,13.8,16.4).buffer(1.12).intersection(q.buffer(-1.55))
        flat(s,g,'tin',deck,h-.026)
        for d in (-3.9,0,3.9):
            screen=rect(x+d,y,3.4,12.8).intersection(deck)
            flat(s,g,'shadowGlass',screen,h-.015)
            for i in range(-6,7):
                flat(s,g,'satin',rect(x+d,y+i,3.4,.18).intersection(screen),h)
    return areas


def vault(s,g):
    # Fit one monotonic cross section without the two former height jumps.
    # Stations use arc length so the grid does not bunch up at the tower.
    knots=np.array([(560,1795.4,1832.3,26.2),(581,1793.6,1833.3,27.1),
                    (600,1792.5,1839.4,28.61),(615,1791.41,1840.32,30.21),
                    (628,1790.6,1840.1,32.12),(639,1790.2,1839.7,34.5),
                    (651,1790,1839,40.8),(660,1790.1,1838.8,51),
                    (665,1790.2,1838.5,62),(667.55,1790.3,1838.6,71.86)])
    profile=PchipInterpolator(knots[:,0],knots[:,1:])
    y=np.linspace(560,667.55,1501)
    length=np.r_[0,np.cumsum(np.hypot(np.diff(y),np.diff(profile(y)[:,2])))]
    n,m=96,12
    stations=np.interp(np.linspace(0,length[-1],n+1),length,y)
    sections=profile(stations)
    def pt(j,k,dz=0):
        l,r,z=sections[j]
        return (l+(r-l)*k/m,stations[j],z-.34*(2*k/m-1)**2+dz)
    g+='/Continuous atrium'
    for j in range(n):
        for i in range(m):
            s.mesh(g,'Bay2 waterGlass',[pt(j,i,-.118),pt(j,i+1,-.118),
                                        pt(j+1,i+1,-.118),pt(j+1,i,-.118)],[(0,1,2,3)])
        for i in range(m+1):
            s.rod(g,'Bay2 satin',pt(j,i),pt(j+1,i),.137 if i in (0,m) else .096,6)
        for k in (0,m):
            a,b=pt(j,k,-.12),pt(j+1,k,-.12)
            A,B=[(x,y,14.88) for x,y,z in (a,b)]
            s.mesh(g,'Bay2 tinted',[A,B,b,a],[(0,1,2,3) if k else (3,2,1,0)])
            s.rod(g,'Bay2 tin',pt(j,k,-.51),pt(j+1,k,-.51),.27,6)
            if j%2==0:s.rod(g,'Bay2 satin',A,a,.11,5)
            for z in np.arange(19.26,min(a[2],b[2])-.4,4.12):
                s.rod(g,'Bay2 tin',(*a[:2],z),(*b[:2],z),.09,5)
    for j in range(0,n+1,3):
        for i in range(m):
            s.rod(g,'Bay2 satin',pt(j,i),pt(j,i+1),.094,5)
            if j%9==0:
                s.rod(g,'Bay2 tin',pt(j,i,-1.15),pt(j,i+1,-1.15),.149,5)
                s.rod(g,'Bay2 satin',pt(j,i,-1.15),pt(j,i+1,-.13),.09,5)
    for i in range(m):
        a,b=pt(0,i),pt(0,i+1)
        A,B=(*a[:2],14.93),(*b[:2],14.93)
        s.mesh(g,'Bay2 tinted',[A,B,b,a],[(0,1,2,3)])
        s.rod(g,'Bay2 satin',A,a,.13,5)
    # A shallow return above the existing gallery softens the change in plinth height.
    for i in range(4):
        x,y,z=1790.34+.33*i,609.88-2.86*i,18.57-.84*i
        p=rect(x+1.15,y,3.46,3.11).buffer(.44)
        slab(s,g,'tin',p,15.015,z)
        flat(s,g,'tea',p.buffer(-.27),z+.032)
    assert (np.diff(sections[:,2])>0).all()
    return dict(glass_panels=n*m,grid_rows=n//3+1,high_m=72,low_m=26.2)


def tower_c(s):
    # All additions are below the arch. Two different envelopes distinguish
    # the registered 16.85 m plinth from the higher terraced tower galleries.
    g=GROUP+'/South entrance'
    east=SHELL+'South gallery returns'
    # Two overhanging garden galleries reach towards one another. Their soffits
    # and projecting deck edges trace the sweep of the exhibition model.
    for j,(pts,z,w) in enumerate([
        ([(2094,845),(2115,845),(2133,840),(2146,838),(2159,841),(2175,848),(2194,846)],11.1,9.2),
        ([(2106,851),(2128,853),(2143,850),(2161,847),(2177,851),(2201,853)],16.22,8.3),
        ([(2169,856),(2181,849),(2198,842),(2217,844)],21.1,7.6)]):
        name=east if j else g
        spine=curve(pts,1.4)
        deck=spine.buffer(w*.55,quad_segs=6)
        slab(s,name,'brass',deck.buffer(-.37),z-1.14,z-.61)
        slab(s,name,'chalk',deck,z-.63,z)
        flat(s,name,'timber',deck.buffer(-.43),z+.04)
        bed=deck.buffer(-.51).difference(deck.buffer(-1.63))
        slab(s,name,'tea',bed,z+.05,z+.53)
        rim(s,name,deck,z,'clearSky',.18,1.02)
        for t in range(4,int(spine.length)-2,7):
            a,b=spine.interpolate(t).coords[0]
            dx,dy=spine.interpolate(t+1).coords[0]
            p,q=a+(dy-b)*w*.35,b-(dx-a)*w*.35
            tree(s,east,p,q,z+.54,1.02+.15*(t%4),t)
        for t in range(3,int(spine.length)-3,11):
            x,y=spine.interpolate(t).coords[0]
            if j==0 and 2142<x<2168:continue
            if j==1 and not 2130<x<2188:continue
            if j:
                # Follow the setback to the deck below, without a floating foot.
                lower=lower_spine.interpolate(lower_spine.project(Point(x,y)))
                foot=(*lower.coords[0],11.12 if j==1 else 16.24)
            else:foot=(x,y,2.)
            s.rod(name,'Bay2 brass',foot,(x,y,z-.61),.44,8)
        lower_spine=spine
    # Low glazed performance room, outer stair and lantern under the east balcony.
    p=oval(2178,852,13.7,8.9,-16)
    slab(s,g,'shadowGlass',p,2.01,10.13)
    mullions(s,g,p,2.05,10.13,1.78,'brass',.16,.12)
    slab(s,g,'satin',p.buffer(1.1),10.05,10.44)
    for i in range(26):
        z=2.14+.345*i
        p=rect(2162.65+i*.224,811+i*.926,6.03,1.014,-12)
        slab(s,g,'chalk',p,1.96,z)
        flat(s,g,'timber',p.buffer(-.12),z+.025)
    for a in [-3.06,3.06]:
        s.rod(g,'Bay2 brass',(2162.65+a,811,3.1),(2168.25+a,834.15,11.83),.10,6)
        for i in range(0,26,3):
            u,v,z=2162.65+a+.224*i,811+i*.926,2.14+.345*i
            s.rod(g,'Bay2 brass',(u,v,z-.12),(u,v,z+.97),.067,5)
    slab(s,g,'chalk',belt([(2168.25,834),(2170,843),(2177,847)],6.25),10.53,11.12)
    # Southern civic forecourt. Side access runs through the arch, clear of the steps.
    for x,y,a,b,t in [(2110,809,30,3.2,2),(2198,805,25,2.27,0),(2233,864,4,11,17),
                      (2120,827,27,3.4,-4),(2157,909,12,3.4,-15)]:
        p=oval(x,y,a,b,t)
        slab(s,g,'chalk',p,1.82,2.45)
        flat(s,g,'tea',p.buffer(-.32),2.5)
        for i in range(1,int(p.exterior.length),8):
            u,v=p.buffer(-1.65).exterior.interpolate(i,normalized=False).coords[0]
            tree(s,g,u,v,2.5,1.4+.25*(i%3),i)
    # Caps above the southeast retail terrace with curved, recessed clerestories.
    for x,y,a,b,rot,z in [(2207,822,12,5,-7,12.92),(2213,951,10,4,-9,13.65)]:
        roof=oval(x,y,a,b,rot)
        slab(s,g,'waterGlass',roof,z,z+1.64)
        rim(s,g,roof,z+1.63,'brass',.34,.24)
        for i in range(-int(a)+1,int(a),2):
            strip=rect(x+i,y,.19,13).intersection(roof)
            flat(s,g,'satin',strip,z+1.69)
    return dict(galleries=3,stair_treads=26,approved_shell='c53d3bc')
