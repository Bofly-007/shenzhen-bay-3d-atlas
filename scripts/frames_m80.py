"""Frame one. Rework M80 roof steps and the three separate headquarters plots."""
import csv,math
from pathlib import Path
import numpy as np
import shapely as sp
from shapely.affinity import rotate,scale
from atlas2_audit import ROOT,MODEL,meshes,shape
from atlas2_sites import slab,rim,tree,facade,parts
from bay_blocks import rect,oval
from build_atlas2 import TABLES,verify
from build_directory_atlas import read_glb,combine
from build_sites import scene,links,trim
from replace_mapped_parts import crop_parts
from one_bay import panel
import m80_campus as m
import douyin_parcel as d
import rong_museum as r

BASE=ROOT/'dist/repair/edition'
WORK=ROOT/'dist/frames/m80'
REPORT=ROOT/'全景建筑版/五图重建'
INFO={
 'I0110':'保留公寓双翼底脚，西翼低屋面避让东翼。重做阳台挑板、内凹层、退台花园与屋顶格栅。',
 'I0111':'保留酒店主体及南端低层花园连接段。重做客房幕墙分格、南侧花园露台和顶层围护。',
 'I0112':'保留办公楼斜交两翼与高低差，按两翼分别处理设备层、幕墙折角、遮阳和屋面通道。',
 'I0100':'保留五亭悬挂管幕和中央天井。修整三处花岛、天井栏杆及高低亭屋顶机房。',
 'B1446':'按地图折线重做东侧平台，避让公寓及酒店落地部分。雨棚、檐线和花池为估绘，正式用途待核。',
 'P0007':'保留三地块、架空步道与银白色分栋。分别重做内收花园屋面和八道退台栏杆。'}
COLORS={'mglass':'7c939b','mhotel':'93a7a6','mshade':'485e63','mfin':'d1d8d3','mbronze':'ba9d7a',
        'mroof':'b6b7ae','msteel':'98a5a1','mmesh':'6f8082','msand':'dacdb6','msilver':'e1e6e1'}


def rail(s,g,line,z,h=.99,mat='mfin'):
    for a,b in zip(line.coords,line.coords[1:]):
        length=math.dist(a,b)
        if length<.08:continue
        for level in (.34,h):
            s.rod(g,'Bay2 '+mat,(*a,z+level),(*b,z+level),.043,4)
        n=math.ceil(length/2.5)
        for i in range(n):
            x,y=d.interpolate(a,b,i/n)
            s.rod(g,'Bay2 '+mat,(x,y,z),(x,y,z+h),.05,4)


def grille(s,g,p,z,h,angle,mat='msteel'):
    # Low screened service enclosures. Keep all fins inside the roof line.
    slab(s,g,'mmesh',p,z,h-.13)
    rim(s,g,p,h-.13,mat,.29,.13)
    x,y=p.centroid.coords[0]
    for i in range(-18,19):
        bar=rect(x,y+i*.7,32,.2)
        q=rotate(bar,angle,(x,y)).intersection(p.buffer(-.29,join_style='mitre'))
        slab(s,g,mat,q,h-.13,h-.018)
    for i in range(1,5):
        t=z+(h-z-.17)*i/5
        rim(s,g,p.buffer(.075,join_style='mitre'),t,mat,.09,.062)


def museum(s,g,old):
    old.add(g+'/Roof garden / Trees')
    for i,(cx,cy,rx,ry,h) in enumerate(r.PAVILIONS):
        if i<3:
            bed=sp.Point(cx,cy).buffer(4.30,quad_segs=12)
            rim(s,g+'/Garden island borders',bed.buffer(.24,quad_segs=2),21.7,'msand',.25,.32)
            for j in range(3):
                a=j*2.38+i*.57
                x,y=cx+2.3*math.cos(a),cy+2.3*math.sin(a)
                tree(s,g+'/Low garden canopy',x,y,21.85,.7+.07*j,i+j)
        else:
            old.add(g+'/Pavilion '+str(i+1)+'/Roof enclosure')
            p=rect(cx,cy,11 if h>40 else 8.5,9.5 if h>40 else 7,-14)
            grille(s,g+'/Upper service courts',p,h-2.4,h,-14,'mbronze')
            rim(s,g+'/Roof paving border',p.buffer(1.2,quad_segs=3),h-2.4,'msand',.8,.06)
    rail(s,g+'/Oculus guard',sp.Point(-819,-351).buffer(4.8,quad_segs=9).exterior,21.7,1.12,'mbronze')


