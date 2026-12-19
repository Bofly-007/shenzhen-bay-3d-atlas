"""Photo check of the Shenzhen Software Base and skyline from the operator's project gallery."""
from array import array
import math,csv,json
from collections import Counter
from pathlib import Path
import shapely as sp
from shapely.geometry import Polygon,LineString,Point,box
import numpy as np
from PIL import Image, ImageDraw,ImageFont
from atlas2_audit import ROOT,MODEL,write_csv,shape
from build_directory_atlas import read_glb,write_glb,combine
from build_atlas2 import TABLES,verify
from build_sites import links
from scene import Scene
from frames_park import (PREFIX,SCOPE,LOW,TENCENT,MATS,ring_edges,panel,blade,point_line,
                         inset,slab,rim,flat,rect,source,parts,lobby,nodepath)
from replace_mapped_parts import _array
from city_detail import indexed

SOURCE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/park'
OUT=ROOT/'全景建筑版/实景核对'
SOFT='https://www.szbay.com/Broadband/Detail/179'
VENT='https://www.szbay.com/Broadband/Detail/182'
CVU='https://www.skyscrapercenter.com/building/shenzhen-venture-capital-private-enterprise-tower/15170'
VENTURE='B2907'
# The operator's north-looking gallery view shows both bookends and
# the narrow north-elevation block on each side of the street.
WINGS={'B2834','B2833','B2827','B2829'}
STREET={'B2871','B2870','B2678','B2877','B2679'}
BRIDGE={'B0488','B0489'}
MODIFIED=WINGS|STREET|BRIDGE|{VENTURE}
LABELS={
 'B2907':'运营方三景。降低塔顶机房，按屋面和构架分开标高，四面斜撑在转角逐层相接，重绘塔冠、玻璃分格和分段退进处。',
 'B2678':'三诺智慧大厦西邻创投大厦，实景可见深色玻璃和深竖框，南北面分带，平屋顶低矮机电区。',
 'B2877':'创投大厦向东远景，A8 以东相邻塔楼的细密浅色斜格和分段檐带。细格数量估绘。',
 'B2679':'腾讯与三诺之间的浅蓝色方塔，实景可见通透玻璃顶框及横竖分缝。',
 'B2870':'跨街廊北望右侧背景塔楼，上段深蓝玻璃和下部白色方格幕墙分开。',
 'B2871':'跨街廊北望左侧背景塔楼，连续横带与局部竖向深色窗带。',
 'B0488':'跨街廊东端。重建悬挑玻璃连廊及底部红色饰带，校正与西端的标高。',
 'B0489':'跨街廊西端。补钢桁架、通透玻璃侧墙与上层栏杆，保留原有顶面球场。'}
for k in WINGS:LABELS[k]='科园路两侧研发楼。交替的白色竖向窗间墙与窄长窗替换原均匀横带，端部设深窗肋。'

def prism_strip(s,g,a,b,A,B,width,depth,material='exowhite'):
    # A solid rectangular brace on a vertical wall from A to B.
    u=np.asarray(B,float)-A
    u=u/np.linalg.norm(u)
    t=np.asarray(b,float)-a
    normal=np.array([t[1],-t[0],0.]);normal/=np.linalg.norm(normal)
    perp=np.cross(u,normal)
    pts=[np.asarray(p)+i*perp*width/2+j*normal*depth/2 for p in (A,B)
         for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))]
    s.mesh(g,'Bay2 '+material,pts,[(0,1,2,3),(7,6,5,4)]+[(i,(i+1)%4,(i+1)%4+4,i+4)for i in range(4)])

