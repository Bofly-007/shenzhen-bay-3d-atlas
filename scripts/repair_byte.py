"""Reconstruct the occupied tower, stepped terraces and connected garden podium.
Run on dist/detail_area/edition. No downloaded image enters the scene or report.
"""
import csv
import json
import math
from collections import Counter
from pathlib import Path
import numpy as np
import shapely as sp

from atlas2_audit import MODEL, ROOT, meshes, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb
from build_sites import links
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene

WORK=ROOT/'dist/repair_byte'
SOURCE=ROOT/'dist/detail_area/edition'
REPORT=ROOT/'全景建筑版/七图复核'
TOWER='Landmarks/Lakefront skyline/ByteDance Houhai Center'
POD=TOWER+'/B2612 Garden podium'
EXTERIOR=TOWER+'/Office floors'
COMMON=TOWER+'/Sky terraces'
STREET=TOWER+'/Entrance'
CROWN=TOWER+'/Mechanical roof'
ARCH='https://www.ennead.com/work/bytedance-houhai-center'
CAT='https://www.skyscrapercenter.com/building/bytedance-houhai-center/50530'
MAP='https://www.openstreetmap.org/way/1415189513'
ORTHO='https://www.arcgis.com/home/webmap/viewer.html?center=113.936294,22.51526&level=20&basemap=satellite'
KEYS=('B2094','B2612')
# 32 occupied levels interpreted from the published height anchors. Extra bands
# at the upper rim enclose roof plant and are not counted as occupied floors.
Z=(.22,8.2,12.9,17.5,22.05,26.65,31.22,35.8,40.32,44.84,49.36,
   *np.linspace(53.8,141.9,21),146.3,151.33,157.8)
assert len(Z)==35
HALF=(26.26,21.20)
M='Jinghu / '


class Local(Scene):
    # One rigid transform for every element, including the terraces and podium.
    def __init__(self,polygon):
        super().__init__()
        self.cx,self.cy=polygon.centroid.coords[0]
        a,b=sorted(sorted(polygon.exterior.coords[:-1],key=lambda p:p[1])[:2])
        self.c,self.s=(b[0]-a[0])/math.dist(a,b),(b[1]-a[1])/math.dist(a,b)
        for k,v in {
            'low glass':'638193','dark glass':'314d61','upper glass':'51788f','sky glass':'60899e',
            'entry glass':'385869','shadow':'253949','stainless':'b3c1c3','silver':'e5e8e6',
            'edge':'f0f0e9','soffit':'bec7c5','joint':'596f7b','copper':'a17c55','granite':'c0b9ab',
            'timber':'bd916a','leaf':'64814b','hedge':'486948','lime':'8ea161',
            'garden':'72804f','rail glass':'869fa5','fan':'434f52','roof':'8c918d','canopy':'d6d4c6'
        }.items():
            reflective='glass' in k
            self.mat(M+k,v,.32 if reflective else .13,.27 if reflective else .56)

    def mesh(self,g,m,vertices,faces,normals=None,uv=None):
        assert normals is None
        c,s=self.c,self.s
        pts=[(self.cx+c*x-s*y,self.cy+s*x+c*y,z) for x,y,z in vertices]
        super().mesh(g,M+m,pts,faces,None,uv)

    def board(self,g,m,points):
        self.mesh(g,m,points,[tuple(range(len(points)))])


def ring(s,g,z,a,b,w,d,h,m='silver'):
    """Rectangular frame with clear opening. a, b are outer half spans."""
    s.box(g,m,0,-b+d/2,z,2*a,d,h)
    s.box(g,m,0,b-d/2,z,2*a,d,h)
    for sign in (-1,1):
        s.box(g,m,sign*(a-w/2),0,z,w,2*(b-d),h)


def faces(a,b):
    return [((-a,-b),(a,-b)),((a,-b),(a,b)),((a,b),(-a,b)),((-a,b),(-a,-b))]


