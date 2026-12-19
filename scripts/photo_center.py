"""Central Houhai. Updates restricted to forms visible in the street references."""
from pathlib import Path
import csv,math
import numpy as np
import shapely as sp
from atlas2_audit import ROOT,MODEL,meshes,shape
from atlas2_sites import slab,rim,parts,tree
from one_bay import panel
from build_atlas2 import TABLES,verify
from build_directory_atlas import read_glb,combine
from build_sites import links,scene
from bay_blocks import rect
from houhai_blocks import strips

BASE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/center'
REPORT=ROOT/'全景建筑版/实景核对'
LE='https://m.163.com/dy/article/L2TVUFFB05566GM8.html'
HI='https://m.163.com/dy/article/L88HGMVF0556GRXO.html'
OM=HI+' | https://ps.ssl.qhimg.com/sdmt/276_216_100/t0156483abbe3c34e16.jpg'
XM='https://www.sznews.com/news/content/2025-07/18/content_31634336.htm'
LX='https://m.163.com/dy/article/KT0QARLE0514ETGI.html'
ADJUST={
 'B2908':(LE,'高塔西面白色折线外框跨过 146 米转折层，细竖框延伸至顶部，保留原屋面'),
 'B2884':(LE,'一塔低翼与高塔同轴竖梃，146 米转折层加浅色外挑收口'),
 'B2882':(LE,'保留东塔 100 米悬挑，补齐外挑段下沿深色板底和浅色细框'),
 'B2895':(HI,'深蓝灰玻璃、细竖梃、通高门厅与暖色侧壁，主体中段为一道深色通风带'),
 'B2910':(OM,'保留六边形投影，南塔改横向玻璃带和两道深色设备带，顶层外缘按建成照封边'),
 'B2911':(OM,'保留六边形投影，北塔改连续横向玻璃分格和两道深色设备带，塔顶按建成照封边'),
 'B2854':(XM,'首层退进，裙楼上缘环绕显示带；深色办公玻璃以细横缝为主'),
 'B1561':(XM,'南部四层裙房与主楼连续，五层玻璃顶改为围绕休闲广场的花池、弯曲步道和棚架')}
PALETTE={'jnblue':'46637b','jnsteel':'839aa8','jnmesh':'202f42','jnlight':'dbe0dc','jngrey':'586d7a',
         'jnaqua':'74929f','jnwarm':'c7ac89','jnbronze':'937352','jnshadow':'273b48','jnscreen':'e7b56f',
         'jngold':'ebb564','jnframe':'9db2bb','jnclear':'61969f','jnbright':'efe9d6','jntrim':'ccd0ce'}

def edges(p):
    for reg in parts(p):
        for a,b in zip(reg.exterior.coords,reg.exterior.coords[1:]):
            l=math.dist(a,b)
            if l>.15:yield a,b,l

def window(s,g,mat,a,b,z,h,d=.1,u=0,v=1):
    panel(s,g,'Bay2 '+mat,a,b,z,h,d,u,v)

def skin(s,g,p,z,h,levels,pitch,base,bands,depth,post,width):
    slab(s,g,base,p,z,h)
    for a,b,l in edges(p):
        n=max(1,round(l/pitch))
        for t in np.linspace(z,h,levels,endpoint=False):window(s,g,bands,a,b,t,t+depth,.06)
        for i in range(n):window(s,g,post,a,b,z,h,.13,i/n,min(1,i/n+width/l))

def oil(s,g,p):
    # On the finished towers horizontal glazing returns around both ends.
    # Equipment screens read as two short dark bands, not a white cage.
    q=p.buffer(-1.7,join_style='mitre').buffer(1.7,quad_segs=3)
    skin(s,g,q,.24,202,45,1.77,'jnaqua','jngrey',.46,'jnsteel',.078)
    for a,b,l in edges(q):
        for z in [64.,131.6]:
            window(s,g,'jnmesh',a,b,z,z+3.48,.21,.03,.98)
            for t in np.arange(z+.32,z+3.47,.44):window(s,g,'jngrey',a,b,t,t+.07,.25,.03,.98)
        if l>12:
            window(s,g,'jnshadow',a,b,.27,9.4,.27,.04,.96)
            for u in np.linspace(.06,.94,9):
                window(s,g,'jnsteel',a,b,.27,9.4,.31,u,min(1,u+.32/l))
    # Keep the existing equipment inside the parapet. The outer skins hide
    # the bare truss retained on the earlier construction-stage model.
    rim(s,g,q,202,'jnsteel',.56,7.85)
    for a,b,l in edges(q):
        n=max(1,round(l/2.))
        window(s,g,'jnaqua',a,b,202,209.13,.08)
        for i in range(n):
            window(s,g,'jngrey',a,b,202,209.56,.14,i/n,min(1,i/n+.12/l))
        for z in [202.2,205.43,209.27]:window(s,g,'jnmesh',a,b,z,z+.25,.16)

