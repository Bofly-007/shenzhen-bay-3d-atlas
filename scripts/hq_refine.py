"""Yinghai registered to ZZC-001. Towers A and C retain their original shafts."""
import math
import numpy as np
import shapely as sp
from shapely.geometry import Polygon, Point, box
from shapely.affinity import scale
from atlas2_sites import slab, rim, tree, parts
from one_bay import panel
from infill_hq import yh
from landmarks import Parts
from yuehai_streets import flat, surface
from ctower_podium import C1_LONLAT, C2_LONLAT

SOUTH = 'Projects/Yinghai/I0104'
NORTH = 'Projects/Yinghai/H0301 Yinghai North'
A = 'Projects/Eastern headquarters/Shenzhen Bay Tower A'
C = 'Projects/Tower C'
SOURCE = {
    'I0104': ['https://www.sz.gov.cn/attachment/1/1743/1743384/12959255.pdf',
              'https://c.m.163.com/news/a/L7EEMIJD0514ETGI.html'],
    'H0301': ['https://www.sz.gov.cn/attachment/1/1743/1743384/12959255.pdf',
              'https://c.m.163.com/news/a/KEGNSQR20514ETGI.html'],
    'P0004': ['https://finance.sina.com.cn/stock/estate/integration/2024-06-25/doc-inazxpei4529263.shtml'],
    'H0310': ['https://www.gooood.cn/tower-c-at-shenzhen-bay-super-headquarters-base-winning-proposal-by-zaha-hadid-architects.htm'],
}
SOURCE['H0311'] = SOURCE['H0310']


def outline(*pairs):
    return Polygon([yh(x,y) for x,y in pairs])


def glazing(s,g,p,a,b,step=3.8):
    for face in parts(p):
        for u,v in zip(face.exterior.coords,face.exterior.coords[1:]):
            length=math.dist(u,v)
            if length<step:continue
            n=math.ceil(length/step)
            for i in range(1,n):
                q=i/n
                panel(s,g,'Bay2 yhSatin',u,v,a,b,.065,q-.082/length,q+.082/length)


def canopy(s,g,p,z,w=1.45):
    """Balustrade and silver cap with no coplanar overlap."""
    rim(s,g,p,z,'haze',.12,w-.10)
    rim(s,g,p,z+w-.10,'yhSatin',.21,.10)


def podium(s,group,p,shaft,height,north):
    # Within each of the four retail levels the setback follows the canopy line.
    # The south plan shows a recessed atrium with three planted floor plates.
    g=group+'/Retail terraces'
    p=p.buffer(-1.8).buffer(1.8,quad_segs=6)
    atrium=Point(*yh(525,353)).buffer(6,quad_segs=10)
    for i in range(4):
        z,top=i*height/4,(i+1)*height/4
        depth=.22+.42*math.sin(i*.9) if north else .19+.80*math.sin((i+.1)*.94)
        footprint=p.buffer(-depth)
        outside=footprint.buffer(-2.5-.29*(3-i))
        if not north and i>0:
            outside=outside.difference(atrium)
            footprint=footprint.difference(atrium)
        slab(s,g,'yhWindow',outside,max(.19,z),top-.54)
        glazing(s,g,outside,z+.22,top-.54)
        slab(s,g,'yhSatin',footprint,top-.54,top)
        external=footprint.difference(shaft.buffer(.4))
        if i<3:
            ledge=external.difference(footprint.buffer(-1.03))
            slab(s,g,'hedge',ledge,top+.015,top+.45)
            rim(s,g,external,top,'steel',.23,.22)
        else:
            flat(s,g,'path',external,top+.04)
            canopy(s,g,external,top+.04,1.06)
            border=external.buffer(-1).difference(external.buffer(-4.6))
            flat(s,g,'turf',border,top+.095)
            for part in parts(border.buffer(-.9)):
                if part.area<2:continue
                for j,t in enumerate(np.arange(2,part.exterior.length/2,9.1)):
                    x,y=part.exterior.interpolate(t).coords[0]
                    tree(s,g,x,y,top+.10,1.23+.21*(j%4),j)