def diamond(s,g,edges,ncells,zmin,zmax,nrows,w,depth):
    # Consecutive half-bays alternate left/right. Always land at the shared
    # corner nodes before continuing onto the adjoining face. The old version
    # restarted an entire lattice at each of the nine footprint edges.
    endpoint=Counter()
    for (a,b),nx in zip(edges,ncells):
        for level in range(2*nrows):
            z=zmin+(zmax-zmin)*level/(2*nrows)
            hi=zmin+(zmax-zmin)*(level+1)/(2*nrows)
            for m in range(level%2,nx*2+1,2):
                A=point_line(a,b,m/(2*nx),z)
                for j in (m+1,m-1):
                    if not 0<=j<=2*nx:continue
                    B=point_line(a,b,j/(2*nx),hi)
                    prism_strip(s,g,a,b,A,B,w,depth)
                    for p in (A,B):endpoint[tuple(round(x,4)for x in p)]+=1
    counts=Counter(endpoint.values())
    assert set(counts)<={2,4},counts
    assert all(n==2 if z in (zmin,zmax) else n==4 for (_,_,z),n in endpoint.items())
    return dict(half_bays=2*nrows,face_cells=ncells,shared_internal_nodes=counts[4],
                base_and_crown_nodes=counts[2],loose_nodes=counts[1])

def glyphs(s,g,a,b,offset):
    # Plain text on the crown, derived from the observed building title.
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',54)
    im=Image.new('L',(224,70))
    ImageDraw.Draw(im).text((3,0),'创投大厦',fill=255,font=font)
    cells=[]
    for y,row in enumerate(np.asarray(im)>100):
        edge=np.flatnonzero(np.diff(np.r_[0,row,0]))
        cells.extend(box(i,y,j,y+1)for i,j in edge.reshape(-1,2))
    strokes=sp.union_all(cells).simplify(.64)
    L=math.dist(a,b)
    at=0.5+offset/L
    area=16.4/L
    panel(s,g,'Bay2 sign',a,b,195.98,201.91,.56,at-.54*area,at+.54*area)
    for q in parts(strokes):
        for t in sp.get_parts(sp.constrained_delaunay_triangles(q)):
            pts=[point_line(a,b,at+(x/224-.5)*area,202.13-y*.088,.62)for x,y in t.exterior.coords[:3]]
            s.mesh(g,'Bay2 word',pts,[(2,1,0)])

def shell(s,g,p,z0,z1,n,glass):
    slab(s,g,glass,p,z0,z1)
    for a,b,L in ring_edges(p,.4):
        bays=max(1,round(L/1.93))
        for i in range(1,bays):
            panel(s,g,'Bay2 gasket',a,b,z0,z1,.036,i/bays-.042/L,i/bays+.042/L)
        for z in np.linspace(z0,z1,n,endpoint=False):
            panel(s,g,'Bay2 gasket',a,b,z+.01,z+.122,.051)
            panel(s,g,'Bay2 spandrel',a,b,z+.14,z+.65,.045)

