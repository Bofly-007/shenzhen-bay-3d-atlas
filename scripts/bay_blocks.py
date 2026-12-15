"""Houhai sites interpreted from imagery. Coordinates are local metres, east and north."""
import math,random
import shapely as sp
import numpy as np
from shapely.geometry import Polygon,Point,LineString as Line,box
from shapely.affinity import rotate,translate,scale
from atlas2_sites import slab,rim,parts,tree,facade
from one_bay import panel
from yuehai_streets import surface,flat
from talent_park import curve,rod,strip
from replace_mapped_parts import _array
from build_houhai import source

ROOT='Buildings/Bay neighbourhoods/'
LAND='Landscape/Bay neighbourhoods/'
REMAKE=['B0480','B0486','B0482','B0484','B0472']
COLORS=dict(sandstone='e6dac7',haze='b5c6c9',slate='677882',frost='f0f0e8',blueglass='6891a0',
            baywindow='608594',terracotta='be7158',earth='b08b73',cut='806657',court='b76648',
            asphalt='949895',sod='6da365',tin='a6bdc5',pergola='bd8659',tinblue='7194a4',
            patio='ddd4c6',garden='94b866',clay='b57960',concrete='bdbaac',soft='cdd8d5')
def materials(s):
    for m,c in COLORS.items():s.mat('Bay2 '+m,c,.14 if 'glass' in m or m=='tin' else .03,.51)

def rect(x,y,a,b,t=0):
    return rotate(box(x-a/2,y-b/2,x+a/2,y+b/2),t,(x,y))
def oval(x,y,a,b,t=0):
    return rotate(scale(Point(x,y).buffer(1,quad_segs=9),a,b),t,(x,y))
def union(*areas):
    return sp.union_all(areas)
def loops(p):
    return [list(r.coords)[:-1] for r in [p.exterior,*p.interiors]]

def record(k,name,p,h,kind,desc,height,group=None):
    x,y=p.centroid.coords[0]
    return dict(id=k,name=name,type=kind,x=x,y=y,h=h,min_h=0,bbox=list(p.bounds),loops=loops(p),
                group=group or ROOT+k,mode='地图与航片参考建模',evidence=desc,
                height_basis=height,roof='屋面分区按影像估绘，细部尺寸待核',exterior=desc,source=source(x,y))

class Grounds:
    def __init__(self,s,d,plans,bounds):
        self.s=s
        self.data=d
        self.ground={k:surface(d,k,bounds) for k in ('road','viaduct','path','pond','sea')}
        self.road=union(self.ground['road'],self.ground['viaduct'])
        region=box(*bounds)
        self.exclusion=union(self.road.buffer(.7),self.ground['sea'],self.ground['pond'],
                             *[p.buffer(.45,quad_segs=2) for p in plans.values() if p.intersects(region)])
        self.free=region.difference(self.exclusion)
        self.green=self.free.difference(self.ground['path'].buffer(.45))
        self.planted=0

    def garden(self,g,site,walks=(),beds=(),trees=45,z=1.22,seed=90):
        site=self.free.intersection(site)
        flat(self.s,g,'patio',site,z)
        lanes=union(*(curve(path).buffer(width/2,quad_segs=3) for path,width in walks)).intersection(site)
        flat(self.s,g,'asphalt',lanes,z+.045)
        if not lanes.is_empty:flat(self.s,g,'curb',lanes.boundary.buffer(.31,quad_segs=2).intersection(site),z+.071)
        gardens=site.intersection(union(*beds)).difference(lanes.buffer(.85)).intersection(self.green)
        flat(self.s,g,'sod',gardens,z+.065)
        flat(self.s,g,'turf',gardens.buffer(-1.35,quad_segs=2),z+.09)
        self.grove(g,gardens,trees,z+.1,seed)
        return site

    def grove(self,g,area,count,z,seed,rmin=1.7,rmax=3.6):
        safe=area.buffer(-1.45,quad_segs=2)
        if safe.is_empty:return 0
        randoms=random.Random(seed)
        x0,y0,x1,y1=safe.bounds
        cells=set()
        sp.prepare(safe)
        for i in range(count*32):
            if len(cells)>=count:break
            x,y=randoms.uniform(x0,x1),randoms.uniform(y0,y1)
            key=round(x/5),round(y/5)
            if key in cells or not sp.contains_xy(safe,x,y):continue
            cells.add(key)
            tree(self.s,g,x,y,z,randoms.uniform(rmin,rmax),i)
        self.planted+=len(cells)
        return len(cells)