def hisense(s,g,p):
    # The nominal 149 m height is unchanged. A single source gives two
    # different heights, so no correction to the atlas datum is justified.
    z=149*(1-.051)
    skin(s,g,p,.22,z,30,1.58,'jnblue','jngrey',.23,'jnframe',.176)
    rim(s,g,p,z,'jnsteel',.44,149-z-.02)
    for a,b,l in edges(p):
        if l<7:continue
        window(s,g,'jnblue',a,b,z,148.93,.08)
        n=max(1,round(l/1.58))
        for i in range(n):
            window(s,g,'jnframe',a,b,z,149,.14,i/n,min(1,i/n+.176/l))
        if l<34:continue
        window(s,g,'jnmesh',a,b,79.1,82.3,.23,.04,.96)
        window(s,g,'jnlight',a,b,20.6,22.2,.21,.11,.89)
        # The project photo looks west from the bay. Model the tall entrance
        # on the broad face whose outward normal points towards the bay.
        if b[1]<a[1]:continue
        window(s,g,'jnshadow',a,b,.22,18.25,.31,.17,.83)
        for u in [.22,.40,.58,.76]:
            window(s,g,'jnwarm',a,b,.3,17.9,.48,u,u+.04)
        for x in [.215,.395,.575,.755]:
            window(s,g,'jnbronze',a,b,.27,18.06,.52,x,x+.006)
        v1,v2=[np.array(a)+(np.array(b)-a)*u for u in [.29,.71]]
        canopy=sp.LineString([v1,v2]).buffer(2.38,cap_style='flat')
        slab(s,g,'jnbronze',canopy,7.58,8.04)

def lenovo(s,g,p,k,h):
    # Follow the west-facing frame around the lower bay and the underside
    # of the shift. The north upper wing is an independent, retained part.
    if k=='B2908':
        for a,b,l in edges(p):
            if b[1]-a[1]>-20 or a[0]>-1094:continue
            window(s,g,'jnlight',a,b,9.5,146.5,.57,.47,.51)
            window(s,g,'jnlight',a,b,145.4,146.5,.6,0,.51)
            window(s,g,'jnlight',a,b,201.85,202.46,.6)
            window(s,g,'jnmesh',a,b,188,190,.52,.05,.94)
            for i in range(22):
                window(s,g,'jnlight',a,b,10,201.85,.54,i/22,i/22+.0045)
    elif k=='B2884':
        rim(s,g,p.buffer(.24,join_style='mitre'),h-1.2,'jnlight',.42,1.2)
        for a,b,l in edges(p):
            if l<14:continue
            n=max(1,round(l/1.78))
            for i in range(n):
                window(s,g,'jnframe',a,b,9,h-1.2,.53,i/n,i/n+.19/l)
    else:
        slab(s,g,'jnshadow',p,100.0,100.56)
        rim(s,g,p.buffer(.16,join_style='mitre'),100.34,'jnlight',.24,.53)

def xiaomi(s,groups,plans):
    a,b=plans['B2854'],plans['B1561']
    total=a.union(b)
    for k,p in [('B2854',a),('B1561',b)]:
        g=groups[k]+'/Retail screen'
        inside=p.buffer(-2.4,join_style='mitre') if k=='B2854' else p.buffer(-.83,join_style='mitre')
        skin(s,g,inside,.25,6.84,1,2.9,'jnshadow','jnframe',.25,'jnsteel',.22)
        skin(s,g,p,6.84,14.57,2,2.49,'jnblue','jnmesh',.57,'jnsteel',.19)
        slab(s,g,'jngrey',p,14.57,20.91)
        for a0,b0,l in edges(p):
            if total.boundary.distance(sp.LineString([a0,b0]).centroid)>.6:continue
            if k=='B2854':
                for u in np.linspace(.08,.92,5):
                    v=np.array(a0)+(np.array(b0)-a0)*u
                    s.rod(g,'Bay2 jnsteel',(*v,.25),(*v,6.86),.327,8)
            # Neutral amber screen with visible seams. No advertising art.
            window(s,g,'jnscreen',a0,b0,14.73,20.79,.33)
            n=max(1,round(l/1.08))
            for i in range(n):
                window(s,g,'jnwarm',a0,b0,14.73,20.79,.35,i/n,min(1,i/n+.081/l))
            window(s,g,'jnlight',a0,b0,20.79,21.03,.38)
            window(s,g,'jnmesh',a0,b0,14.44,14.71,.36)
    g=groups['B2854']+'/Office glazing'
    skin(s,g,a,20.91,60-60*.051,8,1.83,'jnblue','jnmesh',.47,'jnsteel',.057)
    g=groups['B1561']+'/Fifth floor garden'
    rim(s,g,b,20.91,'jnlight',.29,1.07)
    plaza=rect(-350,-53,16,18,-15).buffer(1.25,quad_segs=4)
    walk=sp.LineString([(-356,-35),(-354,-44),(-344,-48),(-338,-64),(-333,-64),(-320,-60)])
    field=b.buffer(-1.12,join_style='mitre')
    pavement=field.intersection(plaza.union(walk.buffer(2.2,quad_segs=4)))
    slab(s,g,'jntrim',pavement,20.91,21.02)
    strips(s,g,pavement,'jnbright',21.075,3.4,75,.47)
    beds=field.difference(pavement).buffer(-1.).buffer(1.,quad_segs=4)
    slab(s,g,'hedge',beds,20.91,21.46)
    rim(s,g,beds,21.46,'jnbright',.32,.23)
    slab(s,g,'lawn',beds.buffer(-.36),21.46,21.49)
    shade=sp.LineString([(-365,-62),(-356,-65),(-349,-64),(-344,-68),(-330,-72),(-325,-56)])
    for a0,b0 in zip(shade.coords,shade.coords[1:]):
        s.rod(g,'Bay2 jnlight',(*a0,21.),(*a0,23.86),.11,6)
        s.rod(g,'Bay2 jnlight',(*a0,23.86),(*b0,23.86),.11,6)
        d=np.array(b0)-a0
        n=np.array([d[1],-d[0]])/np.linalg.norm(d)
        for t in np.arange(0,1,.54/np.linalg.norm(d)):
            v=a0+t*d
            s.rod(g,'Bay2 jnlight',(*(v-n),23.93),(*(v+n),23.93),.092,4)
    s.rod(g,'Bay2 jnlight',(*shade.coords[-1],21.),(*shade.coords[-1],23.86),.11,6)