def venture(s,p):
    path=PREFIX+VENTURE
    # Preserve the registered trapezoid. Intersections of the four principal
    # face axes remove the tiny bevels only for the outer steel lattice.
    corners=[(-1351.95,704.45),(-1352.53,661.23),(-1317.1,661.73),(-1305.98,704.44)]
    edges=list(zip(corners,corners[1:]+corners[:1]))
    g=path+'/Envelope'
    lobby(s,path+'/Lobby',inset(p,1.15),7.9)
    body=inset(p,1.06)
    shell(s,g,body,7.96,185.94,43,'venture')
    shell(s,g,inset(body,.21),185.94,193.26,2,'spandrel')
    for a,b,L in ring_edges(body,1.):
        for z in (64.9,128.1,159.1):
            panel(s,g,'Bay2 ink',a,b,z,z+1.55,.094)
            panel(s,g,'Bay2 trim',a,b,z+1.55,z+1.74,.108)
        # A small fraction of curtain panels have fine triangular seams
        # visible between the white external diagonals in the close-up.
        if L<10:continue
        n=round(L/4.05)
        for j in range(n):
            for i,z in enumerate(np.linspace(7.96,181.8,43)):
                t1,t2=(j/n,(j+1)/n)if (i+j)%2==0 else ((j+1)/n,j/n)
                A=point_line(a,b,t1,z,.073)
                B=point_line(a,b,t2,z+4.05,.073)
                s.mesh(g,'Bay2 gasket',[A,B,(B[0],B[1],B[2]+.086),(A[0],A[1],A[2]+.086)],[(0,1,2,3)])
    # Continuous white outer frame. Intermediate nodes are shared across
    # complete faces rather than split at a chamfer or roof-stair return.
    info=diamond(s,path+'/Diagonal frame',edges,[5,4,5,5],4.62,201.94,11,.85,.83)
    g=path+'/Crown'
    for a,b in edges:
        blade(s,g,a,b,201.66,202.4,-.41,.41,mat='exowhite')
        blade(s,g,a,b,193.18,193.79,-1.65,.38,mat='exowhite')
        blade(s,g,a,b,4.24,4.83,-1.44,.36,mat='exowhite')
    for i in (1,3):
        glyphs(s,g,*edges[i],0)
    # The top occupied level is not the roof. The operator photo shows an
    # open service apron, low central enclosure, louvres and individual units.
    roof=inset(p,.88)
    slab(s,g,'cap',roof,193.23,193.76)
    rim(s,g,roof,193.75,'ivory',.31,1.08)
    flat(s,g,'sign',inset(roof,.35),193.81)
    core=rect(-1331,684,17.7,13.9,.21)
    assert inset(roof,2.1).contains(core)
    slab(s,g,'housing',core,193.8,198.42)
    rim(s,g,core,198.41,'cap',.29,.55)
    flat(s,g,'pave',inset(core,.34),198.48)
    for a,b,L in ring_edges(core):
        for i in (.09,.79):
            panel(s,g,'Bay2 dark',a,b,196.69,197.68,.04,i,i+.117)
            for dz in np.arange(196.78,197.67,.23):panel(s,g,'Bay2 screen',a,b,dz,dz+.08,.052,i,i+.117)
        panel(s,g,'Bay2 steel',a,b,193.85,196.3,.04,.31,.4)
    for x,y,d in [(-1337,688,3.3),(-1325,688,3.5),(-1333,679.8,3.1)]:
        s.box(g,'Bay2 steel',x,y,198.48,d,1.94,.93)
        s.box(g,'Bay2 trim',x,y,199.41,d+.05,2.03,.13)
    for x,y,d in [(-1338,676,5.1),(-1326.4,692,6.3)]:
        s.box(g,'Bay2 trim',x,y,193.82,d,1.32,.76)
    for x in (-1335,-1327):
        s.box(g,'Bay2 copper',x,684,198.49,.64,6,.28)
    return dict(frame=info,registered=202.4,highest_occupied=181.9,roof_apron_estimate=193.81,
                old_box_m=20.5,new_housing_m=4.62,highest_unit_m=199.54)