def glass(s,g,ax,ay,lo,hi,level):
    base='entry glass' if level==0 else 'dark glass' if 7<=level<=10 else 'low glass' if level<=6 else 'sky glass' if level>=24 else 'upper glass'
    s.box(g,base,0,0,lo,2*ax,2*ay,hi-lo)
    for side,(a,b) in enumerate(faces(ax,ay)):
        length=math.dist(a,b)
        dx,dy=(b[0]-a[0])/length,(b[1]-a[1])/length
        def pt(t,z,r=.065):
            return (a[0]+dx*t+dy*r,a[1]+dy*t-dx*r,z)
        def strip(m,t,u,z,v,r):
            s.board(g,m,[pt(t,z,r),pt(u,z,r),pt(u,v,r),pt(t,v,r)])
        n=round(length/(2.04 if not level else 1.62))
        strip('shadow',0,length,lo,lo+.42,.038)
        strip('dark glass',0,length,hi-.38,hi-.055,.04)
        strip('joint',0,length,lo+.42,lo+.50,.06)
        for j in range(1,n):
            t=length*j/n
            strip('joint',t-.042,t+.042,lo,hi,.087)
            if not level or j%5==0:
                strip('stainless',t-.038,t+.038,lo,hi,.14)
        for t in (.06,length-.06):
            strip('stainless',t-.054,t+.054,lo,hi,.15)
        # The screens are held off the curtain wall on short cantilevers.
        if level>=11 and level<33:
            for j in range(1,n,4):
                t=length*j/n
                s.board(g,'joint',[pt(t-.064,hi-.14,0),pt(t+.064,hi-.14,0),
                                   pt(t+.064,hi-.14,2.27),pt(t-.064,hi-.14,2.27)])


def fins(s,g,z,a,b,depth):
    # Silver edge, shadow reveal and light underside. Keep the middle void.
    ring(s,g,z-.31,a,b,depth,depth,.255)
    ring(s,g,z-.055,a+.025,b+.025,.32,.32,.055,'edge')
    ring(s,g,z-.415,a-.10,b-.10,.38,.38,.105,'soffit')
    for side,(p,q) in enumerate(faces(a,b)):
        count=14 if side%2==0 else 11
        for j in range(1,count):
            f=j/count
            x=p[0]+(q[0]-p[0])*f
            y=p[1]+(q[1]-p[1])*f
            if side%2:
                s.box(g,'joint',x-math.copysign(depth*.51,x),y,z-.052,depth*.92,.028,.014)
            else:
                s.box(g,'joint',x,y-math.copysign(depth*.51,y),z-.052,.028,depth*.92,.014)


def plants(s,g,x,y,z,w,d):
    s.box(g,'timber',x,y,z,w,d,.53)
    s.box(g,'hedge',x,y,z+.53,w-.10,d-.10,.26)
    for j in range(3):
        r=min(w,d)*.29
        cx=x+(j-1)*w*.24;cy=y+(.08 if j==1 else -.06)
        v=[(cx+r*math.cos(i*math.pi/3),cy+r*math.sin(i*math.pi/3),z+.79) for i in range(6)]
        v.append((cx+.07,cy,z+1.14+.11*(j%2)))
        s.mesh(g,'leaf' if j!=1 else 'lime',v,[(i,(i+1)%6,6) for i in range(6)])


def rail(s,g,a,b):
    s.rod(g,'stainless',(*a[:2],a[2]+1.14),(*b[:2],b[2]+1.14),.057,5)
    count=max(1,round(math.dist(a,b)/2.3))
    for j in range(count):
        x,y,z=[v+(w-v)*j/count for v,w in zip(a,b)]
        s.rod(g,'stainless',(x,y,z),(x,y,z+1.14),.037,4)