def housing(s,g,p,h,start=0,school=False):
    # Long, light balconies alternate with recessed vertical bays and solid end walls.
    body=h-(2.1 if school else 3.4)
    slab(s,g,'sandstone' if not school else 'frost',p,start,body)
    count=round((body-start)/(3.7 if school else 3.15))
    floor=(body-start)/count
    for polygon in parts(p):
        for ring in [polygon.exterior,*polygon.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                l=math.dist(a,b)
                if l<3.8:continue
                for j in range(count):
                    z=start+floor*j
                    panel(s,g,'Bay2 baywindow',a,b,z+.24*floor,z+.83*floor,.055,.035,.965)
                    if l>9:
                        panel(s,g,'Bay2 frost',a,b,z+.09*floor,z+.25*floor,.52,.015,.985)
                        dx=(b[1]-a[1])*.53/l
                        dy=(a[0]-b[0])*.53/l
                        s.mesh(g,'Bay2 trim',[(x+u*dx,y+u*dy,z+.25*floor) for u,v in [(0,a),(1,a),(1,b),(0,b)] for x,y in [v]],[(0,1,2,3)])
                n=max(2,round(l/(4.6 if school else 3.45)))
                for i in range(1,n):
                    w=(.36 if i%3==0 else .105)/l
                    panel(s,g,'Bay2 '+('clay' if i%3==0 else 'stone'),a,b,start,body,.19,i/n-w,i/n+w)
    slab(s,g,'tile',p,body,body+.12)
    rim(s,g,p,body+.12,'frost',.42,.81)
    cores=p.buffer(-4.5,quad_segs=1).buffer(-1.2,quad_segs=1).buffer(.7,quad_segs=1)
    for q in parts(cores):
        if q.area<7:continue
        slab(s,g,'stone',q,body+.12,h-.28)
        slab(s,g,'soft',q,h-.28,h)
        rim(s,g,q,h-.07,'edge',.25,.07)

def residences(s,plans,grounds,records):
    # The visible ridgeline is displaced NE. Keep the small surveyed buildings behind the arc.
    arc=[(-1333,375,28,36,81),(-1306,393,32,26,87),(-1275,405,28,13,90),
         (-1244,408,29,-2,90),(-1214,402,27,-18,84)]
    for i,(x,y,width,t,h) in enumerate(arc):
        k=f'I{615+i:04d}'
        q=union(rect(0,0,width,14.8),rect(0,7.5,8,5),rect(0,-7.6,10,2.8),
                *[rect(sign*(width/2-4.1),-6.7,6.6,5.8) for sign in (-1,1)])
        p=translate(rotate(q,t,(0,0)),x,y)
        housing(s,ROOT+k,p,h)
        records.append(record(k,'漾日湾畔 · 弧形住宅'+('西段','西中段','中段','东中段','东段')[i],p,h,'住宅',
                  '小区点位及航片弧形屋面。分段仅用于定位，非正式楼栋号。','参照屋顶投影偏移推估，层数与分段待核'))
        plans[k]=p
    for k,name,h in [('B0480','滨海之窗 · 南侧弧形住宅',72),('B0486','滨海之窗 · 东北侧住宅',72),
                     ('G0029','漾日湾畔 · 东南侧住宅',78),('B0482','漾日湾畔东侧 · 临操场教学楼',21),
                     ('B0484','漾日湾畔北侧 · 院落楼',18)]:
        p=plans[k]
        school=k in ('B0482','B0484')
        body=p
        if k=='G0029':
            body=max(parts(p.difference(grounds.road.buffer(.75))),key=lambda q:q.area)
        housing(s,ROOT+k,body,h,7.2 if k=='G0029' else 0,school)
        records.append(record(k,name,p,h,'校园建筑' if school else '住宅',
                        '沿用地图平面，楼名按方位暂称。立面、屋面及层数估绘。'+('保留原有 7.2 米底座。' if k=='G0029' else ''),
                        '由相邻建筑和影像估高，待核'))
    g=LAND+'Residential gardens'
    arcplan=union(*(plans[f'I{615+i:04d}'] for i in range(5))).buffer(.5)
    grounds.free=grounds.free.difference(arcplan)
    grounds.green=grounds.green.difference(arcplan)
    water=union(oval(-1515,474,22,9,-17),oval(-1492,469,14,9,23),oval(-1269,363,20,6,15))
    square=Point(-1465,392).buffer(11)
    grounds.garden(g,union(box(-1540,380,-1401,512),Polygon([(-1364,344),(-1351,520),(-1208,493),(-1121,405),(-1134,334)])),
             [([(-1356,384),(-1310,417),(-1250,440),(-1190,427),(-1139,391)],4.6),
              ([(-1356,384),(-1333,352),(-1265,344),(-1221,358),(-1190,420)],3.6)],
             [box(-1538,382,-1406,508).difference(union(water,square).buffer(3)),
              box(-1354,345,-1141,474).difference(water.buffer(3))],232,seed=17)
    for q in (water,square):
        flat(s,g,'ivory',q.buffer(1.2).intersection(grounds.free),1.34)
        flat(s,g,'pool' if q is water else 'buff',q.intersection(grounds.free),1.38)
    # Preserve the mapped limits of both sports surfaces and their orientation.
    bounds=(-1120,373,-1022,521)
    pitch=surface(grounds.data,'pitch',bounds)
    track=surface(grounds.data,'track',bounds)
    flat(s,g,'terracotta',track,1.31)
    for b in range(1,6):
        q=track.buffer(-b*1.1,quad_segs=5)
        flat(s,g,'ivory',q.boundary.buffer(.08),1.36)
    flat(s,g,'sod',pitch,1.38)
    for i in range(10):
        p=rect(-1068+(i-4.5)*2.38,440+(i-4.5)*7.24,43,7.57,-18.5).intersection(pitch)
        if i%2:flat(s,g,'grove4',p,1.405)
    for q in [rect(-1068,440,40,72,-18.5),Point(-1068,440).buffer(7),rect(-1068,440,40,.20,-18.5),
              *[rect(-1068+9.5*i,440+28.9*i,23,11,-18.5) for i in (-1,1)]]:
        flat(s,g,'ivory',q.boundary.buffer(.105).intersection(pitch),1.44)


def plaza_work(s,plans,grounds,records):
    g=LAND+'China Overseas'
    site=Polygon([(-986,-176),(-890,-201),(-914,-300),(-994,-279)])
    q=Polygon([(-978,-184),(-898,-206),(-921,-289),(-944,-283),(-926,-221),(-983,-205)])
    p=max(parts(q.intersection(grounds.free.buffer(-1))),key=lambda t:t.area).simplify(.24)
    k='I0620'
    plans[k]=p
    group=ROOT+k
    slab(s,group,'blueglass',p,.25,13.8)
    facade(s,group,p,1,13.9)
    for z in (4.6,9,13.8):slab(s,group,'frost',p.buffer(.24,quad_segs=1),z,z+.48)
    rim(s,group,p,14.28,'edge',.42,.82)
    slab(s,group,'tile',p.buffer(-.42),14.28,14.36)
    step=p.buffer(-3,quad_segs=1).intersection(box(-978,-250,-909,-184))
    slab(s,group,'clear',step,14.36,17.8)
    rim(s,group,step,17.8,'stone',.36,.55)
    for m in range(4):
        core=rect(-960+m*12,-197-m*3.27,8,4,-15).intersection(step)
        slab(s,group,'steel',core,17.8,19.2)
    records.append(record(k,'中国海外大厦北侧 · 沿街裙房',p,19.2,'商业建筑',
                       '沿街低层屋面按影像估绘，遮挡区域和功能未核实。','按低层屋面比例暂估'))
    site=site.difference(p)
    grounds.garden(g,site,[([(-992,-247),(-964,-231),(-946,-239),(-938,-270)],5)],
                  [oval(-960,-253,21,14,-17),oval(-973,-219,19,9),rect(-928,-265,11,51,-15)],40)
    g=LAND+'Dajia court'
    site=Polygon([(-1036,100),(-1026,144),(-851,145),(-835,7),(-872,4)])
    lanes=[([(-1032,128),(-980,105),(-918,76),(-866,40),(-843,9)],7.4),
           ([(-946,140),(-941,112),(-924,98),(-904,110),(-899,140)],5.5),
           ([(-920,77),(-897,66),(-877,76),(-874,114)],4.5)]
    grounds.garden(g,site,lanes,[rect(-987,122,73,16,-7),oval(-922,120,15,13),
                       oval(-868,26,10,18,18),oval(-900,85,16,9,25),oval(-881,48,10,8)],65,seed=26)
    for x,y,angle in [(-884,101,3),(-881,80,39),(-859,51,15)]:
        roof=rect(x,y,9,17,angle).intersection(grounds.free)
        slab(s,g,'haze',roof,5.4,5.8)
        for q in parts(roof):
            for pt in list(q.exterior.coords)[:-1]:rod(s,g,'steel',(*pt,1.23),(*pt,5.4),.18)
    g=LAND+'Spring west'
    q=Polygon([(-497,173),(-491,258),(-370,260),(-342,147),(-394,126)])
    yard=grounds.garden(g,q,[],[Polygon([(-456,176),(-373,164),(-388,239),(-434,236)]),
                 Polygon([(-490,191),(-464,244),(-441,247)])],51,seed=42)
    wall=Line([(-427,247),(-433,182),(-354,165)])
    for i in range(6):
        ribbon=wall.offset_curve(i*1.28,join_style='mitre').buffer(.66,cap_style='flat',join_style='mitre').intersection(yard)
        slab(s,g,'stone' if i%3!=1 else 'hedge',ribbon,1.25,1.7+i*.58)
    for i in range(2):
        p=rect(-412+6.8*i,239,6.2,10,-5).intersection(yard)
        flat(s,g,'court',p,1.45)
        flat(s,g,'ivory',p.buffer(-.55).boundary.buffer(.09),1.5)
    for points in [[(-484,157),(-456,187),(-437,224),(-417,259)],[(-490,154),(-407,136),(-343,150)]]:
        flat(s,g,'ivory',curve(points).buffer(3).intersection(yard),1.39)

def museum(s,plans,grounds,records,base):
    p=plans['B0472']
    g=ROOT+'B0472'
    slab(s,g,'blueglass',p,.3,9.8)
    facade(s,g,p,.5,9.8,4.3)
    slab(s,g,'soft',p,9.8,10.3)
    rim(s,g,p,10.3,'edge',.4,.75)
    # Rounded exhibition roof on the west side. Direction of the trusses is inferred.
    def vertex(i,j):
        a,b=i*math.tau/24,j*math.pi/16
        return -1153+12.4*math.cos(b)*math.cos(a),-791+12.4*math.cos(b)*math.sin(a),10.3+10.57*math.sin(b)
    for i in range(24):
        for j in range(8):
            a,b,c,d=vertex(i,j),vertex(i+1,j),vertex(i+1,j+1),vertex(i,j+1)
            s.mesh(g,'Bay2 clear',[a,b,c,d],[(0,1,2),(0,2,3)])
            rod(s,g,'ivory',a,b,.14);rod(s,g,'edge',a,d,.14)
            rod(s,g,'steel',a,c,.075)
    for x in range(-1135,-1106,5):
        rod(s,g,'steel',(x,-773,1),(x+5,-773,9.7),.22)
        rod(s,g,'steel',(x,-773,9.7),(x+5,-773,1),.22)
    records.append(record('B0472','中国钢结构博物馆',p,21,'公共建筑',
                          '地图轮廓与航片中的圆形屋面，钢构、曲率及高度为估绘。','按屋顶比例估绘，含圆顶'))
    # Follow the two excavation outlines already traced in the source model.
    doc,blob=base
    sites=[]
    for mesh in doc['meshes']:
        if not mesh['name'].startswith('Landscape/Houhai south of CNOOC/'):continue
        for prim in mesh['primitives']:
            if doc['materials'][prim['material']]['name']!='Houhai lot excavation':continue
            v=_array(doc,blob,prim['attributes']['POSITION'])
            f=_array(doc,blob,prim['indices']).reshape(-1,3)
            sites.append(sp.union_all(sp.polygons(v[f][:,:,[0,2]]*[1,-1])).intersection(grounds.free))
    assert len(sites)==2
    g=LAND+'Construction courts'
    for q in sites:
        slab(s,g,'cut',q,.29,1.09)
        for i in range(4):
            b=q.buffer(-i*2.4,quad_segs=2)
            rim(s,g,b,1.09,'concrete' if i%2==0 else 'earth',2.41,5.9-i*1.42)
        core=q.buffer(-11,quad_segs=2)
        flat(s,g,'gravel',core,1.16)
        x0,y0,x1,y1=q.bounds
        for i,x in enumerate(np.arange(x0+8,x1-3,13.5)):
            h=5.45
            for j,y in enumerate(np.arange(y0+9,y1-3,14)):
                if not sp.contains_xy(core,x,y):continue
                s.box(g,'Bay2 concrete',x,y,1.16,2,2,h-1.16)
                s.box(g,'Bay2 tin',x,y,h,3.1,3.1,.38)
            for u in [Line([(x,y0),(x,y1)]),Line([(x-31,y0),(x+29,y1)])]:
                b=u.buffer(.43,cap_style='flat').intersection(q.buffer(-3))
                slab(s,g,'pergola' if i%2 else 'steel',b,h+.1,h+.69)
        rim(s,g,q.buffer(.48),6.99,'tinblue',.7,1.4)
    for x,y,w,h in [(-1154,-626,68,40),(-1141,-545,65,74),(-1041,-623,74,45),(-1151,-731,67,43),
                    (-1258,-859,98,49),(-1145,-863,66,81),(-1055,-733,75,42),(-1080,-962,52,32)]:
        yard=grounds.free.intersection(rect(x,y,w,h))
        flat(s,g,'gravel',yard,1.19)
        rim(s,g,yard,1.19,'tin',.34,1.45)
        for j in range(round((h-4)/16)):
            q=rect(x+(j%2-.5)*10,y-h/2+10+j*16,w*.65,9).intersection(yard.buffer(-1))
            q=union(*[b for b in parts(q) if b.area>37])
            slab(s,g,'stone',q,1.19,4.7)
            slab(s,g,('tinblue','soft','tin')[j%3],q,4.7,5.01)
            rim(s,g,q,5.01,'edge',.19,.19)
        grounds.grove(g,yard.difference(rect(x,y,w*.81,h)),9,1.2,abs(x))


def east(s,base,plans,d,w,oppo):
    grounds=Grounds(s,d,plans,(1630,160,3030,1390))
    g=oppo['group']+'/Public gardens'
    site=oval(1833,1091,87,91,-27)
    gardens=[oval(1779,1117,12,39,18),oval(1863,1156,37,15,20),
             oval(1889,1035,15,33,-32),oval(1799,1037,23,13,23)]
    grounds.garden(g,site,[([(1751,1092),(1788,1157),(1854,1168),(1905,1116),(1901,1052),(1863,1016),(1790,1021)],6.3)],
                   gardens,118,1.67,13)
    for p in gardens:
        q=p.intersection(grounds.green)
        rim(s,g,q,1.78,'edge',.49,.56)
    # Trees on the low terraces follow the real generated decks, clear of glazing.
    terraces={}
    shells=[]
    for name,batches in s.groups.items():
        if not name.startswith(oppo['group']+'/'):continue
        for m,b in batches.items():
            v=np.asarray(b.p).reshape(-1,3)
            if name.endswith('Stepped roofs'):
                for z in np.unique(v[:,1]):
                    if z<14:continue
                    pt=v[np.isclose(v[:,1],z)][:,[0,2]]*[1,-1]
                    terraces[float(z)]=sp.Polygon(pt[::3]).buffer(0) if len(pt)%3==0 else sp.MultiPoint(pt).convex_hull
            elif name.endswith('Curved glass'):
                shells.append(sp.MultiPoint(v[::8][:,[0,2]]*[1,-1]).convex_hull)
    roof_trees=0
    for h,p in terraces.items():
        beds=p.buffer(-1).difference(p.buffer(-5)).difference(sp.union_all(shells).buffer(2))
        flat(s,g,'hedge',beds,h+.11)
        roof_trees+=grounds.grove(g,beds,25,h+.14,78,1,1.48)
    doc,blob=base
    civic=next(m for m in doc['meshes'] if m['name']=='Projects/Masterplan/Civic spaces')
    surfaces={}
    for prim in civic['primitives']:
        m=doc['materials'][prim['material']]['name']
        if m not in ('HQ green axis','HQ walkways','HQ reflecting pool','HQ pool stone','HQ meadow','HQ public terraces'):continue
        v=_array(doc,blob,prim['attributes']['POSITION'])
        f=_array(doc,blob,prim['indices']).reshape(-1,3)
        surfaces[m]=sp.union_all(sp.polygons(v[f][:,:,[0,2]]*[1,-1])).buffer(0)
    grass=surfaces.pop('HQ green axis').intersection(grounds.green)
    path=surfaces['HQ walkways']
    clear=grass.difference(sp.union_all(list(surfaces.values())).buffer(.52))
    g='Projects/Masterplan/Civic spaces/Planted rooms'
    garlands=[]
    for i,(x,y,a,b,t) in enumerate([(2340,523,31,46,-17),(2283,677,27,46,9),(2363,685,22,45,-14),
                                   (2327,853,34,57,32),(2302,927,36,26,-17),(2342,1072,32,44,20),
                                   (2290,1155,25,53,-14),(2343,1264,29,42,19)]):
        q=oval(x,y,a,b,t).intersection(clear)
        garlands.append(q)
        flat(s,g,'turf',q,1.84)
        flat(s,g,'garden' if i%2 else 'grove4',q.buffer(-5,quad_segs=3),1.87)
        flat(s,g,'border',q.difference(q.buffer(-1.3,quad_segs=3)),1.91)
    planted=grounds.grove(g,clear.difference(sp.union_all(garlands).buffer(-2)),310,1.7,299,1.9,4.25)
    # Small garden overlooks facing the original paths. Keep the walkable band clear.
    decks=clear.intersection(path.buffer(7)).difference(path.buffer(1.3))
    shelf=union(*(Point(x,y).buffer(20) for x,y in [(2296,541),(2340,698),(2345,858),(2284,1059),(2337,1207)]))
    for p in parts(decks.intersection(shelf)):
        if p.area<34:continue
        slab(s,g,'decking',p,1.74,2.12)
        rim(s,g,p,2.12,'buff',.36,.22)
    rnd=random.Random(234)
    band=clear.intersection(path.buffer(2.1)).difference(decks)
    for p in parts(band):
        if p.area<13:continue
        p=p.exterior
        for length in np.arange(rnd.uniform(4,19),p.length,49):
            x,y=p.interpolate(length).coords[0]
            rod(s,g,'upright',(x,y,1.76),(x,y,4.7),.1)
            s.box(g,'Bay2 lamp',x,y,4.65,.54,.54,.35)
    coast=(1660,201,2990,398)
    g=LAND+'Coastal woods'
    meadow=surface(d,'grass',coast)
    wood=surface(d,'wood',coast)
    park=union(wood,meadow).intersection(grounds.green)
    walk=surface(w,'walk',coast);cycle=surface(w,'cycle',coast)
    trail=cycle.intersection(grounds.free)
    flat(s,g,'track',trail,1.75)
    flat(s,g,'curb',trail.boundary.buffer(.15).intersection(grounds.free),1.78)
    allow=park.difference(union(walk,cycle).buffer(1.1))
    grove=wood.intersection(allow)
    flat(s,g,'grove4',grove,1.22)
    pockets=allow.difference(grove).intersection(union(*(oval(x,323+17*math.cos(x),44,31,x%46) for x in range(1690,3000,71))))
    flat(s,g,'turf',pockets,1.21)
    coast_trees=grounds.grove(g,grove,690,1.25,61,2.2,4.75)+grounds.grove(g,pockets,420,1.24,333,1.7,3.8)
    return dict(axis_trees=planted,coast_trees=coast_trees,terrace_trees=roof_trees,
                shore_cycle_m2=round(trail.area),cycle_road_m2=round(trail.intersection(grounds.road).area,3),
                cycle_water_m2=round(trail.intersection(grounds.ground['sea']).area,3))
