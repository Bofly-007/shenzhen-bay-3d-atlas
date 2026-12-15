"""East lake roofs from the paired course orthophotos.

Centres, footprint directions and roof families follow the imagery. The
articulation of each wing, heights, terrace and yard limits are estimates.
The through drive already exists in the district road layer.
"""
import math
import shapely as sp
from shapely.geometry import Point, Polygon, box, LineString
from shapely.affinity import rotate, translate
from shapely.ops import nearest_points
from atlas2_sites import slab,parts
from one_bay import panel
from yuehai_streets import flat,surface

REGION=(1140,762,1340,1524)
# east, north, width, depth, heading, tile colour, ridge height
ROOFS=[
 (1239,1457,18,16, 35,0, 9.5),
 (1254,1435,19,18, 34,0,10.1),
 (1262,1410,18,17, 26,0, 9.6),
 (1273,1386,19,17, 20,0, 9.4),
 (1282,1361,21,20,  8,1,10.9),
 (1283,1334,20,17,  5,1,10.2),
 (1281,1308,20,18,  2,0,10.1),
 (1280,1282,17,17,  0,1, 9.6),
 (1275,1256,18,16,  4,0, 9.2),
 (1271,1230,20,18, -2,0,10.4),
 (1266,1205,19,17, -5,1, 9.8),
 (1267,1178,20,18, -5,0,10.2),
 (1268,1150,18,18, -3,0, 9.5),
 (1266,1127,18,16,-17,0, 9.4),
 (1244,1082,15,13,-27,0, 8.9),
 (1238,1060,22,16,-10,2, 8.7),
 (1235,1037,19,18,  1,1,10.4),
 (1239,1018,18,14, 12,0, 9.3),
 (1242, 997,19,15, -3,1, 9.7),
 (1240, 973,20,16,-14,0, 9.8),
 (1230, 949,22,16,-17,1,10.1),
 (1222, 927,20,16,-16,1, 9.9),
 (1219, 910,18,13,-12,1, 9.5),
 (1219, 887,16,13, -5,0, 8.9),
 (1219, 864,18,15, 13,0, 9.4),
 (1228, 840,21,17, 27,1,10.1),
 (1239, 820,16,13, 31,0, 9.0),
 (1260, 811,18,11,-19,1, 8.7),
 (1255, 797,16, 7,-19,1, 7.4),
 # East side of the common drive
 (1289,1053,17,16,  2,0, 9.5),
 (1285,1023,15,16, -4,0, 9.6),
 (1284, 996,17,17, -1,0,10.2),
 (1284, 968,17,20,  0,0,10.0),
 (1282, 941,18,21, -3,0,10.6),
 (1278, 915,20,19, -4,0,10.3),
 (1275, 882,19,17, -8,0, 9.8),
 (1277, 853,16,17, -4,1, 9.3),
 (1218,1474,18,17, 37,0, 9.5),
 (1195,1488,19,16, 39,0, 9.3)
]
MATERIALS=dict(shWalnut='765043',shRed='c77950',shSlate='798386',
               shRidge='e8c191',shDusk='56473f',shIvory='f0e7d7',
               shStucco='e5d2b6',shWood='91664e',shFrame='978267',
               shGlass='587d84',shBlue='699b9b',shDrive='b6b5a8',
               shBorder='e5dcc9',shYard='a4b982',shPrivet='61865d',
               shSand='d6c19f',shPool='4ca9af')


def volumes(row,i):
    w,h=row[2:4]
    def wing(a,b,c,d):
        return box(a*w,b*h,c*w,d*h)
    if i%4==0:
        return [wing(-.5,-.36,.5,.3),wing(-.5,.3,-.06,.5),wing(.03,-.5,.43,-.36)]
    if i%4==1:
        return [wing(-.5,-.5,.13,.5),wing(.13,-.5,.50,.08),wing(.13,.19,.4,.45)]
    if i%4==2:
        return [wing(-.5,-.5,.5,.19),wing(-.42,.19,.12,.5),wing(.18,.19,.5,.4)]
    return [wing(-.5,-.47,.15,.5),wing(.15,-.38,.5,.42)]