def glass(s,g,p,lo,hi,pitch,finish,spacing,offset=.38):
    q=p.buffer(-offset,join_style='mitre')
    slab(s,g+'/Vision panels',finish,q,lo,hi-.33)
    n=max(1,round((hi-lo)/spacing))
    for j in range(1,n):
        z=lo+(hi-lo)*j/n
        if z<16:slab(s,g+'/Sunshades','mfin',p,z-.15,z+.09)
    slab(s,g+'/Upper deck','msteel',p,hi-.33,hi)
    for region in parts(q):
        for a,b in zip(region.exterior.coords,region.exterior.coords[1:]):
            length=math.dist(a,b)
            if length<.25:continue
            cnt=max(1,round(length/(pitch*.74)))
            for i in range(cnt):
                t=i/cnt
                panel(s,g+'/Mullions','Bay2 mfin',a,b,lo,hi-.33,.055,t,min(1,t+.135/length))
                if length>2 and finish!='mshade':
                    x,y=d.interpolate(a,b,t)
                    dx,dy=(b[1]-a[1])/length,(a[0]-b[0])/length
                    v=(x+.29*dx,y+.29*dy)
                    panel(s,g+'/Fins','Bay2 mfin',(x,y),v,lo,hi-.33)
                    s.rod(g+'/Fins','Bay2 msilver',(*v,lo),(*v,hi-.33),.092,4)
            if length>6:
                for j in range(1,n):
                    z=lo+(hi-lo)*j/n
                    panel(s,g+'/Spandrel','Bay2 mshade',a,b,z-.35,z-.16,.03)


def garden(s,g,area,z,rad=.65):
    # Beds follow the inside edge, keeping a continuous walking aisle.
    inner=area.buffer(-1.35,join_style='mitre')
    bed=inner.difference(inner.buffer(-2.1,join_style='mitre'))
    slab(s,g,'hedge',bed,z,z+.27)
    for i,p in enumerate(parts(bed.buffer(-.73,join_style='mitre'))):
        if p.area<2:continue
        line=p.exterior
        for j in range(math.ceil(line.length/12)):
            a=line.interpolate(j*6+1.5)
            tree(s,g,a.x,a.y,z+.27,rad-.07*(j%3),j+i)