def white_ribs(s,k,p,h):
    g=PREFIX+k+'/Facade'
    # The gallery photograph shows slender staggered openings on the broad
    # face. The end-wall reveals are much deeper, with a clear white soffit.
    skin=inset(p,.72)
    lo=h*.172+.05
    top=h-3.17
    slab(s,g,'slate',skin,lo,top)
    for a,b,L in ring_edges(skin,1):
        count=max(1,round(L/2.04))
        end=abs(a[1]-b[1])>.7*L
        n=6
        dz=(top-lo)/n
        for j in range(n):
            z=lo+j*dz
            blade(s,g,a,b,z,z+.42,.015,.59 if end else .27,mat='porcelain')
            for i in range(count):
                shift=.135 if (i//3+j)%2 and not end else .021
                start=i/count
                deep=.61 if end else .29
                width=.10 if end else .36+shift
                blade(s,g,a,b,z+.41,z+dz,-.01,deep,start,(i+width)/count,'porcelain')
                panel(s,g,'Bay2 glass2',a,b,z+.45,z+dz-.2,.065,(i+width+.02)/count,(i+.97)/count)
                panel(s,g,'Bay2 ink',a,b,z+dz*.68,z+dz*.68+.097,.073,(i+width)/count,(i+1)/count)

def adjacent(s,k,p,h):
    g=PREFIX+k+'/Facade'
    lo=6.95
    top=h-4.8
    skin=inset(p,.48)
    if k=='B2877':
        shell(s,g,skin,lo,top,29,'spandrel')
        edge=[(a,b)for a,b,L in ring_edges(inset(p,.14)) if L>10]
        diamond(s,g+'/Fine lattice',edge,[9]*len(edge),lo,top,16,.205,.17)
        for a,b,L in ring_edges(skin):
            for z in (lo,42.6,83.9,top-1.91):blade(s,g,a,b,z,z+.26,.12,.4,mat='cap')
    if k=='B2678':
        shell(s,g,skin,lo,top,22,'night')
        for a,b,L in ring_edges(skin):
            n=max(1,round(L/1.71))
            for i in range(n):
                blade(s,g,a,b,lo,top,.08,.434,i/n,(i+.191)/n,'night')
            if abs(b[0]-a[0])>.8*L:
                for j in range(5):
                    x=.4+.043*j
                    panel(s,g,'Bay2 spandrel',a,b,top-28.45,top-2.5,.449,x,x+.039)
        # The operator rooftop aerial shows an almost flush parapet,
        # replacing the previous raised trellis and block-shaped plant.
        g=PREFIX+k+'/Roof'
        slab(s,g,'roof',skin,top-.03,h-1.41)
        flat(s,g,'pave',inset(skin,.43),h-1.38)
        rim(s,g,skin,h-1.41,'dark',.33,1.41)
        for x,y,dx,dy in [(-1424,699,5,3.7),(-1410,687,8.1,3.4),(-1405,682,6,2.2)]:
            s.box(g,'Bay2 trim',x,y,h-1.4,dx,dy,.98)
            s.box(g,'Bay2 steel',x,y,h-.42,dx*.89,dy*.86,.14)
        for x in (-1426,-1423,-1420):
            s.box(g,'Bay2 cap',x,673,h-1.39,2.7,5,.85)
    if k in ('B2679','B2871','B2870'):
        n={'B2679':22,'B2871':19,'B2870':18}[k]
        shell(s,g,skin,lo,top,n,'glass2' if k=='B2870'else 'pale')
        for a,b,L in ring_edges(skin):
            parts_count=round(L/(2.55 if k=='B2870'else 3.07))
            top1=top-(9.8 if k=='B2870' else 0.)
            for i in range(parts_count):
                if k=='B2870':
                    blade(s,g,a,b,lo,top1,.09,.445,i/parts_count,(i+.166)/parts_count,'porcelain')
                elif k=='B2871' and abs(b[0]-a[0])>.82*L and i in (4,5):
                    panel(s,g,'Bay2 night',a,b,lo,top1,.11,i/parts_count,(i+.965)/parts_count)
                else:panel(s,g,'Bay2 trim',a,b,lo,top,.11,i/parts_count,(i+.048)/parts_count)
            for z in np.linspace(lo,top,n,endpoint=False):
                if z<top1:blade(s,g,a,b,z,z+(.63 if k=='B2870'else .25),.077,.32,mat='porcelain' if k=='B2870' else 'steel')

def link(s):
    # Public project photographs show the red eastern beam, opposing glass
    # galleries and a silver truss across Keyuan Road. Resolve the two ends
    # against the registered terrace footprints, clear of the roof courts.
    for k,x0,x1 in [('B0489',-1285.6,-1274.),('B0488',-1239.,-1206.7)]:
        g=PREFIX+k+'/Upper gallery'
        east=k=='B0488'
        beam='vermilion'if east else 'porcelain'
        s.box(g,'Bay2 '+beam,(x0+x1)/2,805.8,6.32,x1-x0,9.8,.69)
        s.box(g,'Bay2 cap',(x0+x1)/2,805.8,12.72,x1-x0,9.8,.31)
        for y in (801.14,810.46):
            a,b=(x0,y),(x1,y)
            n=round((x1-x0)/1.66)
            for i in range(n):
                panel(s,g,'Bay2 panorama',a,b,6.98,12.75,0,i/n,(i+.96)/n)
                s.box(g,'Bay2 '+('ink'if east else 'trim'),x0+i*(x1-x0)/n,y,6.99,.085,.16,5.91)
                if i%2==0:
                    s.rod(g,'Bay2 steel',(x0+i*(x1-x0)/n,y,13.03),(x0+i*(x1-x0)/n,y,14.07),.043,5)
            for z in (9.02,10.97,14.07):s.rod(g,'Bay2 steel',(*a,z),(*b,z),.083,5)
        for x in ([-1235.1,-1220.,-1207.3]if east else [-1284.6,-1279.1]):
            for y in (802.1,809.52 if east else 806.8):
                s.box(g,'Bay2 trim',x,y,.14,.55,.55,6.22)
    g=PREFIX+'B0489/Truss'
    a,b=-1274.,-1239.
    for z in (6.42,9.51,12.69):
        s.box(g,'Bay2 trim',(a+b)/2,805.8,z,b-a,9.47,.34)
    for y in (801.25,810.35):
        for j,x in enumerate(np.linspace(a,b,9)):
            s.box(g,'Bay2 steel',x,y,6.76,.19,.25,5.95)
            if j<8:
                s.rod(g,'Bay2 steel',(x,y,6.78 if j%2 else 12.67),(x+(b-a)/8,y,12.67 if j%2 else 6.78),.199,4)
        panel(s,g,'Bay2 panorama',(a,y),(b,y),6.77,12.71,.016)
    # Structural columns stand on the podium edges. No pier is placed inside
    # a carriageway and the truss underside remains above the traffic plane.
    return {'axis_x':(a,b),'axis_y':805.8,'estimated_clearance_above_road_m':5.38}

def materials(s):
    palette=dict(MATS)
    palette.update(exowhite='f3f3e8',word='15528a',sign='e7e6df',housing='bab5ac',
        gasket='28495c',venture='377494',spandrel='335d71',copper='aa553c',vermilion='cc3237',
        panorama='617886',porcelain='f1f0eb',glass2='577d92',night='243f4b',pale='8ba9b7')
    for name,color in palette.items():
        s.mat('Bay2 '+name,color,.24 if name in ('venture','glass2','panorama','night') else .045,.53)
    pane=s.materials['Bay2 panorama']
    pane['alphaMode']='BLEND'
    pane['pbrMetallicRoughness']['baseColorFactor'][3]=.39


def reference(k):
    if k==VENTURE:return links(VENT,CVU)
    if k in {'B2678','B2679','B2877'}:return VENT
    if k in MODIFIED:return SOFT
    return ''

def inspect(doc,blob):
    counts=Counter()
    heights={}
    piers=[]
    for n,m,p in indexed((doc,blob)):
        if not n.startswith(PREFIX):continue
        bits=n[len(PREFIX):].split('/')
        k=bits[0]
        if k not in MODIFIED:continue
        if k in BRIDGE and bits[1] not in ('Truss','Upper gallery'):continue
        ix=_array(doc,blob,p['indices']).reshape(-1,3)
        t=_array(doc,blob,p['attributes']['POSITION'])[ix].astype(float)
        assert np.isfinite(t).all()
        assert np.all(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8),(n,m)
        counts[k]+=len(ix)
        heights[k]=max(heights.get(k,0),round(float(t[:,:,1].max()),3))
        if k in BRIDGE:
            piers.extend(sp.polygons(t[t[:,:,1].min(1)<2.15][:,:,[0,2]]*[1,-1]))
    assert set(counts)==MODIFIED
    assert abs(heights[VENTURE]-202.4)<.01,heights
    from super_campus import cover
    roads=cover(doc,blob,box(-1300,790,-1190,830))
    actual=sp.union_all([q for q in piers if q.area>.0001])
    assert actual.intersection(roads['车行道']).area<.001
    assert actual.intersection(roads['公共步道']).area<.001,actual.intersection(roads['公共步道']).area
    return dict(heights=heights,pier_road_m2=0,pier_footpath_m2=0,mesh_groups=len(counts))

def register(doc):
    e=doc['extras']
    report=[]
    for r in e['cityIndex']:
        k=r[0]
        if k not in SCOPE|LOW|set(TENCENT):continue
        status='待核'
        ref=e['revisionSources'].get(k,source(r))
        note='尚无足以对应本部件的地面近照，保留原有平面及估绘细节。'
        if k in MODIFIED:
            status=('运营方近照'if k==VENTURE else '运营方组图定位')
            note=LABELS[k]
            ref=reference(k)
            r[11:13]=['项目实景与底图估绘',status]
            e['revisionSources'][k]=links(e['revisionSources'].get(k,''),ref)
            e['evidenceGrades'][k]=status+'，构件尺度估绘'
            e['metrics'][k][5]=note+' 细节尺寸为估绘。'
            if k==VENTURE:e['metrics'][k][4]='最高使用层 181.9 米。按运营方屋顶俯视实景估绘低矮机房和开敞露台，框架顶标高 202.4 米。'
            if k=='B2678':e['metrics'][k][4]='低矮女儿墙及分散机组取代原连续高框，设备数量估绘。'
        elif k in TENCENT or k in ('B2676','B2726','B2740','B2903','B2904','B2710','B2914'):
            status='已有实景保留'
            note='沿用项目图像核对过的主轮廓或附属部件。原照无法量测单个开间与设备。'
        elif k in ('B2900','B2677'):
            status='背景远景保留'
            note='仅可辨认主楼位置和远景体量，幕墙与屋面缺少明确近景。'
            ref=links(VENT,ref)
        report.append([k,r[1],status,'调整'if k in MODIFIED else '保留',note,ref])
    assert len(report)==95
    write_csv(OUT/'软件基地逐栋实景.csv','原编号 既有楼名 实景范围 处置 比对及限制 参考地址',report)
    return Counter(row[2]for row in report)

def update_tables(doc,folder):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(folder)/name
        with path.open(encoding='utf-8-sig',newline='')as fp:table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in MODIFIED:continue
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[11:13]=rows[k][11:13]
                row[13]=links(row[13],e['revisionSources'][k])
        with path.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp).writerows(table)

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    assert 'photoPark'not in doc['extras']
    e=doc['extras']
    plans={k:shape(e['footprints'][k])for k in MODIFIED}
    rows={r[0]:r for r in e['cityIndex']}
    s=Scene()
    materials(s)
    stats={'venture':venture(s,plans[VENTURE])}
    for k in sorted(STREET):adjacent(s,k,plans[k],rows[k][5])
    for k in sorted(WINGS):white_ribs(s,k,plans[k],rows[k][5])
    stats['link']=link(s)
    old={PREFIX+VENTURE,PREFIX+'B2678/Roof'}|{PREFIX+k+'/Facade'for k in WINGS|STREET}
    for key in old:
        assert any(m['name']==key or m['name'].startswith(key+'/')for m in doc['meshes']),key
    for batches in s.groups.values():
        for batch in batches.values():
            vertices=np.asarray(batch.p).reshape(-1,3)
            indices=np.asarray(batch.i).reshape(-1,3)
            pts=vertices[indices].astype(float)
            good=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)>1e-8
            batch.i=array('I',indices[good].ravel())
    stats['geometry']=s.save(WORK/'photomodel.glb')
    result=combine((doc,blob),read_glb(WORK/'photomodel.glb'),{},replace_paths=old)
    assert result[0]['extras']==e
    stats['check']=inspect(*result)
    stats['scope']=register(result[0])
    stats['updated']=sorted(MODIFIED)
    result[0]['extras']['photoPark']=stats
    (WORK/'verification.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print(stats,flush=True)
    return result

if __name__=='__main__':
    doc,blob=apply(*read_glb(SOURCE/MODEL))
    for table in TABLES:(WORK/table).write_bytes((SOURCE/table).read_bytes())
    update_tables(doc,WORK)
    write_glb(WORK/MODEL,doc,blob)
    del doc,blob
    doc,blob=read_glb(WORK/MODEL)
    verify(doc,blob,WORK)
    print(inspect(doc,blob))