def layout(row,i):
    x,y,w,h,t,_,_=row
    def place(q):
        return translate(rotate(q,t,(0,0)),x,y)
    blocks=volumes(row,i)
    return place(sp.union_all(blocks)),[place(q) for q in blocks]


def hip(s,g,p,edge,top,tile):
    # Use the actual quadrilateral even on the irregular mapped building.
    poly=sp.orient_polygons(p)
    a,b,c,d=poly.exterior.coords[:-1]
    if math.dist(a,b)<math.dist(a,d):a,b,c,d=b,c,d,a
    u,v=[((x[0]+y[0])/2,(x[1]+y[1])/2) for x,y in ((a,d),(b,c))]
    inset=min(.42,.415*math.dist(a,d)/math.dist(a,b))
    def ridge(pt,other):
        return tuple(pt[j]+inset*(other[j]-pt[j]) for j in (0,1))
    l,r=ridge(u,v),ridge(v,u)
    vertices=[(*k,edge) for k in (a,b,c,d)]+[(*k,top-.072) for k in (l,r)]
    s.mesh(g,'Bay2 '+tile,vertices,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)])
    for i,j in [(0,4),(1,5),(2,5),(3,4),(4,5)]:
        s.rod(g,'Bay2 '+('shRidge' if tile=='shRed' else 'shDusk'),vertices[i],vertices[j],.072,8 if (i,j)==(4,5) else 6)


def house(s,g,p,blocks,h,tile,i):
    eave=h-min(2.84,h*.273)
    slab(s,g,('shStucco','shIvory','shBorder')[i%3],p,.2,eave-.24)
    slab(s,g,'shFrame',p.buffer(.13,join_style='mitre'),eave-.24,eave-.11)
    slab(s,g,'shDusk',p.buffer(.28,join_style='mitre'),eave-.11,eave)
    for j,block in enumerate(blocks):
        cap=h if not j else eave+(h-eave)*(.76 if j==1 else .57)
        hip(s,g,block,eave,cap,tile)
    count=1 if h<6 else 2
    floor=(eave-.8)/count
    for ring in parts(p):
        for a,b in zip(ring.exterior.coords,ring.exterior.coords[1:]):
            side=math.dist(a,b)
            if side<1.45:continue
            bays=max(1,round(side/3.9))
            panel(s,g,'Bay2 shFrame',a,b,.43,.73,.04)
            for j in range(count):
                z=.73+floor*j
                if j:panel(s,g,'Bay2 shBorder',a,b,z-.13,z+.09,.19)
                for m in range(bays):
                    l=(m+.14)/bays
                    r=(m+.86)/bays
                    bottom=z+floor*.18
                    top=z+floor*.83
                    door=not j and side>9 and m==bays//2
                    if door:bottom=.74
                    panel(s,g,'Bay2 shWood',a,b,bottom-.04,top+.11,.052,l,r)
                    panel(s,g,'Bay2 '+('shGlass' if (i+m)%3 else 'shBlue'),
                          a,b,bottom+.07,top-.04,.072,l+.084/side,r-.084/side)
                    mid=(l+r)/2
                    panel(s,g,'Bay2 shIvory',a,b,bottom,top,.1,mid-.052/side,mid+.052/side)
                    if j and side>6:
                        panel(s,g,'Bay2 shSand',a,b,bottom-.16,bottom+.02,.31,l,r)
                        panel(s,g,'Bay2 shFrame',a,b,bottom+.32,bottom+.4,.30,l,r)
                        for t in [l,mid,r]:
                            panel(s,g,'Bay2 shFrame',a,b,bottom,bottom+.36,.295,t-.03/side,t+.03/side)