def terrace(s,g,points,depth):
    # Each run follows one cardinal side of the rotated footprint. Model the
    # continuous folded soffit and the discrete treads above it separately.
    for a,b in zip(points,points[1:]):
        length=math.dist(a[:2],b[:2]);dx=(b[0]-a[0])/length;dy=(b[1]-a[1])/length
        height=b[2]-a[2]
        def p(u,r,h):
            return (a[0]+u*dx-r*dy,a[1]+u*dy+r*dx,a[2]+height*u/length+h)
        s.board(g,'silver',[p(0,0,-.86),p(length,0,-.86),p(length,0,.07),p(0,0,.07)])
        s.board(g,'soffit',[p(0,0,-.86),p(0,depth,-.86),p(length,depth,-.86),p(length,0,-.86)])
        s.board(g,'timber',[p(0,0,0),p(length,0,0),p(length,depth,0),p(0,depth,0)])
        count=max(1,round(abs(height)/.176))
        for j in range(count):
            t,u=length*j/count,length*(j+1)/count
            h=min(0,height/count)
            s.board(g,'timber',[p(t,.11,h+.19),p(u,.11,h+.19-height/count),
                                p(u,depth,h+.19-height/count),p(t,depth,h+.19)])
            if height:
                s.board(g,'copper',[p(t,.11,h+.19),p(t,depth,h+.19),p(t,depth,h+.19-height/count),p(t,.11,h+.19-height/count)])
        rail(s,g,a,b)
        if length>=8:
            for j in range(2,round(length)-1,4):
                x,y,z=p(j,depth-.6,.18)
                plants(s,g,x,y,z,1.5 if dx else 1.02,1.02 if dx else 1.5)


def plaza(s):
    g=STREET
    s.box(g,'granite',0,0,.17,52,41.8,.3)
    for x in (-22.8,22.8):
        for y in (-17,-10,10,17):
            s.box(g,'silver',x,y,.47,.83,.83,7.73)
    for y in (-18.4,18.4):
        for x in (-15,-8,8,15):
            s.box(g,'stainless',x,y,.47,.66,.66,7.73)
    for sign in (-1,1):
        x=sign*21.45
        s.box(g,'soffit',x,0,5.25,7.45,16,.32)
        s.box(g,'edge',x+sign*3.73,0,5.25,.22,16,.48)
        for j in range(-3,4):
            y=j*1.8
            s.box(g,'entry glass',x,y,.47,.25,1.76,4.6)
            s.box(g,'stainless',x+sign*.175,y+.82,.47,.18,.099,4.65)
        for y in (-14,14):
            plants(s,g,x+sign*2.64,y,.47,1.43,5.8)
        for i in range(3):
            s.box(g,'granite',sign*(25.83-.71*i),0,.2,.69,13,.09*(i+1))


def roof(s):
    g=CROWN
    # The roof is recessed behind a glazed perimeter, not a solid upper cube.
    for j in (32,33):
        a,b=23.94,18.88
        lo,hi=Z[j],Z[j+1]
        ring(s,g,lo,a,b,.28,.28,hi-lo,'upper glass')
        for side,(u,v) in enumerate(faces(a,b)):
            n=29 if side%2==0 else 23
            for q in range(n):
                x=u[0]+(v[0]-u[0])*q/n
                y=u[1]+(v[1]-u[1])*q/n
                s.box(g,'joint',x,y,lo,.135,.135,hi-lo)
        fins(s,g,hi,*HALF,2.53)
    s.box(g,'roof',0,0,146.3,47.5,37.2,.57)
    s.box(g,'joint',0,1.8,146.87,32,20,5.36)
    s.box(g,'granite',0,1.8,152.23,32.5,20.5,.29)
    s.box(g,'garden',0,1.8,152.52,26.55,15.8,.13)
    for i in range(7):
        s.box(g,'leaf' if i%2 else 'lime',-10.8+3.6*i,1.8,152.65,2.9,12.45,.11)
    for x in (-19.3,19.3):
        for y in (-11.8,-6.3,-.8,4.7,10.2):
            s.box(g,'soffit',x,y,146.9,4.65,4.52,2.53)
            s.prism(g,'fan',[(x+1.78*math.cos(a*math.pi/9),y+1.78*math.sin(a*math.pi/9)) for a in range(18)],149.43,149.68)
            for k in range(3):
                s.box(g,'stainless',x,y,149.7,3.33,.11,.11,k*60)
    for j in range(6):
        s.box(g,'fan',-13+j*5.1,-12.78,146.89,4.6,4.8,3.1)
        for i in range(6):
            s.box(g,'stainless',-14.82+j*5.1+.73*i,-12.78,150.01,.29,4.65,.15)


