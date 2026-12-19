"""The Tower C upper shafts stay fixed. Form a single series of occupied
floors below each spring line, including the planted ledges on the north.
References and limits of the estimated sections are in 街区与总部复核.
"""
import math
import numpy as np
import shapely as sp
from ctower_court import C, SHELL, GROUP, BOUNDARY, ellipse, clean, deck
from ctower_podium import C1_LONLAT,C2_LONLAT
from tower_c_wrap import WING,TERRACES
from atlas2_sites import tree,slab,rim,parts
from yuehai_streets import flat
from talent_park import curve

REPLACE={WING.rstrip('/'),TERRACES,SHELL+'East inhabited terraces',
         SHELL+'Northern garden gallery',GROUP,
         C+'C1/Occupied stepped podium',C+'C2/Occupied stepped podium'}


def below(s,west):
    u,v=[np.array(s.xy(*p)) for p in (C2_LONLAT,C1_LONLAT)]
    L=np.linalg.norm(v-u)
    axis=(v-u)/L
    side=np.array([-axis[1],axis[0]])
    g=C+('C2' if west else 'C1')+'/Occupied stepped podium/'
    n=96
    # Spring at each fixed office mullion. A single outward-facing wall per
    # floor avoids duplicate terrace fronts and abrupt radial cuts.
    def point(i,z,out=0):
        angle=2*math.pi*i/n
        c,d=math.cos(angle),math.sin(angle)
        def signed(t):return math.copysign(abs(t)**.7,t)
        x=30.2*signed(c)+(0 if west else L)
        hem=32+77*math.exp(-((x-8)/56)**2)+5*math.exp(-((x-73)/21)**2)+2.2*c*c
        if west:hem+=22*max(0,-c)**1.5
        z=min(hem,z)
        t=z/hem
        f=2.1*max(0,1-hem/125)**2
        rx=(28.1+f)*signed(c)
        ry=(25.6+.84*f)*signed(d)
        # Inclined return at the shopfront. The gardens flare towards
        # the north portal and taper back to the alignment of the shaft.
        if west:
            factor=.73+.27*t*t
            offset=side*7*(1-t)+axis*1.25*(t-1)
            flare=max(0,1-z/47)**1.6*(.75+.25*d)*10
        else:
            factor=1-.06*(1-t)
            offset=-axis*3.5*(1-t)-side*3.5*(1-t)
            flare=max(0,1-z/35)**1.4*(.67-.33*c)*9.3
        xy=(u if west else v)+offset+factor*(axis*rx+side*ry)+(out+flare)*(axis*c+side*d)
        return (*xy,z)
    for i in range(n):
        for floor in range(20):
            z=floor*5.5
            a,b=point(i,z),point(i+1,z)
            c,d=point(i+1,z+5.5),point(i,z+5.5)
            if max(c[2],d[2])<=z:continue
            s.mesh(g+'Curtain wall','Bay2 ctGlass',[a,b,c,d],[(0,1,2),(0,2,3)])
            if d[2]>z+.15:
                s.rod(g+'Window bars','Bay2 ctSatin',point(i,z,.085),point(i,z+5.5,.085),.084,5)
            if z<1 or min(c[2],d[2])<z+.92:continue
            depth=.48+max(0,1-z/49)**1.2*2.28
            def band(m,z0,z1,r0,r1):
                s.mesh(g+'Planted slabs','Bay2 '+m,[point(i,z0,r0),point(i+1,z0,r0),
                        point(i+1,z1,r1),point(i,z1,r1)],[(0,1,2),(0,2,3)])
            band('ctShadow',z-.42,z-.42,-.04,depth)
            band('ctSatin',z-.42,z+.26,depth,depth)
            band('ctBronzeLip',z+.26,z+.43,depth,depth)
            band('hedge' if z<37 else 'ctPearl',z+.43,z+.43,depth,0)
            if z<30 and i%4==0 and (not west or 1<i<40):
                x,y,h=point(i,z+.43,depth*.65)
                tree(s,g+'Garden',x,y,h,.65+.24*((i//4+floor)%3),i+floor)


def garden(s,lobby,access):
    s.mat('Bay2 ctGlass','718c91',.14,.4)
    for west in [False,True]:below(s,west)
    g=GROUP+'/Garden passage'
    north=curve([(2155,884),(2154,910),(2162,933),(2172,969)],1.8).buffer(5.6)
    east=curve([(2154,884),(2177,873),(2207,860),(2242,860)],2).buffer(5.3)
    path=sp.union_all([north,east,access,ellipse(2155,884,19,23,12)])
    site=BOUNDARY.buffer(-1)
    flat(s,g,'concrete',site,1.81)
    flat(s,g,'path',path.intersection(site),1.96)
    flat(s,g,'ctSatin',path.buffer(.45).difference(path).intersection(site),1.97)
    # Low landscape wings start at the square street corners and round
    # toward the court. Each higher garden follows its own setback.
    land=site.buffer(-1).difference(sp.union_all([path.buffer(1),lobby.buffer(1.1)]))
    wings=[
        ('Northwest',[(2071,968),(2071,900),(2100,901),(2132,908),(2153,928),(2164,969)],16.77),
        ('Northeast',[(2177,969),(2189,920),(2241,917),(2241,968)],13.5),
        ('Southeast',[(2167,807),(2180,829),(2186,851),(2239,855),(2240,800),(2171,799)],12.8)]
    occupied=[]
    for name,vertices,h in wings:
        q=sp.Polygon(vertices).intersection(land)
        p=clean(q.buffer(-10).buffer(10,quad_segs=9),10)
        occupied.append(p)
        group=GROUP+'/'+name+' garden wing'
        z0=1.64
        for i in range(3):
            if i:
                # step back the street sides more than the court side
                p=clean(p.buffer(-2.66,quad_segs=6),10)
            z=1.64+(h-1.64)*(i+1)/3
            deck(s,group,p,z,z0,True,i==2)
            if i==2:
                # Follow the curved perimeter with a walk and two low
                # planted terraces. Keep the central glazed lantern visible.
                roof=p.buffer(-2.04)
                walk=roof.buffer(-3.26).difference(roof.buffer(-5.27))
                turf=roof.difference(walk)
                flat(s,group,'lawn',turf,z+.064)
                flat(s,group,'ctSatin',walk,z+.058)
                for ring in parts(turf.buffer(-1.32)):
                    for j in range(0,round(ring.exterior.length),7):
                        x,y=ring.exterior.interpolate(j).coords[0]
                        # Vegetation is kept independent of architectural heights.
                        tree(s,SHELL+'Podium grove',x,y,z+.07,1.08+.18*(j%4),j)
                for cx,cy,a,b,t in [(2113,946,15,6,-12),(2135,953,8,3,21),
                                     (2210,956,10,3,5),(2211,820,14,5,-7)]:
                    q=ellipse(cx,cy,a,b,t).intersection(roof)
                    flat(s,group,'ctShadow',q,z+.073)
                    flat(s,group,'ctSatin',q.difference(q.buffer(-.52)),z+.079)
            z0=z
    # A low fan of steps along either side of the diagonal path.
    for x,y,rot in [(2131,928,-22),(2194,894,24),(2197,837,33)]:
        for j in range(13):
            p=ellipse(x,y,23-j*.65,19-j*.72,rot).difference(path.buffer(.7)).intersection(land)
            slab(s,g,'ctSatin' if j%2 else 'ctPearl',clean(p,3),1.83+j*.307,2.15+j*.307)
    lawn=land.difference(sp.union_all(occupied+[ellipse(2112,892,31,29),ellipse(2203,917,37,34)]))
    for x,y,a,b,t in [(2141,927,13,23,-23),(2184,940,10,24,18),(2211,872,22,5,8),
                       (2169,857,6,16,-20),(2150,816,10,8,15),(2178,896,10,9,4)]:
        q=clean(ellipse(x,y,a,b,t).intersection(lawn).buffer(-1.15).buffer(1.15))
        slab(s,g,'ctPearl',q,1.82,2.53)
        flat(s,g,'hedge',q.buffer(-.46),2.57)
        for m in parts(q.buffer(-2.15)):
            for j in range(0,int(m.exterior.length),7):
                u,v=m.exterior.interpolate(j).coords[0]
                tree(s,g,u,v,2.57,1.5+.22*(j%4),j)
    # The public stair turns into the western exhibition gallery. A low
    # planter traces the back of the stair, clear of both entrance axes.
    fan=ellipse(2155,887,20,22,-12)
    arc=sp.box(2126,868,2150,907).difference(path.intersection(access.buffer(.48)))
    for j in range(11):
        q=fan.buffer(-j*.88).difference(fan.buffer(-(j+1)*.88)).intersection(arc)
        slab(s,g,'ctPearl' if j%2 else 'ctSatin',q,1.91,2.24+(10-j)*.322)
    for i in range(4):
        q=ellipse(2155,884,12+i*1.61,15+i*1.43,12)
        flat(s,g,'ctSatin',q.difference(q.buffer(-.28)),2.02)
    assert sp.union_all(occupied).intersection(path).area<.01
