"""Overhead interpretation of the technology park and the eastern neighbourhoods.
Tile IDs and roof annotations are deliberately independent of rendering order.
"""
import csv,math,json
from pathlib import Path
import numpy as np
import shapely as sp
from shapely.affinity import rotate,scale
from atlas2_audit import ROOT,MODEL,shape,meshes,write_csv
from build_sites import scene,links
from build_atlas2 import TABLES
from atlas2_sites import parts,slab,rim
from one_bay import panel
from yuehai_streets import flat
from city_detail import indexed
from build_directory_atlas import read_glb,combine
from replace_mapped_parts import _array,crop_parts
from future_buildings import photo_url
from bay_blocks import rect
WORK=ROOT/'dist/repair'
REPORT=ROOT/'全景建筑版/七图复核'
PREFIX='Buildings/Roof interpretation/'
# Same location, same camera. Retain existing estimates when the evidence
# discriminates a shape but does not justify a new height.
RETAIN=[500,501,503,515,518,519,526,532,644,647,650,663,667,1551,1552]
REVIEW=[
 ('软件园北侧','办公','与软件园和南侧产业园的屋面相对位移、GBA及院落比例比对',
 {535:17,537:24,538:24,670:21,676:31}),
 ('侨城西组团','住宅','对照同街坊21米多层住宅及两栋84米住宅，保留住宅间隙',
 {877:16,879:17,882:20,883:31,884:63,887:24,889:22,890:17,891:19,892:18,1035:19,1036:21,1037:21,1038:21}),
 ('生态广场及华侨城','办公','按连廊和多翼形态分区，设备以可见屋顶分区估绘，阴影处待核',
 {1033:52,1034:39,1039:9,1040:23,1041:42,1147:63,1149:16,1150:22,1152:10}),
 ('侨城校园与居住区','住宅','按相邻教学楼、条形住宅高度与屋面影像估绘，保留内院',
 {1155:21,1157:18,1159:14,1227:19,1228:19,1229:16,1239:18,1246:21,1250:20,1251:20,1256:20,1257:20}),
 ('华侨城创意文化园','园区','对照同组团18至25米旧厂房和沿街高楼，保留跨院和开口',
 {1230:81,1231:56,1233:62,1240:13,1241:18,1242:17,1245:18,1252:22,1264:25,1266:23,1268:19,1269:17,1270:14,1271:24,1273:22,1274:17,1275:18,1276:18,1277:18,1278:20,1279:15,1280:24,1281:18,1282:13,1377:15}),
 ('侨城东路与博林贡院','住宅','沿高层塔楼屋面向东北偏移的距离与邻近99米住宅比对，分开处理低层裙楼',
 {1349:79,1350:73,1353:17,1354:12,1355:16,1356:17,1357:21,1359:19,1360:19,1361:20,1363:19,1367:19,1369:19,1371:19,1373:19,1374:19,1375:19,1382:25}),
 ('东部校园','校园','依据运动场、篮球场及围合教学区，与邻近多层学校对照；北部三座高楼与低楼分开',
 {1339:15,1340:18,1342:18,1343:22,1344:29,1345:19,1346:18,1347:21,1351:20,1362:17,1364:13,1365:18,1370:17,1372:16,1376:49,1378:53,1379:56,1380:19,1381:12,1385:13}),
 ('东部沿街办公楼','办公','参考轮廓匹配估高、屋顶相对位移及附近高层的阴影，楼顶标高待核',
 {1334:108,1335:60,1336:69})]
TARGETS={f'B{i:04d}':(district,kind,note,h) for district,kind,note,items in REVIEW for i,h in items.items()}
TARGETS.update({f'B{i:04d}':('科技园南区','办公','原标高保留，依据可辨屋顶边界、天井及相邻街道方向重做',None) for i in RETAIN})