def south_tower(s):
    # South tower 42.3 m across, its curved upper terrace and neighbouring
    # four-storey podium digitized in the same frame as the existing atlas.
    tower=outline((310,282),(313,277),(377,277),(377,280),(411,280),(411,276),
                  (448,275),(454,280),(454,411),(449,417),(377,420),(318,421),(310,417))
    east=outline((454,279),(486,278),(487,266),(528,266),(551,262),(574,252),
                 (581,254),(585,261),(585,428),(582,439),(576,444),(568,445),
                 (543,438),(515,436),(491,436),(487,432),(461,432),(461,418),(454,418))
    podium(s,SOUTH,east,tower,23.6,False)
    p=tower.buffer(-2.5).buffer(2.5,quad_segs=6)
    g=SOUTH+'/Sky court'
    floor=118.25
    slab(s,g,'yhWindow',p.buffer(-2.1),.21,9.56)
    glazing(s,g,p.buffer(-2.1),.35,9.5)
    x0,y0,x1,y1=p.bounds
    for k in range(5):
        x=x0+5+k*8
        for sign in (-1,1):
            s.rod(g,'Bay2 yhSatin',(x,y0+1.17,.37),(x+sign*2.7,y0+1.17,9.5),.28,6)
    slab(s,g,'yhGlass',p,9.57,floor-.72)
    glazing(s,g,p,9.6,floor-.72,2.16)
    for j in range(23):
        z=9.55+(floor-9.55)*j/23
        rim(s,g,p.buffer(.13),z,'yhSatin',.34,.48)
        if j in (4,13,21):
            rim(s,g,p.buffer(.08),z+.5,'yhShade',.21,2.86)
    # Narrow recessed garden on the western elevation. The primary glass
    # blade broadens towards the upper storeys as shown in the PCPA view.
    def seam(z):
        return y0+23.8-11.8*(1-min(1,z/101))**3.1
    for z,Z in zip(np.linspace(.28,floor,28),np.linspace(.28,floor,28)[1:]):
        a,b=seam(z),seam(Z)
        s.mesh(g,'Bay2 yhShade',[(x0-.31,a-6.4,z),(x0-.31,a,z),(x0-.31,b,Z),(x0-.31,b-6.4,Z)],[(0,1,2,3)])
        for j in (0,-6.4):
            s.rod(g,'Bay2 yhSatin',(x0-.59,a+j,z),(x0-.59,b+j,Z),.18,6)
    for j in range(1,23):
        z=9.55+(floor-9.55)*j/23
        center=seam(z)-3.2
        s.box(g,'Bay2 yhSatin',x0-.44,center,z,.62,6.3,.45)
        s.box(g,'Bay2 border',x0-.61,center,z+.46,.47,5.73,.70)
    # The curved eaves face the bay. The open rooftop garden is enclosed
    # only towards the north and east by the high mechanical screens.
    c=(x0+x1)*.5
    d=(y0+y1)*.5
    def terrace(z):
        arc=[]
        for u,v in p.exterior.coords:
            weight=max(0,1-(v-y0)/13)
            arc.append((u,v+weight*(1.15+1.19*math.sin((u-x0)/6+z))))
        return Polygon(arc).buffer(0)
    upper=terrace(.42)
    slab(s,g,'yhSatin',upper,floor-.74,floor)
    flat(s,g,'decking',upper.buffer(-.33),floor+.04)
    canopy(s,g,upper.buffer(-.21),floor+.05,1.18)
    body=upper.intersection(sp.union_all([box(x0,y1-6,x1,y1),box(x1-6,y0,x1,y1),
                                           box(x0,y0+24,x0+7,y1)])).difference(box(c-4,y1-8,c+5,y1+1))
    slab(s,g,'yhShade',body,floor,129.04)
    glazing(s,g,body,floor+.18,129,1.94)
    slab(s,g,'yhSatin',body,129.04,129.45)
    over=terrace(.91).intersection(box(x0-1,y0-2,x1-5,y0+12))
    over=over.buffer(-1.18).buffer(1.18)
    slab(s,g,'yhSatin',over,122.25,122.99)
    canopy(s,g,over,123,1.07)
    for x in (x0+3,c,x1-8):
        s.rod(g,'Bay2 yhSatin',(x,y0+5,floor),(x,y0+5,122.27),.24,6)
    garden=outline((340,317),(347,311),(365,310),(388,317),(408,332),(420,355),
                   (421,382),(414,388),(347,388),(339,382))
    ring=garden.buffer(-3).buffer(3)
    slab(s,g,'yhSatin',ring,floor+.04,123.11)
    flat(s,g,'path',ring.buffer(-.4),123.17)
    canopy(s,g,ring,123.18,.81)
    x,y=ring.centroid.coords[0]
    for i in (3,6):
        rim(s,g,Point(x,y).buffer(i),123.18,'haze',.23,.09)
    lawn=upper.buffer(-2.2).difference(sp.union_all([body.buffer(1.6),ring.buffer(1),over]))
    flat(s,g,'garden',lawn,floor+.1)
    for j,x in enumerate(np.arange(x0+4,x1,5)):
        for y in np.arange(y0+4,y1,7):
            if sp.contains_xy(lawn,x,y):tree(s,g,x,y,floor+.12,1.15,j)
    for i in range(12):
        s.box(g,'Bay2 stone',c+6.9+i*.45,d-2,floor+.05,.48,5,4.67*(1-i/12))


