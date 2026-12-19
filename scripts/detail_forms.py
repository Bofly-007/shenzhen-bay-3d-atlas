"""Individual non-rectangular roofs and open stadium derived from plan outlines and aerial views."""
from pathlib import Path
import math, csv
import numpy as np
import shapely as sp
from atlas2_audit import ROOT, MODEL, shape, meshes, write_csv
from build_directory_atlas import read_glb,combine
from build_atlas2 import TABLES
from build_sites import scene, trim, links
from atlas2_sites import slab,rim,parts
from yuehai_streets import flat
from one_bay import panel
from replace_mapped_parts import crop_parts
from future_buildings import photo_url
from detail_observation import REPORT
from math import sin,cos,tau,pi,sqrt
import detail_wings

PREFIX='Buildings/Local forms/'
NOTES={
 'B0539':(16.5,'中空田径场，沿外圈分层看台、分区通道和西侧起伏顶篷。保留既有跑道与球场。'),
 'B1048':(26.5,'圆形放射状棚盖，中央圆顶、径向折面与外圈连续起伏的小拱。'),
 'B0893':(28,'西侧大跨双峰白色张拉顶、东南圆形采光顶，保留东侧已建模的折线高楼。'),
 'B1124':(24,'北部扇形屋面分辐条和后排设备，南部矩形主屋顶、深色平台和横向条带。'),
 'B1331':(13,'沿弧线的多跨纵向屋面、间隔采光带和南侧圆拱端头，具体用途待核。'),
 **detail_wings.NOTES}
IDS=tuple(NOTES)

def wall(s,g,p,h,count,m='blueglass'):
    slab(s,g,'stone',p,.19,h)
    for q in parts(p):
        for ring in [sp.orient_polygons(q).exterior,*sp.orient_polygons(q).interiors]:
            for a,b in zip(ring.coords,ring.coords[1:]):
                l=math.dist(a,b)
                if l<.35:continue
                for j in range(count):
                    panel(s,g,'Bay2 '+m,a,b,.46+j*h/count,h*(j+1)/count-.45,.07)
                n=max(1,round(l/2.2))
                for j in range(n):
                    panel(s,g,'Bay2 edge',a,b,.23,h-.1,.16,j/n,min(1,j/n+.14/l))
    rim(s,g,p,h,'edge',.28,.32)

def grid(s,g,m,fn,w,h):
    v=[fn(i/w,j/h) for j in range(h+1) for i in range(w+1)]
    f=[]
    for j in range(h):
        for i in range(w):
            t=i+j*(w+1)
            f.extend([(t,t+1,t+w+2),(t,t+w+2,t+w+1)])
    s.mesh(g,'Bay2 '+m,v,f)

def rib(s,g,fn,r=.105,n=12,m='edge'):
    for i in range(n):s.rod(g,'Bay2 '+m,fn(i/n),fn((i+1)/n),r,6)

def dome(s,g,x,y,r,z,h):
    def pt(u,v):
        a=u*tau
        return (x+r*cos(a)*cos(v*pi/2),y+r*sin(a)*cos(v*pi/2),z+h*sin(v*pi/2))
    grid(s,g,'clear',pt,48,10)
    for i in range(16):rib(s,g,lambda v:pt(i/16,v),.085,10)
    for v in (0,.32,.62):rib(s,g,lambda u:pt(u,v),.105,48)

