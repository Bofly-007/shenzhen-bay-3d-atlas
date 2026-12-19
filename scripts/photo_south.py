"""Photographic checks south of -690 in the Houhai list, excluding One Shenzhen Bay."""
from array import array
from collections import Counter
from pathlib import Path
import csv,json,math
import numpy as np
import shapely as sp
from atlas2_audit import ROOT,MODEL,write_csv,shape
from build_directory_atlas import read_glb,write_glb,combine
from build_atlas2 import TABLES,verify
from build_sites import links
from scene import Scene
from frames_houhai import edges,slab,rim,inset,REPORT,ONE_KEYS,frame,T
from replace_mapped_parts import _array
from city_detail import indexed

SOURCE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/south'
OUT=ROOT/'全景建筑版/实景核对'
TOWERS={'B2843','B2654','B2928','B2639'}
POD={'B2571','B2573'}
SLOPE={'B2577','B2578'}
GLASS='B2926'
LAKE='B0471'
MODIFIED=TOWERS|POD|SLOPE|{GLASS,LAKE}
SKIP=set(ONE_KEYS)|set('B2763 B2765 B0468 B0469 B0470'.split())
NOTES={
 'B2843':('88539 88541 88540','一塔临院端上部微挑，正面玻璃竖向分格，顶端收边。'),
 'B2654':('88538 88540 88541','二塔西翼向内院悬挑，东翼分段外伸，顶层透空构架及斜撑。'),
 'B2928':('88538 88539 88541','三塔向内院退进，突出盒体有深色底板，端部通高窄窗肋。'),
 'B2639':('88539 88541','四塔南侧低体量，向院内一侧局部错落，保留短边连续玻璃墙。'),
 'B2571':('88539 88541 88542','南侧共享基座，架空入口和浅色柱列承托上部玻璃带。'),
 'B2573':('88539 88541 88542','北侧共享基座，入口退进，临院转角保持浅色横向檐带。'),
 'B2577':('88539 88541 88542','东侧坡廊，沿东望西视线从左向右降低，改为有坡度的架空板及浅色围护。'),
 'B2578':('88539 88541 88542','中间坡廊倾向与前排相反，在两个底座间交错。两条坡廊的位置对应关系按底图推定。'),
 'B2926':('88540 88542','西侧架空廊两层折面玻璃与银色竖板，檐下留空，保留原净高。'),
 'B0471':('78265 78267','临湖白色屋顶环边在航拍中明显宽于原模型，按两端折角重新收窄中央草坪。')}
PENDING={
 'B2932':'喜之郎楼层档案可核。航拍上多栋后排塔楼投影接近，无法可靠定位其折角和机房。',
 'B2933':'中建钢构总部楼层档案可核。阿里中心背景塔在施工阶段，无法由该照片判断竣工表皮。',
 'B2936':'海能达楼层档案可核。官网联系地址位于北环大道，与本地块不同，缺少后海竣工近照。',
 'B2451':'海王星辰主楼南北外缘按底图，屋顶机房需要正射近照。',
 'B2878':'百丽高体量临南侧道路，分格、顶端设备与低翼相接关系待核。',
 'B2657':'百丽北侧长翼，未取得可对应的北立面照片。',
 'B2671':'南端东西向办公体量，缺乏确认顶层构架的近景。',
 'B0464':'南端最南侧低楼，未从远景中分离出独立屋面。',
 'B0466':'南端较东附属楼，窗位和檐口待核。',
 'B0467':'南端较西附属楼，檐高与用途待核。',
 'B2308':'海能达北侧临街低楼，和主楼之间的连接待核。',
 'B2572':'中建钢构总部东侧低楼，临街入口和顶盖待核。',
 'B2585':'喜之郎北侧低楼，店铺名称不足以确认建筑立面。',
 'B2563':'东西向办公楼北侧低楼，裙房和主楼交接待核。',
 'B2764':'海王星辰北侧裙房，独立屋顶轮廓和檐口待核。'}
assert set(NOTES)==MODIFIED and len(PENDING)==15

