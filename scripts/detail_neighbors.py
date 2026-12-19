"""Six height and roof corrections west of Dachong. GBA heights are estimates."""
import csv
import math
from pathlib import Path
import numpy as np
import shapely as sp
from shapely.geometry import box
from atlas2_audit import ROOT, MODEL, shape, meshes
from atlas2_sites import slab, rim, facade
from bay_blocks import rect
from build_sites import scene, trim, links
from build_directory_atlas import read_glb, combine
from build_atlas2 import TABLES
from replace_mapped_parts import crop_parts
from one_bay import panel
from yuehai_streets import flat

WORK=ROOT/'dist/detail_neighbors'
REPORT=ROOT/'全景建筑版/精细复核'
GROUP='Buildings/Dachong western blocks/'
PHOTO='https://www.arcgis.com/home/webmap/viewer.html?center=113.94491,22.54472&level=19&basemap=satellite'
DATA='https://huggingface.co/datasets/zhu-xlab/GBA.LoD1'
# OSM id, IoU, source estimate, local name, features visible in the 2_0 aerial.
SITES={
    'B0691':(489349776,.98,84.1,'朗景园南排住宅','连体长楼，南面三处外凸，北侧分段楼梯间及浅色阳台'),
    'B0693':(533679813,.98,70.7,'朗景园北侧住宅','双翼短板楼，南侧前后错位，两翼分开布置设备间'),
    'B0692':(489349775,.99,84.8,'大冲西侧转角楼','L 形裙楼、东南角方形高塔，裙房西端为屋面设备区'),
    'B0696':(489405930,.98,42.,'大冲西侧南排办公楼','屋面东部长条深色板区，西侧浅色设备架'),
    'B0697':(489405931,.98,46.7,'大冲西侧中排办公楼','中东段浅色长顶棚，西端低屋面与设备'),
    'B0698':(489405929,.99,41.4,'大冲西侧北排办公楼','东西两段升高，中央下沉屋面及纵长顶棚'),
}
IDS=set(SITES)


def body(s,g,p,z,h,n,housing=False):
    wall=sp.orient_polygons(p.buffer(-.18,join_style='mitre'))
    slab(s,g+'/Glazing','vsea' if not housing else 'vblue',wall,z,h)
    slab(s,g+'/Cap','vwhite',p,h,h+.32)
    rim(s,g+'/Cap',p,h+.32,'vstone',.34,.76)
    flat(s,g+'/Deck','vgrit',p.buffer(-.41,join_style='mitre'),h+.36)
    step=(h-z)/n
    for a,b in zip(wall.exterior.coords,wall.exterior.coords[1:]):
        length=math.dist(a,b)
        if length<.32:continue
        southern=b[0]-a[0]>8
        for j in range(n):
            hi=z+(j+1)*step
            panel(s,g+'/Sills','Bay2 vwhite',a,b,hi-step*.30,hi,.08)
            if southern and housing:
                panel(s,g+'/Balconies','Bay2 vstone',a,b,hi-.32,hi-.06,.52)
                panel(s,g+'/Balconies','Bay2 vblue',a,b,hi-step*.34,hi-.35,.49,.11,.9)
        count=max(1,round(length/(2.7 if housing else 1.75)))
        for j in range(count):
            strong=j%(3 if housing else 5)==0
            panel(s,g+'/Piers','Bay2 vwhite' if strong else 'Bay2 vsteel',
                  a,b,z,h,.29 if strong else .11,j/count,min(1,j/count+(.41 if strong else .105)/length))


def vent(s,g,p,lo,hi,colour='vsteel'):
    slab(s,g+'/Roof rooms',colour,p,lo,hi-.24)
    slab(s,g+'/Roof rooms','vstone',p,hi-.24,hi-.15)
    rim(s,g+'/Roof rooms',p,hi-.15,'vwhite',.17,.15)
    flat(s,g+'/Roof rooms','vgrit',p.buffer(-.28),hi-.114)


def arrays(s,g,x,y,w,d,z,light=False):
    slab(s,g+'/Plant screen','vsteel' if light else 'vshade',rect(x,y,w,d),z,z+.56)
    for delta in np.arange(-w/2+.6,w/2,1.5):
        s.box(g+'/Plant screen','Bay2 vwhite' if light else 'Bay2 vsteel',x+delta,y,z+.55,.14,d,.085)
    for delta in np.arange(-d/2+1.6,d/2,3):
        s.box(g+'/Plant screen','Bay2 vsteel',x,y+delta,z+.56,w,.12,.11)