def north_tower(s):
    p=outline((312,-101),(325,-108),(572,-110),(604,-98),(608,-82),(608,105),
              (598,118),(529,121),(529,137),(521,145),(303,149),(299,140),(299,-88))
    tower=outline((384,-56),(387,-61),(543,-62),(548,-58),(552,113),(552,119),
                  (547,125),(540,126),(400,130),(394,129),(389,124))
    podium(s,NORTH,p,tower,23.8,True)
    g=NORTH+'/Twinned S facade'
    x0,y0,x1,y1=tower.bounds
    x,y=(x0+x1)/2,(y0+y1)/2
    rx,ry=(x1-x0)/2-.4,(y1-y0)/2-.6
    # Walk the rounded rectangle at even arc lengths so the same silver edge
    # flows continuously around corners on the north and south elevations.
    length=4*(rx+ry)
    def at(t,z,w=0):
        u=t%1*length
        if u<2*rx:x1,y1=u-rx,-ry
        elif u<2*(rx+ry):x1,y1=rx,u-2*rx-ry
        elif u<4*rx+2*ry:x1,y1=rx-(u-2*(rx+ry)),ry
        else:x1,y1=-rx,ry-(u-4*rx-2*ry)
        r=5.1
        xc=min(rx-r,max(-rx+r,x1))
        yc=min(ry-r,max(-ry+r,y1))
        dx,dy=x1-xc,y1-yc
        norm=math.hypot(dx,dy)
        a=seam(z)
        f=math.sin(math.tau*(t-a))
        relief=2.15*math.tanh(7*f)*math.exp(-3.1*f*f)-.5
        return (x+xc+dx*(r+w+relief)/norm,y+yc+dy*(r+w+relief)/norm,z)
    def seam(z):
        r=min(1,max(0,(z-23.8)/211))
        return .246-.247*r*r*(3-2*r)+.038*math.sin(2*math.pi*r)
    n=88
    levels=np.linspace(23.80,241.8,49)
    glazing_parts=[Parts() for _ in range(3)]
    mull=Parts()
    edge=Parts()
    plants=Parts()
    for i in range(n):
        a=i/n
        b=(i+1)/n
        for l,(z,Z) in enumerate(zip(levels,levels[1:])):
            f=math.sin(math.tau*((a+b)/2-seam((z+Z)/2)))
            band=0 if f>.18 else (2 if f<-.38 else 1)
            glazing_parts[band].face([at(a,z),at(b,z),at(b,Z),at(a,Z)])
            mull.face([at(a,z,.03),at(a+.00073,z,.10),at(a+.00073,Z,.10),at(a,Z,.03)])
            extent=.27 if band!=2 else .86
            edge.face([at(a,z,.08),at(b,z,.08),at(b,z,extent),at(a,z,extent)])
            edge.face([at(a,z,extent),at(b,z,extent),at(b,z+.54,extent),at(a,z+.54,extent)])
            if band==2 and l>17:
                plants.face([at(a,z+.55,.32),at(b,z+.55,.32),at(b,z+1.19,.32),at(a,z+1.19,.32)])
    for part,title in zip(glazing_parts,['yhGlass','yhShade','yhWindow']):
        part.send(s,g,'Bay2 '+title)
    mull.send(s,g,'Bay2 yhFrame')
    edge.send(s,g,'Bay2 yhSatin')
    plants.send(s,g,'Bay2 border')
    for face in (0,.5):
        for adj in (-.01,.003):
            points=[at(seam(z)+face+adj,z,.61) for z in np.linspace(23.8,241.8,76)]
            for a,b in zip(points,points[1:]):
                s.rod(g,'Bay2 yhSatin',a,b,.3 if adj>0 else .14,7)
    # A raised outer frame and lower stepped garden replace the coincident
    # flat crown. Keep the high screen below the published 249.30 m limit.
    g=NORTH+'/Crown court'
    contour=Polygon([at(j/n,241.8)[:2] for j in range(n)]).buffer(0)
    slab(s,g,'yhSatin',contour,241.73,242.12)
    rim(s,g,contour,242.12,'yhSatin',.44,1.04)
    core=contour.buffer(-4.5).buffer(1.35)
    flat(s,g,'decking',core,242.14)
    well=core.buffer(-4.4)
    slab(s,g,'path',well,242.14,244.26)
    rim(s,g,well,244.27,'haze',.42,.81)
    for j in range(-3,4):
        plate=box(x-10,y+j*2-.67,x+10,y+j*2+.67).intersection(well)
        slab(s,g,'yhFrame',plate,244.29,244.71)
    for i,(a,b) in enumerate(zip(contour.exterior.coords,contour.exterior.coords[1:])):
        c,d=a[0]-x,a[1]-y
        angle=math.atan2(d,c)
        h=248.9-4.22*(.5+.5*math.sin(2*angle-1.6))
        panel(s,g,'Bay2 yhGlass',a,b,243.16,h,.02)
        panel(s,g,'Bay2 yhSatin',a,b,h,249.30 if i==0 else h+.33,.07)
    for j,q in enumerate(np.arange(0,core.length,7.75)):
        a,b=core.exterior.interpolate(q).coords[0]
        tree(s,g,a,b,242.18,1.42,j)


