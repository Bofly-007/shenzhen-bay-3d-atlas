"""World Garden Yalan residences and the mixed-use Yitian Holiday Plaza."""
import math
import csv
from pathlib import Path
import numpy as np
import shapely as sp

from atlas2_audit import ROOT, MODEL, meshes, shape
from atlas2_sites import slab, rim, tree, parts, facade
from bay_blocks import rect, oval
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb, combine
from build_sites import scene, links
from city_detail import indexed, points
from one_bay import panel
from replace_mapped_parts import crop_parts, _array
from yuehai_streets import flat

BASE=ROOT/'dist/detail_area/edition'
WORK=ROOT/'dist/repair_east'
REPORT=ROOT/'全景建筑版/七图复核'
PREFIX='Buildings/Yitian and World Garden/'
IMAGE='https://www.arcgis.com/home/webmap/viewer.html?center=113.9700,22.5411&level=19&basemap=satellite'
GBA='https://huggingface.co/datasets/zhu-xlab/GBA.LoD1'
POI='https://map.baidu.com/poi/'
YALAN={
    'B0776':(1,'a2ad5a82c87e2db29222e048',(2356,2518),[(2347,2533),(2366,2554)]),
    'B0775':(2,'1844283d782ea69e16764360',(2400,2536),[(2412,2548),(2430,2527)]),
    'B0768':(3,'45bd45f8a275b3705cd4fe93',(2412,2457),[(2401,2458),(2430,2465)]),
    'B0769':(4,'74568d980f2db044dbeced90',(2359,2476),[(2348,2479),(2376,2471)]),
    'B0771':(5,'8ae15c7c2051eb8af33cba2d',(2388,2505),[(2374,2517),(2401,2504)])}
SITES={k:(f'世界花园雅兰居{n}栋',22.,POI+uid,
          '按同组楼间距、屋顶相对临近住宅的投影估高约 22 米，未实测',
          '保留折角、错位双翼和内凹处，两处楼梯间与阳台开间为估绘。')
       for k,(n,uid,_,_) in YALAN.items()}
SITES.update({
    'B0896':('益田假日广场与深圳南山益田威斯汀酒店',94.,
             links(POI+'3b4b2cd5cf0506ceb11e361a','https://www.openstreetmap.org/way/181234749',
                   'https://hotels.ctrip.com/hotels/dianping-58798915/347272.html',GBA),
             '商业裙楼参考 2020 高度栅格中位数 25.2 米，酒店按 25 层估至 94 米',
             '按航片估绘折线塔楼、东区屋顶泳池、西区玻璃顶和中央椭圆天窗。塔顶、裙楼层高与分区待核。'),
    'B0897':('益田假日广场北侧条形楼',21.1,links('https://www.openstreetmap.org/way/914215487',GBA),
             '全球建筑图集估高 21.1 米，轮廓交并比 0.99，未实测',
             '参照背街条形屋面和相邻楼群，方位暂称，使用功能待核。')})


def detach(base,plans):
    changes=crop_parts(*base,SITES)
    select=sp.union_all([plans[k].buffer(1.12) for k in SITES])
    names=set()
    for g,m,p in indexed(base):
        if g not in {'Buildings/Facade and roof survey/'+sector for sector in ('6 6','6 7','7 6')}:continue
        v=points(base,p,3)
        mask=sp.contains_xy(select,v[:,:,0],v[:,:,2]).all(1)
        if not mask.any():continue
        assert v[mask,:,1].max()<5.1
        f=_array(*base,p['indices']).reshape(-1,3)
        changes[p['indices']]=f[~mask].tobytes()
        names.add(g)
    assert len(names)>=2
    return changes