def campus(s,groups,podium,old):
    a=m.round_plan(m.T1_WEST)
    b=m.round_plan(m.T1_EAST,2.8)
    hotel=m.round_plan(m.T2_MAIN,2.8)
    balcony=m.round_plan(m.T2_GARDEN,2)
    offices=m.round_plan(m.T3_BASE,1.65)
    west=rotate(sp.box(-1010,-390,-803,-125),-14,(-803,-265))
    east=offices.difference(west)
    partspec=[
        ('I0110','West wing',a.difference(b),49,18,77,'mglass',2.25),
        ('I0110','East wing',b,75,49,76,'mglass',2.25),
        ('I0111','Hotel',hotel,75,45,-14,'mhotel',2.9),
        ('I0111','South terrace',balcony,18,None,-24,'mhotel',2.9),
        ('I0112','West wing',offices.intersection(west),95,37,76,'mglass',1.95),
        ('I0112','East wing',east,78,30,61,'mglass',1.95)]
    for k,wing,foot,h,cut,angle,finish,pitch in partspec:
        g=groups[k]+'/'+wing
        old.add(g)
        roof=h-2.05
        if cut:
            glass(s,g+'/Lower tower',foot,.35,cut,pitch,finish,3.8,.6 if k=='I0110' else .34)
            top=scale(foot,.955,.955,origin='centroid')
            glass(s,g+'/Recessed storey',top,cut,cut+2.6,3.4,'mshade',3,1.13)
            for side in parts(foot.buffer(-.28,join_style='mitre')):
                rail(s,g+'/Balcony guard',side.exterior,cut)
            glass(s,g+'/Upper tower',top,cut+2.6,roof,pitch,finish,3.8,.6 if k=='I0110' else .34)
        else:
            glass(s,g+'/Garden rooms',foot,.35,roof,pitch,finish,3.8)
            top=foot
        rim(s,g+'/Crown',top,roof,'mfin',.32,1.87)
        rim(s,g+'/Coping',top,roof+1.87,'msilver',.36,.18)
        safe=top.buffer(-.45,join_style='mitre')
        slab(s,g+'/Roof paving','msand' if k!='I0112' else 'mroof',safe,roof,roof+.06)
        if cut:
            x,y=safe.centroid.coords[0]
            p=rect(x,y,18 if k=='I0112' else 13.2,7.3,angle).intersection(safe.buffer(-2))
            grille(s,g+'/Screened core',p,roof+.06,h-.1,angle)
            safe=safe.difference(p.buffer(.85,join_style='mitre'))
        if k!='I0112':
            garden(s,g+'/Terrace beds',safe,roof+.06,.64)
        else:
            rim(s,g+'/Inspection route',safe.buffer(-1,join_style='mitre'),roof+.06,'msand',.96,.055)
    # The shared podium is a separate map part. Retain only the exposed area
    # so it does not draw a second set of shop fronts through the apartments.
    g=groups['B1446']
    towers=sp.union_all([a,b,hotel,balcony,offices])
    foot=podium.difference(towers)
    assert foot.intersection(towers).area<.001
    slab(s,g+'/Shopfront','mshade',foot,.28,7.59)
    facade(s,g+'/Arcade',foot,.45,7.52,2.75)
    slab(s,g+'/Fascia','mfin',foot,7.59,7.93)
    rim(s,g+'/Upper edge',foot,7.93,'msand',.28,1.07)
    band=podium.difference(podium.buffer(-.72)).difference(towers)
    slab(s,g+'/Window heads','msteel',band,4.27,4.55)
    garden(s,g+'/Podium planting',foot,7.93,.3)
    # Keep the existing raised circuit. Two shorter links express the upper
    # and lower levels on the campus section. Their curves are interpretive.
    barrier=towers.union(r.mapped_outline())
    for name,z,line in [
        ('Lower walk',6.2,[(-795,-275),(-794,-293),(-802,-308),(-818,-315),(-826,-340)]),
        ('Upper walk',16.1,[(-708,-302),(-718,-321),(-746,-326),(-756,-338),(-738,-362)])]:
        g='Landscape/M80 central oasis/'+name
        walk=sp.LineString(line).buffer(2.55,quad_segs=3).difference(barrier.buffer(-.62))
        slab(s,g,'msteel',walk,z-.82,z)
        slab(s,g,'msand',walk.buffer(-.08,join_style='mitre'),z,z+.08)
        edge=walk.difference(walk.buffer(-.22,join_style='mitre')).difference(barrier.buffer(.86))
        slab(s,g,'mfin',edge,z+.08,z+1.14)
        for x,y in line[1:-1]:
            if barrier.distance(sp.Point(x,y))>1.:
                s.rod(g,'Bay2 msteel',(x,y,.29),(x,y,z-.82),.49,8)
    return round(podium.area-foot.area,2)