def tower_a(s):
    # Use the original three facades and roof levels. They are already
    # registered to the DJI street and stepped toward the bay.
    g=A+'/Sky terraces'
    for x0,x1,y0,y1,z in [(2117,2187,641.5,655.7,161),(2119,2185,656.3,676.7,293)]:
        q=box(x0+1,y0+1,x1-1,y1-1).buffer(-.82).buffer(.82,quad_segs=3)
        flat(s,g,'decking',q,z+.07)
        canopy(s,g,q,z+.08,1.12)
        for x in (x0+10,x1-10):
            plot=box(x-7,y0+3,x+7,y1-3)
            slab(s,g,'border',plot,z+.08,z+.6)
            for j in range(4):tree(s,g,x-4.5+j*3,(y0+y1)/2,z+.6,1.29+.088*j,j)
        for j in range(-5,6):
            s.box(g,'Bay2 yhSatin',2152+j*2.8,y1-3.5,z+4,.46,5.5,.33)
            if j in (-5,0,5):
                s.box(g,'Bay2 yhFrame',2152+j*2.8,y1-5.4,z+.08,.35,.36,4)
        for height,col in ((z-8,'yhShade'),(z-7.5,'yhSatin'),(z-2.8,'yhSatin')):
            s.box(g,'Bay2 '+col,2152,y0-.38,height,x1-x0-1.9,.33,.33)
    g=A+'/Recessed crown'
    p=box(2121.5,677.3,2182.5,734).buffer(-.86).buffer(.86,quad_segs=2)
    slab(s,g,'yhFrame',p,491.78,492)
    rim(s,g,p,492,'yhShade',1.37,6.53)
    rim(s,g,p,498.53,'yhSatin',1.41,.47)
    inner=p.buffer(-5)
    slab(s,g,'steel',inner,492,493.7)
    rim(s,g,inner,493.7,'yhSatin',.35,1.3)
    for x in range(2132,2174,8):
        for y in [692,718]:
            s.box(g,'Bay2 slate',x,y,493.7,6.6,15,1.35)
            for v in range(6):s.box(g,'Bay2 yhFrame',x,y+v*2.35-6,495.05,6.4,.95,.31)
    for y in [705.7,699.3]:
        s.box(g,'Bay2 yhSatin',2152,y,495.7,43,.59,.47)
    for i in range(22):
        s.box(g,'Bay2 yhSatin',2126+i*2.47,702.5,496.17,.46,7,.41)
    for x in [2126,2152,2178]:
        for y in [699.3,705.7]:
            s.box(g,'Bay2 steel',x,y,493.7,.52,.52,2)
    for y,width in [(641.5,68),(656.3,64),(677.3,59)]:
        bottom,top={641.5:(.35,161),656.3:(161,293),677.3:(293,499)}[y]
        for sign in (-1,1):
            for j in range(3):
                s.box(g,'Bay2 yhSatin',2152+sign*(width*.5-j*1.6),y-.46,bottom,.32,.37,top-bottom-.16)
        for z in np.arange(bottom+54,top-17,58):
            s.box(g,'Bay2 yhFrame',2152,y-.46,z,width,.12,1.3)
    for x in [2121.5,2182.5]:
        for j in range(0,15):
            s.box(g,'Bay2 yhSatin',x+(-.44 if x<2152 else .44),679+j*3.75,473,.21,.48,25.98)