def stadium(s,g,p):
    # Distance from the actual inside edge to the outside edge varies along the stands.
    wall(s,g,p,1.14,1,'slate')
    center=sp.Point(-1036,2219)
    inner=sp.Polygon(p.interiors[0])
    samples=540
    rays=[]
    for i in range(samples):
        a=i*tau/samples
        ray=sp.LineString([(center.x,center.y),(center.x+200*cos(a),center.y+200*sin(a))])
        segment=ray.intersection(p)
        if segment.geom_type=='MultiLineString':segment=min(segment.geoms,key=center.distance)
        a,b=segment.coords[0],segment.coords[-1]
        assert inner.distance(sp.Point(a))<.02
        rays.append((np.array(a),np.array(b)))
    for i in range(samples):
        def pt(di,f,z):
            a,b=rays[(i+di)%samples]
            return (*((1-f)*a+f*b),z)
        j=i//18
        for r in range(12):
            start=.068+r*.074
            z=1.5+r*.39
            def band(m,a,b,z0,z1):
                s.mesh(g,'Bay2 '+m,[pt(0,a,z0),pt(0,b,z1),pt(1,b,z1),pt(1,a,z0)],[(0,1,2,3)])
            band('stone',start,start,z-.39,z)
            band('edge' if i%18<2 else 'seats' if j%5 in (0,1,3) else 'redseats',start,start+.074,z,z)
        band('stone',.956,1,5.79,5.79)
        band('trim',1,1,1.12,5.79)
        band('edge',.956,.956,5.79,6.63)
        if not i%6:s.rod(g,'Bay2 edge',pt(0,1,.19),pt(0,1,5.84),.125)
    for j in range(7):
        y=2180+11.2*j
        def pt(u,v):
            x=-1118.2+22.1*u
            return x,y+v*11.2,11.95+1.5*u+3.96*(1-u)**2*sin(v*pi)-1.1*sin(u*pi)
        grid(s,g,'sail',pt,10,8)
        rib(s,g,lambda v:pt(0,v))
        rib(s,g,lambda u:pt(u,.5),.13)
        for v in (0,1):
            s.rod(g,'Bay2 steel',(-1116,y+11.2*v,5.7),pt(0,v),.24,8)
            s.rod(g,'Bay2 edge',(-1116,y+11.2*v,8.2),pt(.54,v),.17,6)
            rib(s,g,lambda u:pt(u,v))
        s.rod(g,'Bay2 edge',pt(0,.5),(-1118.2,y+5.6,16.5),.115,6)

def tent(s,g,p):
    x,y=3049.2,2590.45
    wall(s,g,p.buffer(-1.5),6.3,1,'slate')
    n=16
    for i in range(n):
        def pt(u,v):
            a=(i+v)*tau/n+.1
            fold=sin(v*pi)
            radius=7.45+u*(34.7+.7*fold)
            h=22-13.8*u+5.6*u**3*fold-3.0*sin(u*pi)*fold
            return x+radius*cos(a),y+radius*sin(a),h
        grid(s,g,'sail' if i%2 else 'ivory',pt,18,12)
        grid(s,g,'frost',lambda u,v:(*pt(1,v)[:2],6.28+u*(pt(1,v)[2]-6.28)),2,12)
        rib(s,g,lambda v:pt(1,v),.2,18)
        rib(s,g,lambda u:pt(u,0),.115,18)
        rib(s,g,lambda u:pt(u,.5),.09,18)
        for j in range(5):
            a=pt(1,j/5)
            s.rod(g,'Bay2 steel',(*a[:2],.25),a,.16 if j else .28,7)
    dome(s,g,x,y,7.49,22,4.5)

def hall(s,g,p,other):
    courtyard=p.difference(other.buffer(.04))
    wall(s,g,courtyard,8.4,2)
    cover=[(2678,2288),(2696,2306),(2732,2307),(2749,2309),(2769,2280),(2759,2260),(2720,2251)]
    mid=(2723,2282)
    # Concave sail perimeter with a ridge rising at the two points visible from above.
    def surface(x,y):
        z=max(16.6*math.exp(-math.hypot(x-2736,y-2283)/11),18.4*math.exp(-math.hypot(x-2720,y-2288)/13))
        return x,y,9.6+z
    for a,b in zip(cover,cover[1:]+cover[:1]):
        def pt(u,v):
            ray=1-4*v*(1-v)*.17
            return surface(*(mid[i]+u*ray*(a[i]+(b[i]-a[i])*v-mid[i]) for i in (0,1)))
        grid(s,g,'sail',pt,32,24)
        rib(s,g,lambda v:pt(1,v),.18,24)
        rib(s,g,lambda u:pt(u,0),.105,24)
        s.rod(g,'Bay2 edge',(*a,8.41),pt(1,0),.27)
    for x,y in ((2720,2288),(2736,2283)):
        s.rod(g,'Bay2 steel',(x,y,8.41),(x,y,surface(x,y)[2]),.6,12)
    dome(s,g,2776.1,2252.5,9.6,8.42,5.7)
    slab(s,g,'pool',sp.Point(2740,2250).buffer(3.5),8.41,8.47)