def floors(s,g,p,lo,hi,n,residential=False):
    wall=sp.orient_polygons(p.buffer(-.19,join_style='mitre'))
    slab(s,g,'ytSand' if residential else 'ytGlass',wall,lo,hi)
    dz=(hi-lo)/n
    for q in parts(wall):
        for a,b in zip(q.exterior.coords,q.exterior.coords[1:]):
            length=math.dist(a,b)
            if length<1:continue
            balcony=residential and length>7 and (b[0]-a[0])>.35*length
            for z in np.linspace(lo,hi,n,endpoint=False):
                if residential:
                    panel(s,g,'Bay2 ytGlass',a,b,z+.22*dz,z+.85*dz,.052,.055,.945)
                if balcony:
                    panel(s,g,'Bay2 ytRail',a,b,z+.32,z+1.16,.71,.02,.98)
                panel(s,g,'Bay2 frost' if residential else 'Bay2 ytIvory',a,b,z+.04,
                      z+(.32 if residential else .81),.74 if balcony else .16)
            bays=max(1,round(length/(3.5 if residential else 2.72)))
            for i in range(1,bays):
                d=(.54 if residential else .23)/length
                panel(s,g,'Bay2 ytIvory',a,b,lo,hi,.76 if balcony else .14,i/bays-d/2,i/bays+d/2)


def housing(s,k,p,h):
    g=PREFIX+k
    floors(s,g+'/Wings',p,.16,h-2.9,6,True)
    slab(s,g+'/Roof','ytIvory',p,h-2.9,h-2.56)
    flat(s,g+'/Roof','concrete',p.buffer(-.32,join_style='mitre'),h-2.5)
    rim(s,g+'/Roof',p,h-2.56,'ytSand',.34,.91)
    if k in YALAN:
        n,_,pt,centres=YALAN[k]
        assert p.distance(sp.Point(pt))<1.7
    else:
        centres=[(2577,2437),(2602,2427)]
    for x,y in centres:
        a=0 if k in YALAN else -22
        q=rect(x,y,6.84,5.7,a).intersection(p.buffer(-.96,join_style='mitre'))
        assert q.area>9
        slab(s,g+'/Stairs','ytSand',q,h-2.55,h-.32)
        slab(s,g+'/Stairs','frost',q,h-.32,h-.06)
        slab(s,g+'/Stairs','ytRoof',rect(x,y,2.64,2.48,a).intersection(q),h-.06,h)


def plaza(s,p):
    root=PREFIX+'B0896/'
    g=root+'Retail'
    lobby=p.buffer(-1.14,join_style='mitre')
    slab(s,g,'ytGlass',lobby,.21,6.25)
    facade(s,g,lobby,.42,6.25,4.1)
    slab(s,g,'ytIvory',p,6.25,6.8)
    slab(s,g,'ytSand',p,6.8,25.2)
    for a,b in zip(p.exterior.coords,p.exterior.coords[1:]):
        length=math.dist(a,b)
        panel(s,g,'Bay2 ytRail',a,b,7.2,9.4,.1)
        panel(s,g,'Bay2 ytIvory',a,b,24.25,25.32,.17)
        for i in range(1,int(length/9)):
            t=i*9/length
            panel(s,g,'Bay2 ytRoof',a,b,9.6,24.2,.11,t,min(t+.29/length,1))
    inset=p.buffer(-1.36,join_style='mitre')
    flat(s,g,'concrete',inset,25.24)
    rim(s,g,p,25.2,'frost',.36,.92)
    # The eastern hotel wraps the high court on two sides. The mapped
    # outline covers the whole centre, including the much lower western mall.
    g=root+'Westin'
    axis=sp.LineString([(2490,2391),(2504.5,2385.3),(2562.4,2401.3),(2605.4,2384.2),(2630,2329)])
    tower=sp.orient_polygons(axis.buffer(20.2,join_style='mitre',cap_style='flat').intersection(inset))
    floors(s,g,tower,25.22,90.38,20)
    slab(s,g,'ytIvory',tower,90.38,90.74)
    rim(s,g,tower,90.74,'frost',.46,1.24)
    deck=tower.buffer(-1.4,join_style='mitre')
    flat(s,g,'ytRoof',deck,90.79)
    for x,y,a in [(2539,2384,15),(2584,2382,-22),(2608,2350,-66)]:
        unit=rect(x,y,23,9,a).intersection(deck)
        assert unit.area>50
        slab(s,g,'ytIvory',unit,90.74,93.93)
        flat(s,g,'ytRail',unit.buffer(-1.16),94.)
    yard=inset.difference(tower.buffer(.72))
    g=root+'Pool and terrace'
    pool=sp.Polygon([(2529,2355),(2557,2345),(2574,2330),(2583,2336),
                     (2573,2355),(2533,2368)]).intersection(yard.buffer(-2.15))
    assert pool.area>380
    slab(s,g,'ytDeck',pool.buffer(2.16).intersection(yard),25.24,25.64)
    flat(s,g,'ytPool',pool,25.71)
    rim(s,g,pool,25.71,'frost',.31,.13)
    for x,y,a in [(2532,2334,-21),(2577,2321,-21),(2595,2345,-67)]:
        bed=rect(x,y,25,5,a).intersection(yard).difference(pool.buffer(3))
        slab(s,g,'hedge',bed,25.25,25.71)
        if bed.area>20:
            pt=bed.representative_point()
            tree(s,g,pt.x,pt.y,25.71,1.58,2)
    g=root+'Atria'
    for x,y,w,d in [(2380,2410,63,32),(2456,2378,61,14)]:
        canopy=rect(x,y,w,d,-21).intersection(yard.buffer(-1.2))
        slab(s,g,'ytRail',canopy,25.24,27.5)
        rim(s,g,canopy,27.5,'frost',.51,.48)
        flat(s,g,'ytSkylight',canopy.buffer(-.5),27.56)
        for t in np.arange(-w/2+3,w/2,3.2):
            rib=rect(x+.93358*t,y-.35837*t,.19,d,-21).intersection(canopy)
            flat(s,g,'ytIvory',rib,27.64)
    for x,y,w,d in [(2417,2397,9,10),(2491,2362,11,18),(2571,2324,6,9)]:
        q=oval(x,y,w,d,-21).intersection(yard).difference(pool.buffer(2.4))
        slab(s,g,'ytIvory',q,25.25,28.2)
        flat(s,g,'ytSkylight',q.buffer(-.83),28.23)
        for r in range(1,5):
            flat(s,g,'frost',q.buffer(-r*1.61).boundary.buffer(.096),28.34)