def podium(s):
    g=POD
    # B2612 shares the southern boundary. The gallery folds up to the east.
    s.box(g,'granite',0,-25.08,.2,52.65,7.6,.4)
    s.box(g,'entry glass',0,-23.95,.6,51.4,6.85,6.9)
    def upper(x):
        return 8.23+max(0,min(1,(x+19.6)/31.8))*17.52
    for u,v in [(-26.2,-19.6),(-19.6,12.2),(12.2,26.2)]:
        a,b=upper(u),upper(v)
        for y in (-28.25,-17.1):
            s.board(g,'dark glass',[(u,y,7.49),(v,y,7.49),(v,y,b),(u,y,a)])
        for z,m in [(-.91,'soffit'),(.04,'silver')]:
            s.board(g,m,[(u,-28.87,a+z),(v,-28.87,b+z),(v,-17.08,b+z),(u,-17.08,a+z)])
        s.board(g,'edge',[(u,-28.86,a-.91),(v,-28.86,b-.91),(v,-28.86,b+.08),(u,-28.86,a+.08)])
    for x in (-26.18,26.18):
        s.board(g,'upper glass',[(x,-28.22,7.46),(x,-17.05,7.46),(x,-17.05,upper(x)),(x,-28.22,upper(x))])
    for x in np.linspace(-25.8,25.8,37):
        s.box(g,'silver',x,-28.39,7.42,.22,.93,max(.12,upper(x)-8.18))
        s.box(g,'stainless',x,-27.44,.6,.093,.16,6.91)
    for i in range(7):
        s.box(g,'silver',26.18,-27.6+1.6*i,7.5,.51,.21,17.33)
    for j in range(54):
        x=-19.6+(j+.5)*31.8/54
        s.box(g,'granite',x,-24.6,upper(x)-.18,.59,4,.42)
    rail(s,g,(-19.6,-27.8,8.4),(12.2,-27.8,25.89))
    rail(s,g,(12.2,-28.46,25.88),(25.91,-28.46,25.88))
    rail(s,g,(25.91,-28.46,25.88),(25.91,-19.42,25.88))
    s.box(g,'granite',19,-24,25.79,13.6,8.8,.10)
    for x,y in [(14,-26.2),(17.6,-22.1),(21.5,-26.6),(24,-22.4)]:
        plants(s,g,x,y,25.89,2.11,1.24)
    for x,y in [(15,-24.0),(20,-23.9),(23.2,-25)]:
        s.rod(g,'stainless',(x,y,25.89),(x,y,28.12),.068,6)
        q=[(x+1.33*math.cos(i*math.pi/4),y+1.33*math.sin(i*math.pi/4),27.95) for i in range(8)]
        s.mesh(g,'canopy',q+[(x,y,28.43)],[(i,(i+1)%8,8) for i in range(8)])


def build_tower(s):
    plaza(s)
    for i in range(32):
        g=STREET if i==0 else COMMON if 7<=i<=10 else EXTERIOR
        if i==0: a,b=20.59,15.86
        elif i<=6: a,b=23.61,18.62
        elif i<=10: a,b=21.85,16.98
        else: a,b=23.94,18.88
        glass(s,g,a,b,Z[i],Z[i+1],i)
        if i<7 or i>=11:
            fins(s,g,Z[i+1],*HALF,2.72)
    # Recess four levels. A continuous climb links the south, east and north
    # sides of the community floors, with the reverse run on the west face.
    x,y=HALF
    terrace(s,COMMON,[(-x,-y,35.8),(-14,-y,35.8),(-4,-y,40.32),(12,-y,40.32),
                       (x,-y,35.8),(x,-16,35.8),(x,16,49.36),(x,y,49.36),
                       (-11,y,49.36),(-x,y,44.84),(-x,13,44.84),(-x,-16,35.8),(-x,-y,35.8)],4.43)
    terrace(s,COMMON,[(-x,13,44.84),(-x,1,49.36),(-x,-y,49.36),(5,-y,49.36),
                       (17,-y,44.84),(x,-y,44.84),(x,-11,44.84),(x,0,49.36),(x,16,49.36)],4.43)
    for level in (7,11):
        rise=Z[level]
        ring(s,COMMON,rise-.60,x,y,4.72,4.72,.56,'silver')
        ring(s,COMMON,rise,x-.17,y-.17,3.85,3.85,.07,'timber')
    roof(s)
    podium(s)