def fan(s,g,p):
    wall(s,g,p,10.6,2,'slate')
    # The fan spans between the rectangular entrance and the polygonal north edge.
    def pt(u,v):
        a=(v-.5)*1.59
        x=3871.4+(v-.5)*(41+44*u)
        y=1638+u*(43-15*(a/.795)**2)
        return x,y,14.6+7.4*u-1.3*sin(pi*u)+1.55*u*abs(2*((v*8)%1)-1)
    for i in range(8):
        grid(s,g,'zinc',lambda u,v:pt(u,(i+v)/8),10,6)
        rib(s,g,lambda u:pt(u,i/8),.19)
        for j in range(1,5):rib(s,g,lambda u:pt(u,(i+j/5)/8),.063,9,'trim')
        x,y,z=pt(1,(i+.5)/8)
        s.box(g,'Bay2 slate',x,y+2,10.6,8.8,8,12.25,-(i-3.5)*7)
        s.box(g,'Bay2 steel',x,y+2,22.85,7.5,6.9,1.15,-(i-3.5)*7)
        s.rod(g,'Bay2 edge',(x,y,10.6),(x,y,z),.32)
    for v in (0,1):
        grid(s,g,'clear',lambda u,t:(*pt(u,v)[:2],10.6+t*(pt(u,v)[2]-10.6)),16,2)
    for u in (0,1):
        grid(s,g,'slate',lambda v,t:(*pt(u,v)[:2],10.6+t*(pt(u,v)[2]-10.6)),32,2)
    s.box(g,'Bay2 zinc',3875.4,1609,10.6,29.4,22,5.2)
    s.box(g,'Bay2 slate',3875.4,1586,10.6,29.3,22,2.4)
    for y in (1584,1593,1622):
        s.box(g,'Bay2 edge',3875.4,y,13,29.3,1.9,.5)

def vault(s,g,p):
    wall(s,g,p,6.4,1,'slate')
    # Four curved strips terminate in separate rounded fronts on the south.
    for i,(x,y,w) in enumerate([(4999,1854,6.5),(5011,1845,7),(5025,1836,8),(5047,1843,7)]):
        def pt(u,v):
            angle=v*pi
            xx=x+72*u-27*u*u-i*7*u+w*cos(angle)-3.8*u**2
            yy=y+(46+10*i)*u
            return xx,yy,6.4+6.6*sin(angle)
        grid(s,g,'zinc' if i!=2 else 'slate',pt,22,18)
        for v in (.26,.74):
            grid(s,g,'frost',lambda u,t:(*pt(u,v+.046*t)[:2],pt(u,v+.046*t)[2]+.075),22,2)
        for u in np.linspace(0,1,18):rib(s,g,lambda v:pt(u,v),.078,16)
        for u in (0,1):
            grid(s,g,'clear',lambda v,t:(*pt(u,v)[:2],6.4+t*(pt(u,v)[2]-6.4)),16,2)

def apply(doc,blob):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    shell=dict(doc,meshes=[m for m in doc['meshes'] if not m['name'].endswith('/Roof edges and bays')])
    changes=crop_parts(shell,blob,IDS)
    trim((doc,blob),plans,rows,changes,IDS)
    s=scene()
    for name,col in [('zinc','718697'),('seats','536983'),('redseats','bc6757')]:s.mat('Bay2 '+name,col,.09,.7)
    for k in IDS:
        g=PREFIX+k
        if k=='B0893':hall(s,g,plans[k],plans['B1986'])
        elif k in detail_wings.NOTES:detail_wings.draw(s,g,k,plans[k])
        else:{'B0539':stadium,'B1048':tent,'B1124':fan,'B1331':vault}[k](s,g,plans[k])
    tile=ROOT/'dist/detail_area/forms.glb'
    print('Forms',s.save(tile),flush=True)
    new=read_glb(tile)
    top={}
    for path,v,f in meshes(*new):
        k=path.split('/')[-1]
        top[k]=max(top.get(k,0.),float(v[f.ravel(),1].max()))
    result=[]
    for k,(height,note) in NOTES.items():
        r=rows[k]
        source=photo_url(r)
        assert abs(top[k]-height)<.38,(k,top[k],height)
        result.append([k,r[1],r[5],height,round(top[k],2),note,source])
        r[5]=height
        r[11:13]=['按场馆及屋面轮廓估绘',note]
        e['metrics'][k][3:]=['原值5米，按航片可辨形体估绘顶部，未实测',note,'高度、层数、支承位置与细部待核。']
        e['revisionProjects'][k]=PREFIX+k
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),source)
        e['evidenceGrades'][k]='影像判读 · 形体估绘'
    write_csv(REPORT/'异形屋盖逐项复核.csv','编号 名称 原标高m 采用估高m 模型最高点m 判读与建模 参考影像',result)
    return combine((doc,blob),new,changes,replace_paths=set())

def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as f:tab=list(csv.reader(f))
        for line in tab[1:]:
            k=line[0]
            if k not in NOTES:continue
            r=rows[k]
            line[5]=str(r[5])
            if i:line[7:10]=e['metrics'][k][3:]
            else:
                line[11:13]=r[11:13]
                line[13]=links(line[13],e['revisionSources'][k])
                line[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(tab)