def headquarters(s,old):
    for plot,h in d.TOWERS:
        g=d.GROUP+'/'+plot
        old.update([g+'/Roof rim',g+'/Roof planting'])
        def at(u,v):
            if plot=='K04':u=1-u
            elif plot=='K05':v=1-v
            else:u,v=1-u,1-v
            return d.site_point(plot,u,v)
        # Exact projection of the folded glazing at its upper edge.
        p=sp.Polygon([at(*q) for q in [(.14,.14),(.81,.09),(.92,.87),(.72,.92),
                     (.62,.81),(.72,.37),(.54,.33),(.38,.78),(.28,.92),(.085,.84)]])
        z=h-2.23
        slab(s,g+'/Roof court','msand',p.buffer(-.01,join_style='mitre'),z-.32,z)
        inner=p.buffer(-.018,join_style='mitre')
        rim(s,g+'/Crown return',inner,z,'msteel',.34,2.04)
        rim(s,g+'/Crown coping',p.buffer(.14,join_style='mitre'),h-.19,'msilver',.68,.19)
        safe=p.buffer(-.62,join_style='mitre')
        core=sp.Polygon([at(*q)for q in [(.225,.24),(.354,.225),(.346,.47),(.226,.535)]])
        grille(s,g+'/Screened plant',core.intersection(safe),z,h-.12,0)
        garden(s,g+'/Upper garden',safe.difference(core.buffer(.6,join_style='mitre')),z,.72)
        for ratio in [.075,.16,.265,.39,.53,.68,.82,.955]:
            v=.78-.33*ratio
            # The rail follows the outer, three-segment edge of the installed
            # balcony, where it is open to the planted pedestrian junction.
            edge=sp.LineString([at(*q)for q in [(.74,v-.04),(.60,v+.07),(.45,v+.1),(.34,v+.02)]])
            rail(s,g+'/Garden guards',edge,h*ratio,1.13,'msilver')


def apply(doc,blob):
    e=doc['extras']
    if 'framesM80' in e:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    groups={k:e['revisionProjects'].get(k) for k in INFO}
    groups.update(P0007=d.GROUP,B1446='Buildings/M80 eastern podium/B1446')
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    changes=crop_parts(doc,blob,['B1446'])
    trim((doc,blob),plans,rows,changes,['B1446'])
    old=set()
    s=scene()
    for k,c in COLORS.items():s.mat('Bay2 '+k,c,.14,.49)
    area=campus(s,groups,plans['B1446'],old)
    museum(s,groups['I0100'],old)
    headquarters(s,old)
    s.save(WORK/'m80.glb')
    tile=read_glb(WORK/'m80.glb')
    high={};triangles={k:0 for k in INFO}
    bridges=0
    for p,v,f in meshes(*tile):
        if p.startswith('Landscape/M80 central oasis/'):
            bridges+=len(f)
            assert np.isfinite(v).all()
            continue
        k=next(k for k,g in groups.items() if p.startswith(g+'/'))
        assert np.isfinite(v).all()
        high[k]=max(high.get(k,0),float(v[f.ravel(),1].max()))
        triangles[k]+=len(f)
    for k in INFO:assert abs(high[k]-rows[k][5])<.07,(k,high[k])
    doc,blob=combine((doc,blob),tile,changes,replace_paths=old)
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    rows['B1446'][1]='后海 M80 东侧低层平台'
    rows['B1446'][11:13]=['地图轮廓与方案参照','依位置暂称，正式用途待核']
    report=[]
    for k,desc in INFO.items():
        row=rows[k]
        e['revisionProjects'][k]=groups[k]
        sources=links(d.SOURCE,d.DESIGN) if k=='P0007' else links(m.SOURCE,m.IMAGE)
        sources=links(e['revisionSources'].get(k,''),sources)
        e['revisionSources'][k]=sources
        e['evidenceGrades'][k]='设计方案 · 细节估绘' if k!='B1446' else '地图底脚 · 位置暂称'
        metrics=e['metrics'][k]
        metrics[5]=desc+' 幕墙、设备、绿化和开间尺寸为估绘。'
        if k=='B1446':metrics[4]='按地图层数换算，建模上缘 9 米'
        report.append([k,row[1],row[5],metrics[3],desc,triangles[k],round(high[k],2),sources])
    with (REPORT/'图一M80逐栋核对.csv').open('w',encoding='utf-8-sig',newline='')as fp:
        w=csv.writer(fp)
        w.writerow(['编号','楼名或方位','沿用高度m','高度依据','模型处理 · 局部构件均估绘','新增三角面','新增网格最高点m','来源'])
        w.writerows(report)
    e['framesM80']={'parts':len(INFO),'triangles':sum(triangles.values())+bridges,'bridges':bridges,'podiumOverlapM2':area}
    print('M80',e['framesM80'],high,flush=True)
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
            if k not in INFO:continue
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