def courts(s,d,plans,entries):
    g='Landscape/Shahe lakeside courts'
    road=surface(d,'road',REGION)
    reserved=sp.union_all([road,*[surface(d,k,REGION) for k in ('path','viaduct','pond')]])
    others=sp.union_all([p for k,p in plans.items() if k!='B0625' and not k.startswith('SH')
                         and p.intersects(box(*REGION))])
    homes=sp.union_all([e[2] for e in entries])
    assert homes.intersection(reserved.union(others)).area<.001
    main=next(p for p in parts(road) if p.distance(Point(1266,836))<1)
    # A narrow apron completes the shared drive to the last roof at the south.
    tail=LineString([(1266,836),(1272,828),(1277,815),(1272,802)])
    connectors=[tail.buffer(2.5),Point(1271,806).buffer(4.4)]
    yards=[]
    for k,name,p,h,mesh in entries:
        centre=p.centroid
        edge=nearest_points(centre,main.union(tail))[1]
        connectors.append(LineString([centre,edge]).buffer(1.8,quad_segs=2))
        yards.append(p.buffer(4.1,join_style='mitre',mitre_limit=1.6))
    exclusion=reserved.union(others.buffer(.62)).union(homes)
    plot=sp.union_all(yards).difference(exclusion)
    drive=sp.union_all(connectors).difference(exclusion)
    ground=plot.union(drive)
    flat(s,g,'shYard',plot,.595)
    flat(s,g,'shBorder',drive,.773)
    flat(s,g,'shDrive',drive.buffer(-.23,quad_segs=2),.83)
    patio=homes.buffer(1.53,join_style='mitre',mitre_limit=1.4).intersection(plot).difference(drive)
    flat(s,g,'shSand',patio,.705)
    edges=plot.difference(plot.buffer(-.7,quad_segs=2))
    hedge=edges.difference(drive.buffer(.8)).difference(patio.buffer(.43)).difference(homes.buffer(1.95))
    slab(s,g,'shPrivet',hedge,.59,1.38)
    pool=sp.union_all([rotate(box(x-w/2,y-h/2,x+w/2,y+h/2),a,(x,y))
                       for x,y,w,h,a in [(1280,1295,11,2.9,2),(1258,863,6,3,5)]])
    pool=pool.difference(exclusion).difference(drive).difference(hedge)
    flat(s,g,'shPool',pool,.856)
    ground=ground.union(pool)
    assert ground.intersection(reserved).area<.001
    return ground,dict(homes=len(entries),new=len(entries)-1,house_m2=round(homes.area),
                       courts_m2=round(ground.area),drive_m2=round(drive.area),
                       overlap_m2=round(sum(e[2].area for e in entries)-homes.area,3),
                       road_pond_path_conflict_m2=round(ground.union(homes).intersection(reserved).area,3))


def build(s,d,plans):
    for mat,col in MATERIALS.items():s.mat('Bay2 '+mat,col,.08,.49)
    entries=[]
    for i in range(len(ROOFS)+1):
        if i<len(ROOFS):
            row=ROOFS[i]
            k='SH%03d'%(i+1)
            p,blocks=layout(row,i)
            label='沙河东岸低层建筑 %02d'%(i+1)
            material=('shWalnut','shRed','shSlate')[row[5]]
            h=row[6]
        else:
            k='B0625'
            p=plans[k]
            h=5
            blocks=[p]
            material='shRed'
            label='沙河东岸临水建筑 B0625'
        g='Buildings/Shahe course/'+k
        assert p.is_valid and p.geom_type=='Polygon' and not p.interiors
        house(s,g,p,blocks,h,material,i)
        assert abs(max(max(b.p[1::3]) for b in s.groups[g].values())-h)<.0001
        entries.append((k,label,p,h,g))
    ground,stats=courts(s,d,plans,entries)
    assert abs(stats['overlap_m2'])<.001
    return entries,ground,stats