def tower_c(s):
    # ZHA's winning perspective shows a vertically pleated outer wall. The
    # existing inner glazing stays plumb and untouched. Use its exact local frame.
    west=np.array(s.xy(*C2_LONLAT))
    east=np.array(s.xy(*C1_LONLAT))
    v=east-west
    axis=v/np.linalg.norm(v)
    normal=np.array([-axis[1],axis[0]])
    for code,origin,h,direction in [('C1',east,400,-1),('C2',west,336,1)]:
        g=C+'/'+code+'/Champagne vertical screens'
        def at(k,z,off):
            a=math.tau*k/96
            def signed(x):return math.copysign(abs(x)**.70,x)
            p=origin+axis*(28.1+off)*signed(math.cos(a))+normal*(25.6+off)*signed(math.sin(a))
            return (*p,z)
        def shoulder(k):
            a=math.tau*k/96
            return h-15.-2.8*math.cos(2*a+.35)-1.8*math.sin(3*a)
        def roof(k):
            return h-3.2*((1+math.cos(3*math.tau*k/96+.2))/2)**2
        light,shade,top,frame=Parts(),Parts(),Parts(),Parts()
        for k in range(96):
            a=math.tau*k/96
            face=math.cos(a)*direction
            # Inner face opens to the saddle. Exposed sides return continuously
            # above the curved hem and narrow before the recessed upper lantern.
            z0=97+max(0,face)**2*115+24*math.sin(a+.1)**2
            if code=='C2':z0+=12
            w=.21+.05*math.cos(a*4)
            if face>.46:w*=.52
            reach=.88 if k%4 else 1.12
            upper=shoulder(k)
            for u,v in [(z0,upper-15),(upper-15,upper-.1)]:
                light.face([at(k-w,u,.29),at(k,u,reach),at(k,v,reach),at(k-w,v,.29)])
                shade.face([at(k,u,reach),at(k+w,u,.29),at(k+w,v,.29),at(k,v,reach)])
            top.face([at(k-.13,upper,-1.07),at(k+.16,upper,-1.07),
                      at(k+.16,roof(k),-1.07),at(k-.13,roof(k),-1.07)])
            frame.face([at(k,roof(k)-.63,-1.45),at(k+1,roof(k+1)-.63,-1.45),
                        at(k+1,roof(k+1),-1.45),at(k,roof(k),-1.45)])
        for batch,m in [(light,'ctGold'),(shade,'ctBronze'),(top,'ctGold'),(frame,'yhSatin')]:
            batch.send(s,g,'Bay2 '+m)