def apply(doc,blob):
    if 'repairEast' in doc['extras']:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    e=doc['extras']
    plans={k:sp.orient_polygons(shape(e['footprints'][k])) for k in SITES}
    assert 'B0893' not in plans
    changes=detach((doc,blob),plans)
    s=scene()
    for m,c in dict(ytSand='cebda8',ytRoof='969890',ytGlass='617881',ytIvory='e9e4d5',
                    ytRail='859295',ytPool='44bbc3',ytSkylight='abbdc5',ytDeck='c4ab89').items():
        s.mat('Bay2 '+m,c,.09,.39 if m in ('ytPool','ytGlass') else .57)
    for k,(_,h,*_) in SITES.items():
        if k=='B0896':plaza(s,plans[k])
        else:housing(s,k,plans[k],h)
    path=WORK/'east.glb'
    s.save(path)
    doc,blob=combine((doc,blob),read_glb(path),changes,replace_paths=set())
    high={}
    for g,v,f in meshes(doc,blob):
        if not g.startswith(PREFIX):continue
        k=g[len(PREFIX):].split('/')[0]
        assert np.isfinite(v).all()
        high[k]=max(high.get(k,0),float(v[f.ravel(),1].max()))
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    report=[]
    for k,(name,h,source,basis,note) in SITES.items():
        r=rows[k]
        assert 2250<r[3]<2820 and 2290<r[4]<2800 and r[5]==5 and abs(high[k]-h)<.01
        r[1],r[5]=name,h
        r[11:13]=['航片及地图位置复原','地图楼号与底脚比对' if k in YALAN else '地图位置及影像辨认']
        e['metrics'][k][3:]=[basis,'屋面及立面按航片估色',note]
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),source,IMAGE)
        e['revisionProjects'][k]=PREFIX+k
        e['evidenceGrades'][k]='地图轮廓 · 航片估绘'
        report.append([k,name,5,h,round(high[k],2),basis,note,source,IMAGE])
    with (REPORT/'白石洲东侧逐栋核对.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','名称或方位暂称','原高m','现估高m','导出最高点m','估高参考','形体与限制','位置和高度参考','航片'])
        w.writerows(report)
    e['repairEast']={'top_m':high}
    print('Yitian',high,flush=True)
    return doc,blob


def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(directory)/name
        with (path if path.exists() else BASE/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for r in table[1:]:
            k=r[0]
            if k not in SITES:continue
            r[1],r[5]=rows[k][1],str(rows[k][5])
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=rows[k][11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                r[14]=PREFIX+k
        with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(BASE/MODEL))
    update_tables(doc,WORK)
    verify(doc,blob,WORK)
