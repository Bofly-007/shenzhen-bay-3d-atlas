"""Street design scenario along Shenwan 1st Road. Boundary and structures
of the unconfirmed western park are a study, visible in stage 2 only.
"""
import math
import shapely as sp
from shapely.geometry import Point,box,Polygon
from atlas2_audit import data
from atlas2_sites import tree,slab,rim,parts
from bay_blocks import Grounds,housing,rect,oval,union
from talent_park import curve
from yuehai_streets import flat,surface

GUIDE='https://www.sz.gov.cn/cn/xxgk/zfxxgj/zwdt/content/post_11067881.html'
STAGE='Shenwan west study'
BLOCKS=['B0620','B0621','B0623','B0708','B0710','B0713','B0714','B0715','B0716']
PAVILIONS=[('WP001','深湾一路 · 南段廊亭推演',1718,537,6.1),
           ('WP002','深湾一路 · 北段廊亭推演',1741,684,5.4)]
LIMITS=(1320,449,2030,1530)


def architecture(s,plans,rows):
    ev=data('houhai/metric-evidence.json.gz')['records']
    base='Buildings/Shenwan frontage/'
    entries=[]
    heights={}
    for k in BLOCKS:
        p=plans[k]
        group=base+k
        grid=ev.get(k,{}).get('cnbh2020')
        h=grid['median_m'] if grid else {'B0620':8.2,'B0623':20.3}[k]
        if grid:heights[k]=[h,grid['valid_px']]
        name=rows[k][1] or ('白石三道南侧校舍 ' if k<'B0710' else '白石二道北侧校舍 ')+k
        if k!='B0710':
            housing(s,group,p,h,school=True)
            x,y=p.representative_point().coords[0]
            cap=p.buffer(-1.1).intersection(rect(x,y,8,6))
            slab(s,group,'stone',cap,h-2,h)
        else:
            slab(s,group,'baywindow',p,.05,h-1.4)
            for j in range(4):
                z=3.8+j*4.65
                slab(s,group,'frost',p.buffer(.26,join_style='mitre'),z,z+.29)
            for q in parts(p):
                for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
                    n=round(math.dist(a,b)/3.7)
                    for i in range(n):
                        u=(i+.5)/n
                        s.box(group,'Bay2 frost',a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1]),
                              1.3,.38,.42,h-2.63)
            slab(s,group,'ivory',p,h-1.4,h-.73)
            rim(s,group,p,h-.73,'soft',.47,.73)
            slab(s,group,'slate',p.buffer(-4),h-.73,h-.66)
            for y in (1089,1189):
                for a in range(3):
                    panel=p.buffer(-2).intersection(rect(1716,y+a*3,14,1.85))
                    slab(s,group,'clear',panel,h-.66,h-.34)
        entries.append((k,name,p,h,group))
    # Mapped bus terminus immediately south of the exhibition centre.
    yard='Streets/Shahe east interchange'
    apron=Polygon([(1690.2,1060.5),(1760.3,1061),(1760.3,1025.2),(1690.8,1024.6)])
    apron=apron.buffer(-3).buffer(3)
    flat(s,yard,'concrete',apron,1.11)
    flat(s,yard,'asphalt',apron.buffer(-1.6),1.16)
    island=rect(1725,1042,41,6).buffer(2.2)
    slab(s,yard,'curb',island,1.16,1.4)
    flat(s,yard,'turf',island.buffer(-1.5),1.44)
    for i in range(6):
        x=1702+i*8.2
        s.box(yard,'Bay2 ivory',x,1053,1.21,.19,8,.06,21)
        tree(s,yard,x+2.4,1042,1.44,2.2,i)
    for x in (1703,1710,1717,1724,1731,1738,1745):
        s.box(yard,'Bay2 steel',x,1028.3,1.15,.21,.24,3.7)
    s.box(yard,'Bay2 frost',1724,1028.3,4.85,45,3.2,.34)
    s.box(yard,'Bay2 clear',1724,1028.3,5.19,42.8,2.5,.08)
    return entries,dict(grid_heights_and_samples=heights)


def shelter(s,g,x,y,h):
    p=rect(x,y,12,28)
    slab(s,g,'stone',p,.73,1.65)
    slab(s,g,'decking',p.buffer(-.42),1.65,1.76)
    for sign in (-1,1):
        for offset in range(-12,13,6):
            s.rod(g,'Bay2 steel',(x+sign*4.4,y+offset,1.65),(x+sign*4.4,y+offset,h-.4),.18,8)
        s.box(g,'Bay2 slat',x+sign*4.42,y,1.76,.8,12,.46)
        s.box(g,'Bay2 ivory',x+sign*4.4,y,h-.47,.33,27,.33)
    for j in range(-22,23):
        s.box(g,'Bay2 ivory',x,y+.62*j,h-.2,12,.38,.2)
    slab(s,g,'soft',rect(x,y,9.6,13.3),h-.25,h-.16)
    return p