def build(s,base,d,plans,rows,replace,skip):
    for tag,col in [('yhSatin','e4e7df'),('yhFrame','92a7b3'),('yhGlass','7099b9'),
                    ('yhWindow','87a9b9'),('yhShade','41667c'),('ctGold','e2cda7'),('ctBronze','b29875')]:
        s.mat('Bay2 '+tag,col,.21 if tag!='yhShade' else .08,.37)
    doc=base[0]
    # Keep stage metadata and search anchors on the original nodes. I0104
    # is a mesh directly on its parent. Yinghai North is a subtree.
    south=next(m for m in doc['meshes'] if m['name']==SOUTH)
    for prim in south['primitives']:replace[prim['indices']]=b''
    skip.update(m['name'] for m in doc['meshes'] if m['name'].startswith(NORTH+'/'))
    skip.update([A+'/Tall bar/Eave',A+'/Roof top'])
    south_tower(s)
    north_tower(s)
    tower_a(s)
    tower_c(s)
    notes={
        'I0104':('迎海大厦','南塔依据公示总图保留 26 层、129.45 米及东侧 4 层裙房。施工报道另载 128.35 米。弧形挑檐、挑空庭院与斜柱按方案估绘。'),
        'H0301':('迎海大厦','北塔按相邻总图 52 层、249.30 米和开工方案重绘交叠 S 形幕墙与屋顶庭院。北缘与分格估绘。'),
        'P0004':('深超总 A 塔','沿用 499 米规划情景。南向两级露台按原概念图设置，凉架、顶层机房和窗框为示意。'),
        'H0310':('深超总 C 塔','东塔沿用 400 米塔身。按 ZHA 获选设计估绘香槟色折线遮阳构件与内收塔冠。'),
        'H0311':('深超总 C 塔','西塔沿用 336 米塔身。按 ZHA 获选设计估绘香槟色折线遮阳构件与内收塔冠。'),
    }
    groups={'I0104':SOUTH,'H0301':NORTH,'P0004':A,'H0310':C+'/C1','H0311':C+'/C2'}
    checks={}
    for k,prefix in groups.items():
        pts=np.concatenate([np.asarray(b.p).reshape(-1,3) for name,materials in s.groups.items()
                            if name.startswith(prefix+'/') for b in materials.values()])
        height=float(pts[:,1].max())
        assert abs(height-rows[k][5])<.015,(k,height)
        poly=sp.MultiPoint(pts[:,[0,2]]*[1,-1]).convex_hull
        obstruction=sum(poly.intersection(v).area for j,v in plans.items()
                        if j!=k and j!='H0410' and sp.intersects(v,poly))
        roads=surface(d,'road',poly.bounds)
        assert obstruction<.1 and roads.intersection(poly).area<.1,(k,obstruction,roads.intersection(poly).area)
        checks[k]=dict(top=round(height,2),road_m2=round(roads.intersection(poly).area,2),
                       neighbours_excluding_shared_podium_m2=round(obstruction,2))
    return notes,{'hq_towers':checks,'hq_sources':SOURCE}
