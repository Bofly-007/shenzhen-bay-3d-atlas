"""OCT Harbour, island groups and hospital forecourts. Follow the mapped water edge."""
import math
import shapely as sp
from shapely.geometry import box, Point, LineString, Polygon
from shenwan_courts import flat, slab, rim, oval, rect, clean, union, curve, tree, panel, parts
from super_campus import belt, grove
from yuehai_streets import surface
from hq_terraces import mullions

G='Landscape/OCT Harbour/'
PIC='https://www.arcgis.com/home/webmap/viewer.html?center=113.9851,22.5265&level=17&basemap=satellite'
NAMES={'B1462':'欢乐海岸购物中心 · 北岸商业基座','B1171':'欢乐海岸 · 中影国际影城所在商业楼',
       'B1529':'香港大学深圳医院 · 北侧医疗楼'}


def theatre(s,clear):
    # Segment of a fan open towards the water. Respect the existing narrow
    # diagonal building immediately west of the venue and the lakeside walk.
    g=G+'Waterside theatre'
    def sector(r0,r1,a=-1.09,b=1.09):
        angles=[a+(b-a)*i/34 for i in range(35)]
        pts=[(4039+r*math.sin(t),667-r*math.cos(t)) for r,ts in
             [(r1,angles),(r0,reversed(angles))] for t in ts]
        return Polygon(pts).intersection(clear)
    ground=sector(3,74)
    slab(s,g,'basalt',ground,1.8,2.83)
    slab(s,g,'timber',sector(3,21),2.71,3.49)
    for i in range(16):
        z=3.54+i*.49
        q=sector(23+i*2.14,25.13+i*2.14)
        slab(s,g,'chalk' if i%4==0 else 'timber',q,2.78,z)
        for j in (-2,-1,0,1,2):
            flat(s,g,'sand',sector(23+i*2.14,25.13+i*2.14,j*.41-.017,j*.41+.017),z+.037)
    terrace=sector(57.3,72.3)
    slab(s,g,'sand',terrace,2.68,11.17)
    for i in range(11):
        t=.201*(i-5)
        x,y=4039+64*math.sin(t),667-64*math.cos(t)
        if not terrace.contains(Point(x,y)):continue
        s.rod(g,'Bay2 brass',(x,y,11.12),(x,y,19.7),.47,7)
        rib=sector(48,69,t-.085,t+.085)
        slab(s,g,'chalk',rib,19.41,19.93)
    return ground


def architecture(s,plans,rows,study):
    changed=[]
    for k,p in plans.items():
        r=rows[k]
        if not study.contains(Point(*r[3:5])) or not k.startswith('B'):continue
        if p.area<23 or r[6]>1 or r[5]>32:continue
        x,y,h=r[3:6]
        island=x<3650 or k in ('B1094','B1095')
        g='Buildings/OCT Harbour details/'+('Island suites' if island else 'Hospital' if x>4430 else 'Shops')
        changed.append(k)
        roof=p.buffer(-.41,join_style='mitre')
        flat(s,g,'chalk' if island else 'tin',roof,h+.17)
        rim(s,g,roof,h+.17,'porcelain',.43,.52)
        for q in parts(p.buffer(-1.66,join_style='mitre')):
            a,b,A,B=q.bounds
            if island:
                slab(s,g,'satin',q,h+.16,h+.71)
                flat(s,g,'basalt',q.buffer(-.87),h+.735)
                service=rect(a+(A-a)*.62,b+(B-b)*.56,6.6,4.6).intersection(q)
                slab(s,g,'chalk',service,h+.73,h+1.81)
                flat(s,g,'tinted',service.buffer(-.53),h+1.84)
            else:
                flat(s,g,'roofGrey',q,h+.21)
                for i in range(round(a)+5,round(A),17):
                    for j in range(round(b)+5,round(B),21):
                        if not q.contains(Point(i,j).buffer(3.7)):continue
                        block=rect(i,j,5.6,4.13)
                        slab(s,g,'satin',block,h+.24,h+1.55)
                        flat(s,g,'tinted',block.buffer(-.48),h+1.59)
                        for u in (-1.4,0,1.4):
                            flat(s,g,'tin',rect(i+u,j,.29,4),h+1.62)
        if island or h<=12 or k in NAMES:
            mullions(s,g,p,2.,h-.2,3.76,'chalk',.31,.29)
            for q in parts(p):
                for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                    if math.dist(a,b)<1.73:continue
                    panel(s,g,'Bay2 '+('tinted' if island else 'waterGlass'),a,b,2.26,min(4.47,h-.34),.21)
                    panel(s,g,'Bay2 porcelain',a,b,h-.46,h-.042,.34)
    return changed