def plan(s,d,plans):
    land=Grounds(s,d,plans,LIMITS)
    g='Landscape/'+STAGE+'/'
    for k,c in [('AvenueMint','93b877'),('AvenueCycle','bd856b'),('AvenueWalk','d7cbb2'),
                ('AvenueLeaf','7ca460'),('AvenueGrass','b1cd83')]:s.mat('Bay2 '+k,c,.02,.78)
    road=land.road
    south=Polygon([(1687,737),(1689,476),(1764,476),(1765,548),(1753,627),(1776,730)])
    middle=Polygon([(1683,968),(1685,778),(1747,778),(1744,968)])
    north=union(box(1677,1011,1695,1307),box(1682,1215,1752,1307),
                box(1735,1072,1751,1220),box(1750,1230,1949,1261),
                box(1726,1180,1787,1257))
    edges=union(box(1647,475,1663,1430),box(1678,1324,1691,1498),
                box(1350,965,1660,982),box(1373,771,1661,785),
                box(1531,999,1656,1018),box(1683,1300,1998,1314))
    protected=union(*(surface(d,k,LIMITS) for k in ['pitch','track','playground','pond']),
                    land.ground['path'],*(p.buffer(1.6) for p in plans.values() if p.intersects(box(*LIMITS))))
    safe=land.free.difference(union(protected,box(1690,1024,1761,1062)))
    zone=union(south,middle,north,edges).intersection(safe)
    entries=[]
    for k,label,x,y,h in PAVILIONS:
        group='Buildings/'+STAGE+'/'+k
        p=shelter(s,group,x,y,h)
        assert p.difference(zone).area<.01,(k,p.difference(zone).area)
        entries.append((k,label,p,h,group))
    structures=union(*(e[2] for e in entries))
    spine=curve([(1693,470),(1692,660),(1689,932),(1685,1160),(1683,1490)])
    cycle=spine.buffer(1.86).intersection(zone)
    paved=[[(1698,472),(1699,563),(1696,705),(1695,832),(1694,955),(1690,1080),(1690,1308)],
           [(1704,477),(1718,518),(1718,561),(1739,605),(1731,644),(1741,686),(1731,716),(1696,739)],
           [(1695,576),(1711,584),(1742,599),(1766,578)],
           [(1697,654),(1720,636),(1744,643),(1765,669)],
           [(1696,711),(1722,691),(1741,685),(1765,698)],
           [(1697,775),(1727,801),(1737,849),(1712,884),(1725,923),(1695,976)],
           [(1690,836),(1719,824),(1753,833)],[(1693,895),(1718,910),(1745,899)],
           [(1691,1220),(1725,1243),(1809,1246),(1950,1243)],
           [(1741,1070),(1743,1151),(1741,1232)],[(1657,475),(1655,835),(1654,1210),(1655,1435)]]
    paths=union(*(curve(a).buffer(2.72 if i<2 else 1.81,quad_segs=4) for i,a in enumerate(paved)))
    nodes=union(oval(1717,537,15,24),oval(1742,684,14,21),oval(1723,880,10,12),
                oval(1715,1241,12,10),oval(1710,591,10,6,-14))
    walks=union(paths,nodes).intersection(zone).difference(cycle)
    flat(s,g+'Park','AvenueMint',zone,1.17)
    flat(s,g+'Park','AvenueGrass',zone.buffer(-2.18,quad_segs=3),1.22)
    flat(s,g+'Slow streets','curb',walks,1.33)
    flat(s,g+'Slow streets','AvenueWalk',walks.buffer(-.25,quad_segs=3),1.37)
    flat(s,g+'Slow streets','AvenueCycle',cycle,1.41)
    flat(s,g+'Slow streets','ivory',cycle.boundary.buffer(.089,quad_segs=2).intersection(zone),1.44)
    greens=zone.difference(union(walks,cycle,structures).buffer(1.42,quad_segs=2))
    margins=greens.intersection(zone.boundary.buffer(9.6))
    flat(s,g+'Groves','AvenueLeaf',margins,1.27)
    land.grove(g+'Groves',margins.buffer(-.8),344,1.29,1557,2.35,4)
    land.grove(g+'Groves',greens.difference(margins.buffer(3)),127,1.26,1558,2.1,4.4)
    assert zone.intersection(road).area<.001
    # Bring the southern planting above the existing masterplan terrace at
    # 1.70 m. Keep the rest at street level and maintain the roof heights.
    for key,batches in s.groups.items():
        if not key.startswith(g) and not key.startswith('Buildings/'+STAGE+'/'):continue
        for b in batches.values():
            for j in range(0,len(b.p),3):
                if -b.p[j+2]<745 and 1684<b.p[j]<1780 and b.p[j+1]<4:
                    b.p[j+1]+=.66
    return entries,dict(trees=land.planted,area_m2=round(zone.area),walk_m2=round(walks.area),
                        cycle_m2=round(cycle.area),road_overlap_m2=round(zone.intersection(road).area,4))


def stage(doc):
    e=doc['extras']
    groups=[n for n in doc['nodes'] if n['name']==STAGE]
    assert len(groups)==2,len(groups)
    for n in groups:n.setdefault('extras',{})['atlasStage']=2
    for k,*_ in PAVILIONS:
        e['atlasStages'][k]=2
        e['evidenceGrades'][k]='规划推演 · 位置与体量示意'