def replace_podium(doc,blob,p):
    expected={
        'Buildings/Map inventory/Sector -2 -1':50,
        'Buildings/District details/后海与高新区/Roof edges and bays':59,
        'Buildings/Facade and roof survey/-3 -2':24
    }
    counts=Counter()
    change={}
    bound=p.buffer(.36,join_style='mitre')
    for path,mat,primitive in indexed((doc,blob)):
        if path not in expected:
            continue
        key=primitive['indices']
        ix=_array(doc,blob,key).reshape(-1,3)
        xyz=_array(doc,blob,primitive['attributes']['POSITION'])[ix]
        inside=sp.contains_xy(bound,xyz[:,:,0],-xyz[:,:,2])
        drop=inside.all(axis=1)
        assert not (inside.any(axis=1)&~drop).any(),(path,mat)
        if not drop.any():
            continue
        assert xyz[drop,:,1].max()<16.4
        counts[path]+=int(drop.sum())
        change[key]=ix[~drop].tobytes()
    assert counts==expected,counts
    return change


def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,t in enumerate(TABLES):
        path=Path(directory)/t
        with path.open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in KEYS:continue
            r=rows[k]
            row[1],row[5]=r[1],str(r[5])
            if i:
                row[7:10]=e['metrics'][k][3:]
            else:
                row[2]=r[2]
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                row[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows(table)


def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    plans=doc['extras']['footprints']
    change=replace_podium(doc,blob,shape(plans['B2612']))
    assert any(m['name']==TOWER+'/Roof' for m in doc['meshes'])
    s=Local(shape(plans['B2094']))
    build_tower(s)
    file=WORK/'byte.glb'
    stats=s.save(file)
    out,data=combine((doc,blob),read_glb(file),change,replace_paths={TOWER})
    e=out['extras']
    rows={r[0]:r for r in e['cityIndex']}
    assert rows['B2094'][5]==157.8 and rows['B2612'][5]==15
    rows['B2612'][1]='字节跳动后海中心 · 南侧花园裙楼'
    rows['B2612'][2]='附属裙楼'
    rows['B2612'][5]=28.43
    e['metrics']['B2094'][3:]=['CVU 建筑高度 157.8 米，地上 32 层，最高使用层标高 141.9 米',
        '按屋面影像估绘塔冠内侧凹槽、中部绿化及两侧设备带。',
        '按 Ennead 实景复原层间遮阳板、下部退台和折线花园。开间、楼层标高和外梯尺度待核。']
    e['metrics']['B2612'][3:]=['按照片与塔楼相对比例估高，最高点包含露台伞顶',
        '南侧条形裙楼重做斜向外檐、庭院、花池与休息座区。',
        '依据设计方外景及航片估绘，楼层衔接及顶层花园边界待核。']
    for k,path in zip(KEYS,[TOWER,POD]):
        rows[k][11:13]=['项目照片与地图底脚复原','Ennead 项目实景、CVU 建筑档案及屋顶影像']
        e['revisionProjects'][k]=path
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),ARCH,CAT,MAP,ORTHO)
        e['evidenceGrades'][k]='项目资料 · 照片估绘'
    high={}
    for path,v,ix in meshes(out,data):
        if not path.startswith(TOWER+'/'):continue
        points=v[ix.ravel()]
        assert np.isfinite(points).all()
        assert path not in (TOWER+'/Roof',TOWER+'/Envelope',TOWER+'/Facade')
        high[path]=max(high.get(path,0),round(float(points[:,1].max()),3))
    assert abs(high[POD]-rows['B2612'][5])<.01,high
    assert abs(max(high.values())-157.8)<.01,high
    stats.update(dict(highest_m=high,old_podium_triangles=133,old_tower_group=TOWER,
                      source_floor_count=32,highest_occupied_floor_m=141.9))
    (REPORT/'字节几何核查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print('ByteDance',stats,flush=True)
    return out,data


if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:
        (WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    verify(doc,blob,WORK)
