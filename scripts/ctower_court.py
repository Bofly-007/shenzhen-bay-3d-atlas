"""Tower C lower saddle, terraced retail floors and courtyard. East/north in metres."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import rotate, scale
from ctower_quadrangle import BOUNDARY, GROUP, SOURCE
from ctower_podium import C1_LONLAT, C2_LONLAT
from atlas2_sites import parts, slab, rim, tree
from one_bay import panel
from yuehai_streets import surface, flat
from talent_park import curve
from replace_mapped_parts import _array
from landmarks import Parts

C='Projects/Tower C/'
SHELL=C+'Shell/'
# The legacy glass fins under the wing and the upper shaft vertices are kept.
REPLACE=('Terrace leading edges','Stepped public terraces','Recessed terrace glazing',
         'Terrace planting','Court amphitheatre treads','Court amphitheatre risers',
         'Court tree trunks','Garden beds','Garden trees','Saddle pleats','Swept saddle ribs')
STONE='ctPearl'
BRONZE='ctBronzeLip'


def clean(p,area=2):
    return sp.union_all([q for q in parts(p.simplify(.12)) if q.area>=area])


def ellipse(x,y,a,b,t=0):
    return rotate(scale(Point(x,y).buffer(1,quad_segs=12),a,b),t,(x,y))


def deck(s,g,p,z,lo,plants=True,top=False):
    """A closed occupied floor, inset glazing, projecting slab and planted return."""
    p=clean(p)
    wall=clean(p.buffer(-1.65,quad_segs=3))
    slab(s,g,'ctShadow',wall,lo,z-.63)
    for q in parts(wall):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            length=math.dist(a,b)
            n=max(1,round(length/2.65))
            for j in range(n):
                v=min(.2,.12/length)
                panel(s,g,'Bay2 ctSatin',a,b,lo,z-.64,.08,j/n,min(1,j/n+v))
    slab(s,g,STONE,p,z-.64,z-.115)
    slab(s,g,BRONZE,p,z-.115,z-.022)
    flat(s,g,'path',p,z)
    rim(s,g,p,z,'ctSatin',.21,.078 if top else .32)
    if plants:
        ledge=clean(p.buffer(-.43,quad_segs=3).difference(p.buffer(-1.65,quad_segs=3)),.5)
        if top:
            flat(s,g,'hedge',ledge,z+.08)
        else:
            slab(s,g,'hedge',ledge,z,z+.41)
    return p


def court(s,base,stats,plans):
    g=GROUP+'/Garden passage'
    bounds=BOUNDARY.buffer(-.5)
    # Preserve clearance for the existing sloping galleries below the western eave.
    doc,blob=base
    roof=next(m for m in doc['meshes'] if m['name']==SHELL+'Pavilion sloping roof')
    pts=np.vstack([_array(doc,blob,p['attributes']['POSITION']) for p in roof['primitives']])
    pavilion=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull.buffer(.38)
    axes=[[(2155,889),(2156,864),(2159,842),(2176,799)],
          [(2154,886),(2176,875),(2204,863),(2222,859),(2242,861)],
          [(2156,885),(2150,903),(2163,934),(2172,969)]]
    lanes=sp.union_all([curve(route,2).buffer(4.35,quad_segs=5) for route in axes])
    court=ellipse(2155,885,21,26,13)
    aperture=sp.union_all([court,lanes]).intersection(bounds)
    flat(s,g,'concrete',bounds,1.81)
    flat(s,g,'path',aperture,1.88)
    flat(s,g,'decking',aperture.difference(aperture.buffer(-.66)),1.92)
    flat(s,g,'ctPearl',ellipse(2155,886,14,18,12),1.95)
    flat(s,g,'sandstone',ellipse(2155,886,11.8,15,12),1.98)
    # Four corners have a single cadastral ID. Each upper plate has bearing
    # below it. Rounded lobes sweep to each shaft rather than projecting
    # detached floor plates across the central opening.
    foot0=plans['H0311'].buffer(1.25)
    foot1=plans['H0310'].buffer(1.25)
    tower=sp.union_all([foot0,foot1])
    allowed=bounds.difference(sp.union_all([aperture.buffer(1.2),tower,pavilion]))
    shells=[
        ('Northwest',[(2074,915),(2102,924),(2127,919),(2144,929),(2153,952),(2163,968),
                      (2071,968),(2071,898)],4,16.77),
        ('Northeast',[(2181,968),(2188,949),(2186,935),(2212,922),(2240,937),(2241,968)],3,14.2),
        ('Southwest',[(2071,801),(2140,800),(2154,823),(2149,854),(2125,872),(2071,855)],4,16.3),
        ('Southeast',[(2184,800),(2241,801),(2241,853),(2210,850),(2192,840),(2177,824)],3,13.9)]
    tree_count=0
    footprints=[]
    for i,(name,points,n,h) in enumerate(shells):
        wing=GROUP+'/'+name+' garden wing'
        main=Polygon(points).buffer(-6).buffer(6,quad_segs=5).intersection(allowed)
        p=clean(main.buffer(-1.5).buffer(1.5,quad_segs=3),20)
        footprints.append(p)
        last=.30
        for j in range(n):
            z=last+(h-.3)/n
            plate=deck(s,wing,p,z,last,True,j==n-1)
            assert not plate.is_empty
            if j:
                assert plate.difference(previous).area<.02
            previous=plate
            p=clean(plate.buffer(-2.5,quad_segs=4),16)
            last=z
    # Ground planting fills the seam between curved decks, without bridging
    # the main bays or clipping the corner galleries.
    planters=sp.union_all([
        ellipse(2126,936,26,22,10),ellipse(2182,946,17,17,30),
        ellipse(2168,923,9,13,-21),ellipse(2127,866,16,9,16),
        ellipse(2184,846,21,11,-29),ellipse(2191,884,23,9,13),
        ellipse(2146,820,15,22,-12),ellipse(2157,962,8,17,12)])
    xw,yw=s.xy(*C2_LONLAT)
    xe,ye=s.xy(*C1_LONLAT)
    projected=sp.union_all([ellipse(xw+1,yw+5,33,29.5,20),ellipse(xw+7,yw+18,32.7,13,15),
                            ellipse(xe-4,ye-3,43.3,37,18),ellipse(xe-10,ye-19,38.1,20,24)])
    clear=allowed.difference(sp.union_all(footprints+[projected]).buffer(.82))
    planters=clean(planters.intersection(clear).buffer(-.8).buffer(.8))
    slab(s,g,'ctPearl',planters,1.81,2.37)
    flat(s,g,'turf',planters.buffer(-.6),2.4)
    for m in parts(planters.buffer(-1.9,quad_segs=3)):
        for j,t in enumerate(np.arange(.9,m.exterior.length,8)):
            x,y=m.exterior.interpolate(t).coords[0]
            tree(s,g,x,y,2.4,1.38+.23*(j%3),j)
            tree_count+=1
    # All treads rise from a solid backing; central through-route remains clear.
    for i in range(9):
        p=ellipse(2139,885,14-i*.95,17-i*.73,8)
        q=p.intersection(box(2129,869,2150,896)).difference(tower).difference(lanes)
        slab(s,g,'ctPearl' if i%2==0 else 'decking',q,1.88+i*.36,2.24+i*.36)
    stats.update(corner_floors=sum(v[2] for v in shells),ground_trees=tree_count,
                 court_m2=round(aperture.area,2),corner_path_overlap_m2=round(aperture.intersection(sp.union_all(footprints)).area,2))
    return sp.union_all(footprints),pavilion,aperture


def tower_foot(s,group,x,y,east,obstacles):
    # Arc-shaped galleries extend the existing occupied lower storeys outward.
    # The centre is cut out so the original atrium and glazing remain visible.
    rings=[]
    levels=([5.5,11.,16.5,22.,27.5,33.] if east else [5.5,11.,16.5,22.,27.5,33.,38.5,44.])
    for i,z in enumerate(levels):
        if east:
            curve1=ellipse(x-4+i*.5,y-3+i*.42,43.3-i*1.81,37-i*1.23,18)
            nose=ellipse(x-10,y-19+i*.67,38.1-i*2.8,20-i*.9,24)
            inner=ellipse(x,y,28.2,26,18)
        else:
            curve1=ellipse(x+1,y+5-i*.19,33-i*.94,29.5-i*.84,20)
            nose=ellipse(x+7-i*.8,y+18-i*.79,32.7-i*1.9,13-i*.42,15)
            inner=ellipse(x-1,y+7-i*.3,17.9+.38*i,16.2+.34*i,18)
        p=sp.union_all([curve1,nose]).buffer(2.7).buffer(-2.7)
        p=p.intersection(BOUNDARY.buffer(-.71)).difference(obstacles)
        if i:p=p.intersection(rings[-1].buffer(.21))
        p=clean(p,5)
        rings.append(p)
        exterior=clean(p.difference(inner),3)
        deck(s,group,exterior,z,.32 if not i else levels[i-1],i<len(levels)-1)
    return rings


def atrium(s,rings0,rings1):
    # Shallow planted bridge at the northern threshold. Its piers and both
    # ends sit on the same level as the third retail slabs. The sky arch stays open.
    group=SHELL+'Northern garden gallery'
    center=curve([(2121,913),(2135,916),(2151,914),(2170,918),(2185,924)],1.2)
    q=center.buffer(5.1,cap_style='flat',quad_segs=4)
    for r in (rings0,rings1):
        assert q.intersection(r[2]).area>5
    lo=15.47
    p=clean(q.difference(sp.union_all([rings0[2],rings1[2]])),2)
    slab(s,group,'ctPearl',p,lo,16.45)
    flat(s,group,'decking',p,16.5)
    rim(s,group,p,16.5,'ctSatin',.27,1.03)
    beds=clean(p.buffer(-.31).difference(p.buffer(-1.41)),.7)
    slab(s,group,'hedge',beds,16.51,17.17)
    for dist in [21,42]:
        a=center.interpolate(dist)
        if not a.within(p):continue
        for side in (-1,1):
            s.rod(group,'Bay2 ctSatin',(a.x,a.y,1.8),(a.x+1.6*side,a.y+2.6*side,lo+.06),.48,8)
    return p.area

def join(s):
    """The higher and lower vertical ribs meet the same continuous saddle."""
    start=np.array(s.xy(*C2_LONLAT))
    axis=np.array(s.xy(*C1_LONLAT))-start
    L=np.linalg.norm(axis)
    axis/=L
    side=np.array([-axis[1],axis[0]])
    g=SHELL+'Saddle to shaft returns'
    def saddle(x,t,sign,out):
        q=max(0,min(1,(x-12)/(L-24)))
        low=32+77*math.exp(-((x-8)/56)**2)+5*math.exp(-((x-73)/21)**2)
        high=121+158*(1-q)**3.45+115*q**6
        pos=start+x*axis+sign*(24.5-8.2*math.sin(math.pi*x/L)**2+1.8*(1-t)+out)*side
        return (*pos,low+(high-low)*t)
    rib=Parts()
    reveal=Parts()
    for sign in (-1,1):
        for x in np.linspace(12.3,L-12.3,77):
            r=.44+.26*math.sin(math.pi*x/L)
            for a,b in ((.004,.54),(.54,.65),(.65,.994)):
                rib.face([saddle(x-.21,a,sign,.22),saddle(x,a,sign,r),
                          saddle(x,b,sign,r),saddle(x-.21,b,sign,.22)])
                reveal.face([saddle(x,a,sign,r),saddle(x+.20,a,sign,.22),
                             saddle(x+.20,b,sign,.22),saddle(x,b,sign,r)])
        for t in (.01,.565,.642,.992):
            pts=[saddle(x,t,sign,.82) for x in np.linspace(12,L-12,72)]
            for a,b in zip(pts,pts[1:]):s.rod(g,'Bay2 ctSatin',a,b,.25,5)
    rib.send(s,g,'Bay2 ctPearl')
    reveal.send(s,g,'Bay2 ctBronzeLip')
    # Complete the earlier blade family down to the existing flared hem.
    for i,(origin,h,direction) in enumerate(((start,336,1),(start+L*axis,400,-1))):
        def shape(k,z,proj):
            a=k*math.tau/96
            def signed(x):return math.copysign(abs(x)**.7,x)
            flare=2.1*max(0,1-z/125)**2
            x=(28.1+flare+proj)*signed(math.cos(a))
            y=(25.6+.84*flare+proj)*signed(math.sin(a))
            return (*(origin+x*axis+y*side),z)
        ribs,returns=Parts(),Parts()
        for k in range(96):
            a=k*math.tau/96
            f=math.cos(a)*direction
            x=(30.2*math.copysign(abs(math.cos(a))**.70,math.cos(a)))+i*L
            z=32+77*math.exp(-((x-8)/56)**2)+5*math.exp(-((x-73)/21)**2)+2.2*math.cos(a)**2
            if not i:z+=22*max(-math.cos(a),0)**1.5
            top=97+max(f,0)**2*115+24*math.sin(a+.1)**2+(0 if i else 12)
            if top<z+.1:continue
            w=(.21+.05*math.cos(a*4))*(.52 if f>.46 else 1)
            depth=.88 if k%4 else 1.12
            levels=np.linspace(z,top,6)
            for u,v in zip(levels,levels[1:]):
                ribs.face([shape(k-w,u,.29),shape(k,u,depth),shape(k,v,depth),shape(k-w,v,.29)])
                returns.face([shape(k,u,depth),shape(k+w,u,.29),shape(k+w,v,.29),shape(k,v,depth)])
        group=C+('C2' if not i else 'C1')+'/Lower gold fins'
        ribs.send(s,group,'Bay2 ctLipGold')
        returns.send(s,group,'Bay2 ctBronzeLip')


def build(s,base,d,plans,rows,replace,skip):
    for m,col in [('ctPearl','f3e5cd'),('ctSatin','ded7c9'),('ctShadow','658691'),
                  ('ctBronzeLip','b29875'),('ctLipGold','e2cda7')]:
        s.mat('Bay2 '+m,col,.22,.37)
    skip.add(GROUP)
    skip.update(SHELL+v for v in REPLACE)
    stats={}
    wings,pavilion,opening=court(s,base,stats,plans)
    cuts=sp.union_all([wings.buffer(.35),pavilion,opening.buffer(.55)])
    west=tower_foot(s,SHELL+'West inhabited terraces',*s.xy(*C2_LONLAT),False,cuts)
    east=tower_foot(s,SHELL+'East inhabited terraces',*s.xy(*C1_LONLAT),True,cuts)
    stats['gallery_m2']=round(atrium(s,west,east),2)
    join(s)
    pts=np.concatenate([np.asarray(b.p).reshape(-1,3) for name,m in s.groups.items()
                        if name.startswith(C) for b in m.values()])
    area=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull
    road=surface(d,'road',area.bounds)
    own=['H0310','H0311','H0410']
    other=sum(area.intersection(v).area for k,v in plans.items() if k not in own and area.intersects(v))
    stats.update(road_m2=round(area.intersection(road).area,2),neighbours_m2=round(other,2),
                 corner_top=round(max(max(b.p[1::3]) for name,m in s.groups.items()
                                      if name.startswith(GROUP) for b in m.values()),2))
    assert stats['road_m2']==stats['neighbours_m2']==stats['corner_path_overlap_m2']==0
    assert abs(stats['corner_top']-16.85)<.01
    notes={
        'H0410':('深超总 C 塔','四角退台按展模和方案意向修整。保留开放庭院及穿行通道。最高绿化露台面 16.85 米，细部为估绘。'),
        'H0310':('深超总 C 塔','东塔主体沿用 400 米。下部补弧形花园退台和与拱面的金属收边，层间衔接按方案估绘。'),
        'H0311':('深超总 C 塔','西塔主体沿用 336 米。补弧形层板、折面竖肋和庭院廊道，北侧连廊与绿化为估绘。')}
    return notes,{'tower_c_court':stats,'sources':{k:SOURCE for k in own},'stages':{}}