def remove(doc,b,ps,rows):
    old={doc['extras']['revisionProjects'][k] for k in TARGETS if k in doc['extras']['revisionProjects']}
    keys=[k for k in TARGETS if k not in doc['extras']['revisionProjects']]
    shell=dict(doc,meshes=[m for m in doc['meshes'] if not any(m['name'].endswith(tag) for tag in ['/Roof edges and bays','/Survey'])])
    print('Separate',len(keys),old,flush=True)
    changes=crop_parts(shell,b,keys)
    poly=sp.union_all([ps[k].buffer(.29,quad_segs=2) for k in keys])
    sp.prepare(poly)
    for path,mat,p in indexed((doc,b)):
        if not (path.endswith(('/Survey','/Roof edges and bays')) or path.startswith('Buildings/Facade and roof survey/')):continue
        key=p['indices']
        f=_array(doc,b,key).reshape(-1,3)
        q=_array(doc,b,p['attributes']['POSITION'])[f]
        selected=sp.contains_xy(poly,q[:,:,0],-q[:,:,2]).all(axis=1)
        if not selected.any():continue
        assert key not in changes
        changes[key]=f[~selected].tobytes()
    return changes,old

def walls(s,g,p,z,h,kind):
    home=kind=='住宅'
    office=kind=='办公'
    slab(s,g,'stone' if home else 'haze' if office else 'wall',p,z,h)
    for q in parts(sp.orient_polygons(p)):
        for ring in [q.exterior,*q.interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                length=math.dist(a,b)
                if length<.65:continue
                floors=max(1,round((h-z)/(3.16 if home else 4 if office else 3.7)))
                pitch=(h-z)/floors
                n=max(1,round(length/(3.55 if home else 2.2 if office else 3.8)))
                for i in range(floors):
                    y=z+i*pitch
                    panel(s,g,'Bay2 '+('window' if home else 'clear' if office else 'baywindow'),a,b,y+pitch*(.26 if home else .16),y+.88*pitch,.06,.028,.972)
                    if length>=4:panel(s,g,'Bay2 '+('balcony' if home else 'edge'),a,b,y+.04*pitch,y+.14*pitch,.29 if home else .18,.012,.988)
                if length>2:
                    for j in range(1,n):
                        u=j/n
                        d=(.44 if home and j%3==0 else .17 if home else .10)/length
                        panel(s,g,'Bay2 '+('stone' if home else 'trim'),a,b,z+.12,h-.04,.18,u-d,u+d)
    rim(s,g,p,h,'edge',.34,.65)

def band(s,g,p,h,tone):
    q=p.buffer(-.85,join_style='mitre')
    if q.is_empty:return
    flat(s,g,tone,q,h+.046)
    gravel=q.difference(q.buffer(-.68,join_style='mitre'))
    flat(s,g,'granite',gravel,h+.075)

def machine(s,g,p,x,y,w,d,a,z,rise,mode):
    q=rect(x,y,w,d,a).intersection(p.buffer(-.64))
    if q.area<2:return
    slab(s,g,'steel' if mode!='glass' else 'blueglass',q,z,z+rise-.19)
    flat(s,g,'edge',q,z+rise)
    flat(s,g,'clear' if mode=='glass' else 'slate',q.buffer(-.25),z+rise+.014)
    r=math.radians(a)
    if mode=='vents':
        n=max(1,round(w/min(4.5,d*.95)))
        for j in range(n):
            off=w*((j+.5)/n-.5)
            v=sp.Point(x+off*math.cos(r),y+off*math.sin(r)).buffer(min(w/n,d)*.33,quad_segs=5)
            if q.contains(v):
                flat(s,g,'trim',v,z+rise+.06)
                flat(s,g,'reveal',v.buffer(-.16),z+rise+.09)
    else:
        for j in np.arange(-w*.5+.8,w*.5,2.1 if mode=='glass' else .82):
            line=rect(x+j*math.cos(r),y+j*math.sin(r),.105,d,a)
            flat(s,g,'edge',line.intersection(q),z+rise+.036)

# Local coordinates from the registered aerial roof plans, offset back to the
# mapped street elevations. No transfer of the raster into the texture atlas.
UNITS={
500:[(-796,1657,49,11,20,'louvre'),(-784,1622,31,6,20,'vents'),(-807,1632,24,7,110,'vents')],
501:[(-833,1741,30,8,21,'vents'),(-827,1714,29,7,21,'louvre'),(-851,1732,14,5,110,'vents')],
503:[(-718,1771,22,11,20,'vents'),(-735,1744,25,7,20,'louvre')],
515:[(-868,1859,38,8,21,'glass'),(-821,1908,41,8,21,'vents'),(-792,1887,18,7,111,'louvre')],
518:[(-665,1904,21,8,90,'glass')],
519:[(-729,1933,29,6,0,'vents'),(-725,1901,24,9,89,'louvre')],
526:[(-731,1990,20,8,0,'vents'),(-704,1991,23,6,0,'louvre')],
532:[(-716,2043,35,7,0,'vents'),(-687,2043,13,7,0,'louvre')],
644:[(-627,1607,37,7,1,'louvre'),(-596,1630,26,7,91,'vents')],
647:[(-651,1692,33,7,90,'vents'),(-614,1716,48,7,0,'louvre')],
650:[(-639,1769,27,7,0,'vents'),(-604,1769,16,8,0,'louvre')],
663:[(-596,1989,22,7,1,'vents'),(-610,2012,16,5,91,'louvre')],
667:[(-627,2040,12,8,0,'vents'),(-602,2041,22,9,0,'louvre')],
676:[(-614,2202,36,8,0,'louvre'),(-601,2145,31,7,90,'vents')],
1551:[(-905,1938,29,7,21,'louvre'),(-930,1949,17,5,111,'vents')],
1552:[(-895,1986,25,7,111,'louvre'),(-918,2008,22,7,21,'vents')]}
RIDGE={887,889,891,892,1227,1228,1271,1275,1343,1351,1368,1375}
def roof(s,g,p,h,i,kind):
    if i in UNITS:
        for x,y,w,d,a,m in UNITS[i]:machine(s,g,p,x,y,w,d,a,h,1.76,m)
        return
    for q in parts(p.buffer(-1.3,join_style='mitre')):
        if q.area<45:continue
        a,b=max(zip(q.exterior.coords,q.exterior.coords[1:]),key=lambda e:math.dist(*e))
        angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        centre=q.centroid
        u,v,U,V=rotate(q,-angle,centre).bounds
        if i in RIDGE:
            # Hip roof planes follow the outline, including setbacks.
            for j in range(7):
                section=q.buffer(-j*.86,join_style='mitre')
                ring=section.difference(q.buffer(-(j+1)*.86,join_style='mitre'))
                for face in sp.get_parts(sp.constrained_delaunay_triangles(ring)):
                    s.mesh(g,'Bay2 clayroof',[(x,y,h+.18+.26*sp.Point(x,y).distance(q.boundary)) for x,y in list(face.exterior.coords)[:3]],[(0,1,2)])
            flat(s,g,'clayroof',q.buffer(-6.02,join_style='mitre'),h+1.744)
        elif i in (1036,1037,1038,1034):
            for tri in sp.get_parts(sp.constrained_delaunay_triangles(q)):
                xy=list(tri.exterior.coords)[:3]
                s.mesh(g,'Bay2 terracotta',[(x,y,h+.2+max(0,2.2-math.dist((x,y),centre.coords[0])*.18)) for x,y in xy],[(0,1,2)])
        elif kind in ('园区','校园'):
            rot=rotate(q,-angle,centre)
            for j in np.arange(v+3,V-2,5.8):
                stripe=rotate(sp.box(u+2,j,U-2,j+.55),angle,centre).intersection(q)
                flat(s,g,'haze',stripe,h+.11)
            if i in (1157,1266,1281,1381,1385):
                machine(s,g,p,centre.x,centre.y,(U-u)*.71,3.25,angle,h,1.12,'glass')
        else:
            # A recessed roof perimeter avoids implying a particular installation.
            flat(s,g,'trim',q.difference(q.buffer(-.54)),h+.12)

def draw(s,k,p,h,kind):
    i=int(k[1:]);g=PREFIX+k
    p=sp.orient_polygons(p)
    deck=h-2.2 if i in RIDGE else h-1.92 if i in UNITS else h-.78
    if i==1033:
        walls(s,g,p,.23,8.5,'办公')
        for x,y,X,Y,t in [(3200,2244,3320,2348,52),(3210,2138,3250,2188,33),(3262,2100,3373,2162,14)]:
            q=p.intersection(sp.box(x,y,X,Y)).buffer(-1.3)
            walls(s,g,q,8.5,t-.67,'住宅' if t>30 else '办公')
            band(s,g,q,t-.67,'haze')
        for x in range(3272,3347,16):
            for y in range(2111,2162,16):
                q=rect(x,y,15.6,15.6,0)
                if not p.contains(q):continue
                v=[(a,b,14.1) for a,b in list(q.exterior.coords)[:4]]+[(x,y,16.51)]
                s.mesh(g,'Bay2 edge',v,[(j,(j+1)%4,4) for j in range(4)])
        return
    if i in (515,500,2312):
        if i==515:void=rect(-844,1876,73,22,21)
        else:void=rect(-781,1637,30,26,20)
        void=void.intersection(p.buffer(-8))
        walls(s,g,p,.22,5.17,kind)
        flat(s,g,'deck',void,5.29)
        p=p.difference(void)
        walls(s,g,p,5.15,deck,kind)
    else:walls(s,g,p,.2,deck,kind)
    band(s,g,p,deck,'tan' if i in (1271,1275,1551,1552,1155) else 'zinc' if i in (500,501,526,532,663,667,1147) else 'haze')
    roof(s,g,p,deck,i,kind)
    if i==676:
        x,y=-633,2169
        top=sp.Point(x,y).buffer(10,quad_segs=14).intersection(p)
        slab(s,g,'clear',top,deck,deck+1.85)
        for a in range(0,180,12):flat(s,g,'edge',rect(x,y,20,.17,a).intersection(top),deck+1.87)
    if i in (501,650,518):
        for x,y in {501:[(-844,1743),(-838,1745)],650:[(-619,1767),(-612,1767)],518:[(-662,1916)]}[i]:
            circle=sp.Point(x,y).buffer(2.82,quad_segs=7).intersection(p)
            slab(s,g,'steel',circle,deck+.02,deck+1.1)
            flat(s,g,'reveal',circle.buffer(-.3),deck+1.16)
    if i==650:
        flat(s,g,'pool',rect(-596,1771,7,16,1).intersection(p),deck+.17)

def apply(doc,blob):
    e=doc['extras'];rs={r[0]:r for r in e['cityIndex']}
    ps={k:shape(e['footprints'][k]) for k in TARGETS}
    changes,old=remove(doc,blob,ps,rs)
    s=scene()
    for name,col in [('window','69818b'),('balcony','d6c9ad'),('clayroof','aa644a'),('tan','b09d85'),('zinc','8898a3')]:s.mat('Bay2 '+name,col,.11,.68)
    for k,(_,kind,_,h) in TARGETS.items():draw(s,k,ps[k],h or rs[k][5],kind)
    f=WORK/'blocks.glb'
    print('blocks',s.save(f),flush=True)
    tile=read_glb(f)
    tops={}
    for path,v,t in meshes(*tile):
        k=path.split('/')[-1]
        tops[k]=max(tops.get(k,0),float(v[t.ravel(),1].max()))
    checks=[]
    for k,(district,kind,note,h) in TARGETS.items():
        r=rs[k]
        if h is not None:assert r[5]==5,(k,r)
        src=photo_url(r)
        checks.append([k,district,r[5],h or r[5],round(tops[k],2),note,src])
        if h is not None:
            r[5]=h
            e['metrics'][k][3]='原底图5米，参照同街区影像、邻栋或轮廓匹配高度估绘，未实测'
        e['metrics'][k][4:]=[note,'开间、层数、屋顶构造及设备位置估绘，待核实。']
        r[11:13]=['街区逐项影像判读',note]
        e['revisionProjects'][k]=PREFIX+k
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),src)
        e['evidenceGrades'][k]='街区航片 · 外形估绘'
    write_csv(REPORT/'科技园和华侨城逐项核对.csv','编号 街区 原高度m 采用标高m 导出最高点m 依据 影像',checks)
    return combine((doc,blob),tile,changes,replace_paths=old)

def update_tables(doc,directory):
    sync_tables(doc,directory,TARGETS)

def sync_tables(doc,directory,keys):
    e=doc['extras'];rs={r[0]:r for r in e['cityIndex']}
    for i,filename in enumerate(TABLES):
        path=directory/filename
        with path.open(encoding='utf-8-sig',newline='')as f:rows=list(csv.reader(f))
        for row in rows[1:]:
            k=row[0]
            if k not in keys:continue
            r=rs[k]
            row[1]=r[1];row[5]=r[5]
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                if k in e['revisionProjects']:row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(rows)
if __name__=='__main__':apply(*read_glb(ROOT/'dist/detail_area/edition'/MODEL))