def review_rows(e):
    rows={r[0]:r for r in e['cityIndex']}
    with (REPORT/'后海逐栋核对.csv').open(encoding='utf-8-sig',newline='')as fp:
        detail={r[0]:r for r in list(csv.reader(fp))[1:] if r[0]not in SKIP and rows[r[0]][4]<-690}
    assert set(detail)==MODIFIED|set(PENDING)
    return detail

def materials(s):
    colors=dict(azure='5a8198',smoke='476376',tint='86aab8',light='c2d0d5',mullion='d7dada',
        seam='314756',shadow='293742',deck='a6adaf',wall='e6e1d4',pale='eceae4',
        turf='328350',edge='286940',iron='657e88')
    for m,color in colors.items():
        s.mat(m,color,.3 if m in ('azure','smoke','tint')else .06,.46)

def fenestration(s,g,p,Z,body='azure'):
    lo,hi=Z[0],Z[-1]
    slab(s,g,body,p,lo,hi)
    for a,b in edges(p):
        length=math.dist(a,b)
        if length<.22:continue
        dx,dy=((b[j]-a[j])/length for j in (0,1))
        def pt(t,z,d):
            return a[0]+t*dx+d*dy,a[1]+t*dy-d*dx,z
        def band(z,h,d,m):
            s.mesh(g,m,[pt(t,v,d)for t,v in ((0,z),(length,z),(length,h),(0,h))],[(0,1,2,3)])
        for h in Z[1:]:
            band(h-.78,h-.09,.04,'smoke')
            band(h-.08,h,.09,'light')
        n=max(1,round(length/1.46))
        for i in range(n+1):
            t=i*length/n
            # Folded aluminum vertical blades with a shadowed inner face.
            s.mesh(g,'mullion',[pt(t+u,z,d)for z in (lo,hi)for u,d in ((-.055,.014),(-.055,.33),(.055,.33),(.055,.014))],
                   [(0,1,5,4),(1,2,6,5),(2,3,7,6),(4,5,6,7)])
        band(lo,lo+.22,.345,'light')