def build(s,plans,rows,d):
    bounds=(3260,465,4860,1156)
    window=box(*bounds)
    shore=Polygon([(3308,489),(3510,474),(4080,549),(4304,625),(4371,743),
                   (4333,1181),(3322,991)])
    clinic=Polygon([(4387,724),(4444,1144),(4807,1154),(4831,920),(4590,775)])
    study=union(shore,clinic).intersection(window)
    water=surface(d,'pond',bounds)
    roads=union(*[surface(d,k,bounds) for k in ('road','viaduct','path')])
    built=sp.union_all([v for v in plans.values() if v.intersects(window)])
    land=study.difference(union(water.buffer(.42),roads.buffer(.91),built.buffer(.61)))
    venue=theatre(s,land)
    ground=land.difference(venue.buffer(.49))
    # Promenade follows concave bays and the narrow channels around the
    # islands. Avoid drawing through mapped water, lanes or occupied buildings.
    edge=water.buffer(7.8).difference(water.buffer(4.1))
    walks=union(edge,*[belt(p,w) for p,w in [
        ([(3341,538),(3353,805),(3372,916),(3489,988)],4),
        ([(3484,600),(3490,789),(3496,915)],3.5),
        ([(3657,987),(3851,937),(4037,945),(4202,1094)],6.6),
        ([(3675,560),(3798,610),(3912,632),(4037,563),(4265,660)],5.2),
        ([(4173,697),(4226,788),(4202,943),(4240,1060)],5.1),
        ([(4443,769),(4465,916),(4498,1045),(4497,1128)],6.2),
        ([(4462,955),(4511,959),(4740,1001),(4830,1016)],6.4),
        ([(4510,798),(4552,792),(4623,848),(4779,907)],5.3)]])
    walks=walks.intersection(ground)
    lakefront=union(oval(3988,906,137,31,1),oval(4268,668,73,24,26),
                    oval(4148,710,52,29,-8),oval(3775,616,96,26,16),
                    oval(4531,948,46,10,4),oval(4485,1025,23,33,6))
    beds=ground.difference(union(lakefront,walks.buffer(.55)))
    beds=beds.buffer(-.89,quad_segs=3).buffer(.86,quad_segs=3)
    flat(s,G+'Forecourts','sand',ground,1.88)
    flat(s,G+'Shore paths','chalk',walks,1.99)
    flat(s,G+'Banks','tea',beds,1.955)
    flat(s,G+'Reeds','moss',beds.intersection(water.buffer(3.86)),2.001)
    counts=[]
    for j,(tile,spacing,sc) in enumerate([(box(3260,465,3730,1156),5.46,.73),(box(3730,465,4382,1156),7.75,.90),
                                        (box(4382,465,4860,1156),9.25,1.05)]):
        counts.append(grove(s,G+'Shore canopy',beds.intersection(tile),809+j,spacing,1.97,sc))
    # Low waterfront planting pockets in the narrow island setbacks.
    small=beds.intersection(box(3295,500,3810,994))
    for idx,q in enumerate(parts(small.buffer(-1.24))):
        if q.area<4.5:continue
        for i in range(1,int(q.exterior.length),11):
            x,y=q.exterior.interpolate(i).coords[0]
            tree(s,G+'Island hedges',x,y,1.97,1.07,i+idx)
    # Decks on the landward side. No new geometry in the lake itself.
    for x,y,w,t in [(3674,794,6,25),(3731,753,24,7),(3832,914,38,7),
                    (3978,929,30,12),(4104,729,12,21),(3620,555,26,9)]:
        deck=rect(x,y,w,t).intersection(ground)
        slab(s,G+'Landings','timber',deck,1.97,2.24)
    assert beds.intersection(water).area<.01 and beds.intersection(roads).area<.01
    return dict(shores=counts,refined_roofs=architecture(s,plans,rows,study),
                planted_m2=round(beds.area),theatre_m2=round(venue.area),
                shore_water_overlap_m2=0,source=PIC)
