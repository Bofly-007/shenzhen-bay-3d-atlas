"""Build revised sites from the preserved 1.0.2 geometry and the T207-0068 sheet."""
import math
import shapely as sp

from atlas2_audit import shape
from one_bay import GROUP, panel
from revise_open_parcels import ANT, PERMIT

POD = GROUP+'/Podium 2'
COURT = GROUP+'/South courtyard'
MAT = {'glaze':'75939a','clear':'99b7b7','stone':'e2dbcb','trim':'c3beb4','reveal':'586e72',
       'tile':'cac5b8','edge':'f3ecdd','wall':'acada4','brick':'b59174','path':'e1d8c4',
       'deck':'b69675','pool':'539a9b','deep':'407f86','hedge':'779859','lawn':'9fae74',
       'crown':'558454','dark':'386a54','leaf':'96ad61','stem':'796859','rail':'8d9d9b'}


def material(s):
    for k,v in MAT.items():
        glass = k in ('glaze','clear','pool','deep')
        s.mat('Bay2 '+k,'#'+v,.16 if glass else .025,.35 if glass else .72)


def parts(poly):
    for p in sp.get_parts(poly):
        if p.geom_type=='Polygon' and p.area>.001:
            yield sp.orient_polygons(p)


def slab(s,g,m,p,z,h):
    """Extrude each boundary and cap the actual polygon, including its interior rings."""
    for region in parts(p):
        for face in sp.get_parts(sp.constrained_delaunay_triangles(region)):
            xy=list(sp.orient_polygons(face).exterior.coords)[:3]
            s.mesh(g,'Bay2 '+m,[(x,y,a) for a in (z,h) for x,y in xy],[(2,1,0),(3,4,5)])
        for ring in [region.exterior,*region.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                panel(s,g,'Bay2 '+m,a,b,z,h)


def rim(s,g,p,z,m='edge',w=.17,h=.22):
    inner=p.buffer(-w,join_style='mitre')
    slab(s,g,m,p.difference(inner),z,z+h)


def tree(s,g,x,y,z,r,i):
    h=r*1.5
    s.rod(g,'Bay2 stem',(x,y,z),(x,y,z+h),r*.06,6)
    verts=[]
    for l,(rad,dz) in enumerate([(.39,-.37),(.91,.02),(.80,.59),(.26,1)]):
        for j in range(8):
            a=math.tau*(j+.32*l+i*.08)/8
            d=rad*r*(1+.09*math.sin(i+3*j))
            verts.append((x+d*math.cos(a),y+d*math.sin(a),z+h+dz*r))
    faces=[(k*8+j,k*8+(j+1)%8,k*8+8+(j+1)%8,k*8+8+j) for k in range(3) for j in range(8)]
    s.mesh(g,'Bay2 '+('dark','crown','leaf','crown')[i%4],verts,faces+[tuple(range(24,32))])


def facade(s,g,p,z,h,pitch=3.3):
    for region in parts(p):
        for ring in [region.exterior,*region.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<.8:
                    continue
                count=max(1,round(length/pitch))
                for i in range(count):
                    panel(s,g,'Bay2 reveal',a,b,z,h,.025,i/count,min(1,i/count+.21/length))
                    if i%3==1:
                        panel(s,g,'Bay2 clear',a,b,z,h,.03,(i+.075)/count,(i+.95)/count)
                if length>7:
                    for t in (0,1-.72/length):
                        panel(s,g,'Bay2 stone',a,b,z,h,.095,t,t+.72/length)


def antiya(s,e):
    # Local affine fit from the four mapped roofs. Clip the western frontage to the street.
    def site(loop):
        return sp.Polygon([(2059+(x-102)*.211,1287-(y-143)*.211) for x,y in loop])
    parcel=site([(29,98),(68,55),(365,55),(432,98),(432,555),(382,611),(67,611),(29,555)])
    parcel=parcel.intersection(sp.box(2050.7,1187,2129.8,1305))
    units=[shape(e['footprints']['I017'+str(n)]) for n in range(1,5)]
    hall=site([(79,323),(115,323),(115,384),(79,384)])
    apron=site([(175,241),(224,257),(310,331),(346,305),(362,335),(378,407),
                (249,416),(162,346),(127,335),(122,379),(81,375),(81,247)])
    podium=parcel.difference(apron).difference(hall)
    assert len(list(parts(podium)))==1 and len(podium.interiors)==1
    for k in ('G2212','G2031'):
        assert parcel.disjoint(shape(e['footprints'][k]))
    g=ANT+'/I0175 Shared terrace'
    # The plan's 19.40 and 23.95 are labels on the drawing. Local height conversion is estimated.
    base=podium.difference(sp.union_all(units))
    slab(s,g,'glaze',base,.23,19.14)
    facade(s,g,base,.46,19.1,4.4)
    for z in (.3,9.4,18.92):
        slab(s,g,'stone',base,z,z+.48)
    slab(s,g,'tile',base,19.4,19.46)
    rim(s,g,podium,19.46,'edge',.24,.6)
    strips=[[(30,196),(195,196),(235,210),(341,300),(316,334),(209,253),(179,246),(30,246)],
            [(150,340),(244,410),(373,399),(381,444),(259,458),(260,482),(206,483),(207,446),(121,380)]]
    for loop in strips:
        terrace=site(loop).intersection(base.buffer(-.6))
        slab(s,g,'path',terrace,19.46,19.58)
        rim(s,g,terrace,19.58,'hedge',.64,.36)
    garden=base.buffer(-1.4).difference(sp.union_all([site(loop).buffer(1.3) for loop in strips]))
    slab(s,g,'lawn',garden,19.46,19.56)
    for i,(x,y) in enumerate([(2075,1298),(2084,1299),(2094,1298),(2104,1296),
                             (2118,1288),(2125,1253),(2125,1241),(2085,1194),(2074,1193),
                             (2064,1196),(2055,1200),(2116,1195),(2122,1214)]):
        if garden.contains(sp.Point(x,y).buffer(1.25)):
            tree(s,g,x,y,19.55,1.45,i)
    h=ANT+'/I0176 Entrance lobby'
    slab(s,h,'reveal',hall,.18,23.6)
    facade(s,h,hall,.3,23.6,2.1)
    for z in (7.65,15.8,23.55):
        slab(s,h,'stone',hall.buffer(.2),z,z+.40)
    slab(s,h,'brick',sp.box(2051.5,1235.7,2054.25,1247.8),5.9,6.21)
    floor=parcel.difference(podium).difference(hall)
    slab(s,g,'path',floor,.18,.32)
    middle=floor.buffer(-3)
    slab(s,g,'lawn',middle,.32,.54)
    for i,(x,y) in enumerate([(2064,1250),(2072,1257),(2078,1253),(2090,1241),(2101,1239)]):
        if middle.contains(sp.Point(x,y)):
            tree(s,g,x,y,.54,2.25,i)
    for n,p in enumerate(units,1):
        group=ANT+f'/Unit {n}'
        slab(s,group,'glaze',p,.2,99.3)
        facade(s,group,p,19.4,99.24,2.5)
        band=p.buffer(.18,join_style='mitre')
        for j in range(20):
            level=19.4+(99.3-19.4)*j/20
            rim(s,group,band,level,'stone',.26,.32)
            rim(s,group,band,level+.36,'trim',.20,.08)
        rim(s,group,p,99.3,'stone',.18,.82)
        core=p.buffer(-3.55,join_style='mitre')
        slab(s,group,'wall',core,99.3,104.13)
        slab(s,group,'edge',core.buffer(.12),104.13,104.35)
        facade(s,group,core,99.65,103.85,1.7)
        m=e['metrics']['I017'+str(n)]
        m[4:]=['总图轮廓与最高点，屋顶机房尺寸推定','22 层分带，窗格、挑檐和退台为示意']
    additions=[]
    for code,name,p,group,top in [('I0175','安缇雅苑 2层平台',podium,g,19.4),('I0176','安缇雅苑 3层入口大堂',hall,h,23.95)]:
        additions.append(dict(id=code,name=name,type='配套建筑',x=p.centroid.x,y=p.centroid.y,h=top,min_h=0,
            bbox=list(p.bounds),group=group,loops=[list(r.coords)[:-1] for r in [p.exterior,*p.interiors]],
            mode='已获规划许可 · 建成情景',evidence='T207-0068 总平面图',source=PERMIT,
            height_basis='图示标注值，模型局部标高近似',roof='按总图位置和退界估绘',
            exterior='平台与塔楼投影有重叠，幕墙、庭院、绿化示意'))
    return additions


def onebay(s,e):
    podium=shape(e['footprints']['B2763'])
    assert len(podium.interiors)==1
    for low,high,m in [(.8,1.55,'stone'),(1.55,4.65,'glaze'),(4.65,5.04,'stone')]:
        slab(s,POD,m,podium,low,high)
    facade(s,POD,podium,1.6,4.64,5)
    rim(s,POD,podium,5.04,'trim',.21,.34)
    inner=sp.Polygon(podium.interiors[0])
    slab(s,POD,'path',inner,.18,.31)
    for i,p in enumerate(parts(inner.buffer(-3).difference(inner.buffer(-6)))):
        slab(s,POD,'lawn',p,.31,.6)
    for i,(x,y) in enumerate(inner.buffer(-4.5).exterior.segmentize(9).coords):
        if i%2:
            tree(s,POD,x,y,.61,1.8,i)
    towers=sp.union_all([shape(e['footprints'][k]) for k in ('B2937','B2929')])
    garden=sp.box(-853.2,-1189.8,-803,-1128.4).difference(podium.buffer(1)).difference(towers.buffer(1.5))
    assert garden.disjoint(podium) and garden.disjoint(towers)
    slab(s,COURT,'path',garden,.19,.35)
    def ribbon(points,r):
        return sp.LineString(points).buffer(r,quad_segs=6)
    water=ribbon([(-840,-1166),(-836,-1162),(-835,-1155),(-832,-1152)],5.3)
    slab(s,COURT,'edge',water.buffer(.55),.35,.62)
    slab(s,COURT,'deep',water,.62,.66)
    slab(s,COURT,'pool',water.buffer(-.55),.66,.69)
    ring=water.buffer(3.6).difference(water.buffer(.7))
    slab(s,COURT,'deck',ring,.35,.47)
    for i in range(16):
        x=-824.6+i*.76
        s.box(COURT,'Bay2 tile',x,-1160,.36,.62,1.9,.12)
    for j,pts in enumerate([[(-849,-1184),(-839,-1180),(-831,-1181),(-821,-1177)],
                            [(-818,-1171),(-817,-1160),(-820,-1149)],
                            [(-848,-1137),(-838,-1139),(-830,-1134),(-821,-1136)],
                            [(-850,-1150),(-849,-1159),(-851,-1171)]]):
        bed=ribbon(pts,4.2).intersection(garden.buffer(-.85)).difference(water.buffer(4.1))
        slab(s,COURT,'lawn',bed,.35,.72)
        slab(s,COURT,'hedge',bed.buffer(-.84),.72,1.24)
        for i,(x,y) in enumerate(sp.LineString(pts).segmentize(7.8).coords):
            if bed.contains(sp.Point(x,y)):
                tree(s,COURT,x,y,.85,1.95+(i%3)*.51,3*j+i)
    e['metrics']['B2763'][5]='按地图内环留空，南侧庭院水景及复层绿化按景观资料示意'