def rebuild(s,k,p,h):
    g=GROUP+k
    # Retain the original irregular footprint, recess the glazed lobby.
    lobby=p.buffer(-.79,join_style='mitre')
    slab(s,g+'/Entry','vshade',lobby,.16,4.81)
    facade(s,g+'/Entry',lobby,.47,4.81,3.3)
    slab(s,g+'/Entry','vwhite',p,4.81,5.2)
    if k in ('B0691','B0693'):
        body(s,g,p,5.2,h-4.2,23 if k=='B0691' else 19,True)
        centers=[(-62,2752),(-34,2753),(-10,2754),(15,2755)] if k=='B0691' else [(-62,2806),(-36,2806)]
        for x,y in centers:
            vent(s,g,rect(x,y,11,7),h-3.84,h)
            arrays(s,g,x,y-5,9,2,h-3.84)
    elif k=='B0692':
        body(s,g,p,5.2,22.5,4)
        tower=box(-174.8,2744,-146.7,2776.8)
        body(s,g,tower,22.93,h-5.32,13)
        vent(s,g,rect(-160.8,2761,13,14),h-4.96,h)
        for x in (-171.5,-150):
            arrays(s,g,x,2760,4.6,26,h-4.96)
        arrays(s,g,-213,2759,9.5,29,22.87)
        arrays(s,g,-159.6,2813,23,12,22.87,True)
        for y in np.arange(2746,2775,4.6):
            s.box(g+'/Corner fins','Bay2 vstone',-146.45,y,23,.48,.33,h-28.2)
    elif k=='B0698':
        body(s,g,p,5.2,29.4,6)
        for x in (-213,-154):
            body(s,g,rect(x,2975,21.8,31.8),29.8,h-3,2)
            vent(s,g,rect(x,2978,12.5,18),h-2.6,h)
            arrays(s,g,x,2964,16,6,h-2.6)
        slab(s,g+'/Inset garden','hedge',rect(-183.4,2975,35,27),29.77,30.05)
        slab(s,g+'/Light well','vblue',rect(-183,2976,24,8),30.05,32.65)
        rim(s,g+'/Light well',rect(-183,2976,24,8),32.65,'vwhite',.3,.31)
    else:
        body(s,g,p,5.2,h-3.6,9 if k=='B0696' else 10)
        if k=='B0696':
            vent(s,g,rect(-204,2876,16,18),h-3.24,h-.67)
            arrays(s,g,-170,2880,43,12,h-3.24)
            arrays(s,g,-204,2876,11,14,h-.67,True)
        else:
            vent(s,g,rect(-174,2925,53,19),h-3.24,h-.67)
            arrays(s,g,-173,2928,49,7,h-.67,True)
            arrays(s,g,-211,2925,10,13,h-3.24)


def apply(doc,blob):
    if 'detailNeighbors' in doc['extras']:return doc,blob
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    e=doc['extras']
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    change=crop_parts(doc,blob,IDS)
    trim((doc,blob),plans,rows,change,IDS)
    s=scene()
    for m,c in dict(vsea='657f89',vblue='899eaa',vwhite='eeeae1',vshade='425364',
                    vstone='c5bdad',vsteel='a8b6ba',vgrit='a89d90').items():
        s.mat('Bay2 '+m,c,.08,.55)
    for k,(_,_,h,_,_) in SITES.items():rebuild(s,k,plans[k],h)
    path=WORK/'dachong.glb'
    tile=s.save(path)
    doc,blob=combine((doc,blob),read_glb(path),change,replace_paths=set())
    high={}
    for group,v,f in meshes(doc,blob):
        if not group.startswith(GROUP):continue
        code=group[len(GROUP):].split('/')[0]
        assert np.isfinite(v).all()
        high[code]=max(high.get(code,0),float(v[f.ravel(),1].max()))
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    report=[]
    for k,(oid,iou,h,name,note) in SITES.items():
        r=rows[k]
        assert r[5]==5 and abs(high[k]-h)<.04,(k,r[5],high[k])
        r[1],r[5]=name,h
        r[11:13]=['世界影像与全球建筑图集对照','按道路、邻楼和航片相对位置标识，楼号待核']
        e['metrics'][k][3:]=[f'全球建筑图集估高 {h:g} 米，轮廓交并比 {iou:.2f}，未实测',
                              note,'楼层、开间、屋面设备及高低分界参照影像估绘，非竣工测量。']
        e['revisionProjects'][k]=GROUP+k
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),PHOTO,DATA,
                                      'https://www.openstreetmap.org/way/'+str(oid))
        e['evidenceGrades'][k]='轮廓配对 · 航片估绘'
        report.append([k,name,oid,iou,5,h,round(high[k],2),note,PHOTO,DATA])
    with (REPORT/'大冲西侧逐栋核对.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['编号','方位名称','OSM编号','轮廓交并比','原高度m','估高m','导出最高点m','形体和屋顶估绘','影像','估高数据'])
        w.writerows(report)
    e['detailNeighbors']={'parts':len(IDS),'tile':tile}
    print('Dachong West',high,flush=True)
    return doc,blob


def update_tables(doc,directory):
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(TABLES):
        path=Path(directory)/name
        with (path if path.exists() else ROOT/'全景建筑版'/name).open(encoding='utf-8-sig',newline='') as fp:
            table=list(csv.reader(fp))
        for row in table[1:]:
            k=row[0]
            if k not in IDS:continue
            r=rows[k]
            row[1],row[5]=r[1],str(r[5])
            if i:row[7:10]=e['metrics'][k][3:]
            else:
                row[11:13]=r[11:13]
                row[13]=links(row[13],e['revisionSources'][k])
                row[14]=GROUP+k
        with path.open('w',encoding='utf-8-sig',newline='')as fp:csv.writer(fp).writerows(table)


if __name__=='__main__':
    doc,blob=apply(*read_glb(ROOT/'全景建筑版'/MODEL))
    update_tables(doc,WORK)