def terrace_frame(s,g,p,z,h):
    slab(s,g,'deck',p,z-.04,z+.06)
    rim(s,g,'iron',p,z+.06,z+.68,.24)
    rim(s,g,'light',p,z+.68,z+.79,.31)
    rim(s,g,'iron',p,h-.27,h,.42)
    for a,b in edges(inset(p,.17)):
        d=math.dist(a,b)
        if d<1.:continue
        n=max(1,round(d/1.45))
        def pt(i,v):
            return a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,v
        for i in range(n):
            s.rod(g,'light',pt(i,z+.68),pt(i,h-.15),.071,4)
        if d>14:
            s.rod(g,'iron',pt(n//2-2,z+.66),pt(n//2,h-.17),.14,4)
            s.rod(g,'iron',pt(n//2,h-.17),pt(n//2+2,z+.66),.14,4)

def tower(s,g,k,p,h):
    # Ground and mezzanine are part of the common two-level podium below.
    # Heights and recess depths are estimated from the courtyard and street views.
    n=T[k][0]
    roof=h-({'B2654':4.05,'B2928':3.65,'B2843':1.44,'B2639':1.24}[k])
    Z=np.linspace(8.85,roof,n-1)
    if k=='B2654':
        west=sp.box(-920,-765,-881,-738.6)
        east=sp.box(-848.6,-736,-833,-698)
        notch=sp.box(-884,-738,-876,-726)
        groups=[(2,5,p-east),(5,8,p-west-notch),(8,11,p-east),
                (11,14,p-west-notch),(14,17,p)]
    elif k=='B2928':
        west=sp.box(-920,-780.4,-881,-760)
        east=sp.box(-854.4,-825,-837,-787)
        notch=sp.box(-886,-795,-877,-790)
        groups=[(2,5,p),(5,8,p-west-notch),(8,11,p-east),(11,13,p-west),(13,15,p)]
    else:
        L,W,xy,box=frame(p)
        west=box(-.48,0,.25,1.4)
        # Both eastern towers retain the long, flat facades along the waterfront.
        if k=='B2843':
            groups=[(2,5,p-west),(5,8,p-box(-.28,-.48,.46,.25)),(8,10,p)]
        else:
            groups=[(2,4,p-west),(4,7,p),(7,8,p-box(-.31,.46,.47,.21))]
    assert groups[-1][1]==n and groups[0][0]==2
    for first,last,q in groups:
        a,b=first-2,last-2
        fenestration(s,g+'/Glass and blades',q,Z[a:b+1])
        if a:
            soffit=q-previous
            terrace=previous-q
            if soffit.area>.1:slab(s,g+'/Cantilevers','shadow',soffit,Z[a]-.21,Z[a])
            if terrace.area>.1:
                slab(s,g+'/Cantilevers','deck',terrace,Z[a],Z[a]+.046)
                rim(s,g+'/Cantilevers','iron',terrace,Z[a]+.046,Z[a]+.56,.16)
        rim(s,g+'/Cantilevers','light',inset(q,-.28),Z[a]-.19,Z[a]+.15,.34)
        previous=q
    rg=g+'/Roof and screens'
    if k in {'B2654','B2928'}:terrace_frame(s,rg,q,roof,h)
    else:
        slab(s,rg,'deck',q,roof-.04,roof+.04)
        rim(s,rg,'light',q,roof+.04,h,.35)
    return groups[0][2]


def podium(s,g,p,towers):
    inner=inset(p,2.42)
    slab(s,g+'/Arcade','shadow',inner,.24,4.35)
    for a,b in edges(inset(p,.62)):
        d=math.dist(a,b)
        if d<1.8:continue
        n=max(1,round(d/5.9))
        for i in range(n):
            x,y=(a[j]+(b[j]-a[j])*i/n for j in (0,1))
            slab(s,g+'/Arcade','pale',sp.box(x-.29,y-.29,x+.29,y+.29),.24,4.35)
    slab(s,g+'/Arcade','wall',p,4.35,4.69)
    fenestration(s,g+'/Upper glazing',p,[4.69,8.37],'tint')
    slab(s,g+'/Arcade','wall',p,8.37,8.85)
    rim(s,g+'/Arcade','pale',p,8.85,9.,.2)
    deck=inset(p,.26)-sp.union_all(towers)
    slab(s,g+'/Arcade','deck',deck,8.85,8.91)

def bridge(s,g,p):
    slab(s,g+'/Lower edge','wall',p,10,11.48)
    slab(s,g+'/Glazing','tint',p,11.48,18.77)
    slab(s,g+'/Upper edge','deck',p,18.77,19.)
    for a,b in edges(p):
        if abs(a[1]-b[1])<18:continue
        d=math.dist(a,b)
        dx,dy=((b[j]-a[j])/d for j in (0,1))
        n=round(d/1.32)
        def pt(i,z,t):
            return a[0]+dx*d*i/n+dy*t,a[1]+dy*d*i/n-dx*t,z
        for i in range(n):
            for lo,hi in ((11.48,15.12),(15.16,18.79)):
                s.mesh(g+'/Sawtooth glass','tint'if i<n//2 else 'azure',
                      [pt(i,lo,.025),pt(i+1,lo,.54),pt(i+1,hi,.54),pt(i,hi,.025)],[(0,1,2,3)])
                s.mesh(g+'/Sawtooth glass','wall',
                      [pt(i+1,lo,.025),pt(i+1,lo,.54),pt(i+1,hi,.54),pt(i+1,hi,.025),
                       pt(i,hi,.025),pt(i,lo,.025)],[(0,1,2,3),(2,3,4),(0,1,5)])
                s.rod(g+'/Sawtooth glass','mullion',pt(i+1,lo,.54),pt(i+1,hi,.54),.046,4)
                s.rod(g+'/Sawtooth glass','mullion',pt(i,hi,.025),pt(i+1,hi,.54),.048,4)

def ramp(s,g,k,p):
    # The angled ramps are photographed in projection. Keep both original
    # plan extents, the original 3 m clearance and the 11 m upper bound.
    south,north=p.bounds[1],p.bounds[3]
    def grade(y):
        t=(y-south)/(north-south)
        return 3.+4.25*(1.-t if k=='B2577'else t)
    for tri in sp.get_parts(sp.constrained_delaunay_triangles(p)):
        xy=list(sp.orient_polygons(tri).exterior.coords)[:3]
        s.mesh(g+'/Slope','deck',[(x,y,grade(y)+z)for z in (0,3.75)for x,y in xy],[(2,1,0),(3,4,5)])
    for a,b in edges(p):
        d=math.dist(a,b)
        dx,dy=((b[j]-a[j])/d for j in (0,1))
        def pt(t,z,r):
            return a[0]+dx*t+dy*r,a[1]+dy*t-dx*r,grade(a[1]+dy*t)+z
        for lo,hi,m in ((0,.54,'shadow'),(.54,3.47,'wall'),(3.47,3.75,'pale')):
            s.mesh(g+'/Slope',m,[pt(0,lo,0),pt(d,lo,0),pt(d,hi,0),pt(0,hi,0)],[(0,1,2,3)])
        if abs(a[1]-b[1])<5:continue
        for t in np.linspace(0,d,max(2,round(d/1.27))):
            s.rod(g+'/Slope','deck',pt(t,.54,.03),pt(t,3.46,.03),.037,4)
        for z in (1.42,2.92):
            s.rod(g+'/Slope','light',pt(0,z,.04),pt(d,z,.04),.045,4)

def lakeside(s,g,p):
    # Both tower aerials show a light border surrounding the bent lawn.
    lawn=inset(p,7.04)
    slab(s,g,'pale',inset(p,1.25),4.82,4.865)
    rim(s,g,'edge',lawn,4.865,4.966,.36)
    slab(s,g,'turf',inset(lawn,.36),4.865,4.94)
    return round(lawn.area/p.area,4)

def path(k,detail):
    return detail[k][9]+('/Roof and screens'if k==LAKE else '')

def inspect(doc,blob):
    e=doc['extras']
    detail=review_rows(e)
    groups={path(k,detail):k for k in MODIFIED}
    rows={r[0]:r for r in e['cityIndex']}
    counts=Counter()
    lo={};hi={};grades={}
    for name,m,prim in indexed((doc,blob)):
        if not name.startswith(('Buildings/Houhai reconstruction/','Landmarks/Lakefront skyline/Ali Center','Landscape/Talent lakeside/Pavilions/B0471/')):continue
        k=next((k for g,k in groups.items() if name==g or name.startswith(g+'/')),None)
        if k is None:continue
        ids=_array(doc,blob,prim['indices']).reshape(-1,3)
        v=_array(doc,blob,prim['attributes']['POSITION'])[ids].astype(float)
        assert np.isfinite(v).all() and np.all(np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)>1e-8),(name,m)
        counts[k]+=len(v)
        lo[k]=min(lo.get(k,1000),float(v[:,:,1].min()))
        hi[k]=max(hi.get(k,0),float(v[:,:,1].max()))
        if k in SLOPE and m=='shadow':
            t=v.reshape(-1,3)
            grades[k]=round(float(np.polyfit(-t[:,2],t[:,1],1)[0]),4)
    assert set(counts)==MODIFIED
    assert grades['B2577']<0<grades['B2578']
    for k in MODIFIED-{LAKE}:
        assert abs(hi[k]-rows[k][5])<.015,(k,hi[k],rows[k][5])
        if k in SLOPE|{GLASS}:assert abs(lo[k]-rows[k][6])<.015,(k,lo[k])
    return {'triangles':dict(counts),'ramp_grades':grades,'west_clearance_m':lo[GLASS]}

def register(doc):
    e=doc['extras']
    detail=review_rows(e)
    entries=[]
    for row in e['cityIndex']:
        k=row[0]
        if k not in detail:continue
        ref=detail[k][8]
        if k in MODIFIED:
            ids,note=NOTES[k]
            photos=['https://s3.amazonaws.com/images.skyscrapercenter.com/thumbs/'+i+'_500x650.jpg'for i in ids.split()]
            ref=links(ref,*photos)
            status='航拍屋顶'if k==LAKE else '项目组图'
            row[11:13]=['实景与底图估绘',status+'，尺寸估绘']
            e['revisionSources'][k]=links(e['revisionSources'].get(k,''),ref)
            e['evidenceGrades'][k]=row[12]
            e['metrics'][k][5]=note+' 构件与遮挡处为估绘。'
            if k==LAKE:e['metrics'][k][4]='按航拍可辨的白色边界及中央折线草坪估绘。'
            if k in SLOPE:e['metrics'][k][4]='采用原有上下标高，照片可辨坡向，确切坡度待测。'
        else:
            status='待核'
            note=PENDING[k]
            if k=='B2936':ref=links(ref,'https://www.hytera.com/cn/about-hytera/contact-us.html')
        entries.append([k,row[1],status,'调整'if k in MODIFIED else '保留',note,ref])
    assert len(entries)==25
    write_csv(OUT/'南段逐栋实景.csv','原编号 既有楼名 实景范围 处置 比对及限制 参考地址',entries)
    (OUT/'南段说明.md').write_text("""# 后海南段的实景核对

按《后海逐栋核对》中的北坐标小于 −690 米筛选。深圳湾一号的八座塔楼与五个附属部分另计。本表共 25 项，按原编号包含塔楼、底座、坡廊及湖岸建筑。

- 阿里中心 9 项。对照 CVU 图片 88538 至 88542，分别调整四塔悬挑与退进、南北共享底座、院内两条反向坡廊和西侧折面玻璃廊。沿用各项原有总高，塔身分段、具体坡度、不可见背面及格栅数量为估绘。
- 人才公园西南岸 1 项。照片 78265 与 78267 可见草坪周围宽白边，本次仅调整屋面，沿用原建筑外轮廓。
- 其余 15 项保留原状。喜之郎、中建钢构和海能达的楼层档案无法确定竣工立面。海能达官网联系地址和后海地块不同，不据此移植外观。逐项依据及缺口见同目录《南段逐栋实景.csv》。

照片用于辨识可见形态。楼层分段与构件尺度均未经现场量测，航拍和施工期照片也不能单独证明当前状态。
""",encoding='utf8')
    return Counter(r[2]for r in entries)


def update_tables(doc,folder):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        file=Path(folder)/name
        with file.open(encoding='utf-8-sig',newline='')as fp:table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in MODIFIED:continue
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[11:13]=rows[k][11:13]
                row[13]=links(row[13],e['revisionSources'][k])
        with file.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp).writerows(table)

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    e=doc['extras']
    assert 'photoSouth'not in e
    detail=review_rows(e)
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:shape(e['footprints'][k])for k in MODIFIED}
    paths={k:path(k,detail)for k in MODIFIED}
    for g in paths.values():
        assert any(m['name']==g or m['name'].startswith(g+'/')for m in doc['meshes']),g
    s=Scene()
    materials(s)
    ground=[tower(s,paths[k],k,plans[k],rows[k][5])for k in sorted(TOWERS)]
    for k in sorted(POD):podium(s,paths[k],plans[k],ground)
    for k in sorted(SLOPE):ramp(s,paths[k],k,plans[k])
    bridge(s,paths[GLASS],plans[GLASS])
    stats={'lawn_fraction':lakeside(s,paths[LAKE],plans[LAKE])}
    for batches in s.groups.values():
        for batch in batches.values():
            vertices=np.asarray(batch.p).reshape(-1,3)
            indices=np.asarray(batch.i).reshape(-1,3)
            pts=vertices[indices].astype(float)
            good=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)>1e-8
            batch.i=array('I',indices[good].ravel())
    tile=WORK/'photomodel.glb'
    stats['geometry']=s.save(tile)
    result=combine((doc,blob),read_glb(tile),{},replace_paths=set(paths.values()))
    assert result[0]['extras']==e
    stats['check']=inspect(*result)
    stats['scope']=register(result[0])
    stats['updated']=sorted(MODIFIED)
    result[0]['extras']['photoSouth']=stats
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