def apply(doc,blob):
    e=doc['extras']
    if 'photoCenter' in e:return doc,blob
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    rows={r[0]:r for r in e['cityIndex']}
    with (ROOT/'全景建筑版/五图重建/后海逐栋核对.csv').open(encoding='utf-8-sig')as fp:
        review={a[0]:a for a in list(csv.reader(fp))[1:] if -690<=rows[a[0]][4]<=0}
    assert len(review)==38 and set(ADJUST)<=set(review)
    groups={k:e['revisionProjects'][k]for k in ADJUST}
    plans={k:sp.orient_polygons(shape(e['footprints'][k]))for k in ADJUST}
    old=set()
    s=scene()
    for m,c in PALETTE.items():s.mat('Bay2 '+m,c,.13,.47)
    for k,group in groups.items():
        g=group+'/Photo details'
        p=plans[k]
        if k in ('B2908','B2882','B2884'):
            lenovo(s,g,p,k,rows[k][5])
            continue
        for name in ['Curtain wall','Outer frame','Entrances','Soffits','Terraces']:
            old.add(group+'/'+name)
        if k=='B2895':hisense(s,g,p)
        if k in ('B2910','B2911'):oil(s,g,p)
        if k=='B1561':old.add(group+'/Roof and screens')
    xiaomi(s,groups,plans)
    s.save(WORK/'center.glb')
    tile=read_glb(WORK/'center.glb')
    counts={k:0 for k in ADJUST}
    for path,v,f in meshes(*tile):
        k=next(k for k,g in groups.items()if path.startswith(g+'/'))
        assert np.isfinite(v).all()
        assert v[f.ravel(),1].min()>=rows[k][6]-.01
        assert v[f.ravel(),1].max()<=rows[k][5]+(2.1 if k=='B1561'else .15),(k,path)
        counts[k]+=len(f)
    assert all(counts.values()),counts
    doc,blob=combine((doc,blob),tile,{},replace_paths=old)
    e=doc['extras']
    report=[]
    for k,a in review.items():
        r=rows[k]
        photo=''
        if k in ADJUST:
            photo,note=ADJUST[k]
            e['revisionSources'][k]=links(e['revisionSources'].get(k,''),photo)
            e['evidenceGrades'][k]='后海中段 · 建成外观参照'
            e['metrics'][k][5]=note+'。局部尺寸、材质和未见面估绘。'
            if k=='B1561':e['metrics'][k][4]='五层空中花园，花架高度估绘'
            action='调整'
        elif k=='B0477':
            action='照片复看后保留'
            note='侧立面折线与双 X 已表达，竣工机电排布待核'
            photo=LX
        elif 'amazonaws.com' in a[8]:
            action='保留上版有图依据部分'
            note='原参考可能含施工照，未另核整栋竣工细节'
        else:
            action='未核清，保留'
            note='未获得能逐部件确定形态差异的清晰照片'
        report.append([k,r[1]or a[6],r[4],action,note,photo,a[8],counts.get(k,0)])
    with (REPORT/'中段逐项核对.csv').open('w',encoding='utf-8-sig',newline='')as fp:
        w=csv.writer(fp)
        w.writerow(['编号','位置','北坐标米','处理','结论及限制','本轮外观来源','前版依据','新网格三角面'])
        w.writerows(report)
    e['photoCenter']={'reviewed':len(review),'revised':len(counts),'triangles':sum(counts.values())}
    print(e['photoCenter'],counts,flush=True)
    return doc,blob

def update_tables(doc,folder):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(folder)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for r in table[1:]:
            k=r[0]
            if k not in ADJUST:continue
            row=rows[k]
            r[1]=row[1]
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=row[11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=e['revisionProjects'][k]
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)
