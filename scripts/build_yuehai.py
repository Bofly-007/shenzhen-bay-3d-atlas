"""Apply the Yuehai photo revision to the 2a6b8b7 local preview, without changing stable builds."""
import argparse
from pathlib import Path
import csv
import hashlib
import json
from collections import Counter
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as ndi
import shapely as sp
from atlas2_audit import MODEL, ROOT, GRID, meshes, write_csv, data, shape
from build_directory_atlas import combine, read_glb, write_glb
from build_atlas2 import verify, TABLES
from replace_mapped_parts import crop_parts
from scene import Scene
import atlas2_sites
import yuehai_streets as st
import yuehai_facades as fac

WORK=ROOT/'dist'/'houhai-photos'
HASH='3235b758be5922694bb9f7b4dbaf9b6d7f35d32685e286053db93f15ec2e32bc'
NOTES={
    'home':'航片可见浅色外廊与分翼屋顶，阳台挑出、窗列和机房按比例估绘',
    'utility':'航片可见平顶设备区和浅色窗格，入口与层带为估绘',
    'tech':'片区航片可见围合式机电层，顶框与立面按同类楼比例估绘',
    'heng':'保持原高度和位置，参考航片表达密集横向分格和设备顶，构件尺寸估绘',
    'lenovo':'按航片表现深色幕墙和分段屋面，相邻共用部件另列，立面估绘',
    'hotel':'实拍可见窄竖框、深色层带与银色收顶，楼层分格及屋面估绘',
    'mall':'开放式商业街区，屋面退界、种植、采光带与暖金属挑檐为示意',
    'park':'弯道处按底图退让草坡，步道、树位与下穿入口按航片估绘'
}
REF={
    'home':(-1630,515),'utility':(-1630,515),'tech':(-10,1560),'heng':(-1060,-140),
    'lenovo':(-1060,-140),'mall':(-510,-62),'park':(-575,-555)
}


def reference(kind):
    if kind=='hotel':return 'https://images.skyscrapercenter.com/thumbs/101683_500x650.jpg | https://images.skyscrapercenter.com/thumbs/101684_500x650.jpg'
    x,y=REF[kind]
    lon=113.946+x/(111320*np.cos(np.radians(22.5192)))
    return f'https://www.arcgis.com/home/webmap/viewer.html?center={lon:.6f},{22.5192+y/111320:.6f}&level=18'


def audit(doc,blob,changes,target):
    # The original atlas is clipped at the map border. Use all ground road triangles,
    # including the new connection, with 1 m pixels. This checks planar continuity only.
    xmin,ymin,xmax,ymax=GRID
    def xy(x,y):return x-xmin,ymax-y
    image=Image.new('L',(xmax-xmin,ymax-ymin))
    draw=ImageDraw.Draw(image)
    outside=[]
    marks=[]
    for path,v,t in meshes(doc,blob):
        if path=='Streets/Road network' or path==st.ROAD:
            a=v[t]
            if path==st.ROAD:
                a=a[np.all(np.isclose(a[:,:,1],1.64)|np.isclose(a[:,:,1],1.65),axis=1)]
            for face in a:draw.polygon([xy(float(x),-float(z)) for x,h,z in face],fill=1)
        if path=='Streets/Road markings and furniture' and v[:,1].max()<=1.56:
            marks.append(v[t].mean(axis=1)[:,[0,2]]*[1,-1])
    occupied=np.asarray(image).astype(bool)
    components,n=ndi.label(occupied,np.ones((3,3)))
    objects=ndi.find_objects(components)
    counts=np.bincount(components.ravel())
    isolated=[]
    for k,(j,i) in enumerate(objects,1):
        if counts[k]<30 or i.start==0 or j.start==0 or i.stop==image.width or j.stop==image.height:continue
        isolated.append([int(counts[k]),i.start+xmin,ymax-j.stop,i.stop+xmin,ymax-j.start,'独立投影，核对场内道路或上下层'])
    write_csv(target/'道路独立投影.csv','近似面积m² 西m 南m 东m 北m 说明',sorted(isolated,reverse=True))
    del components
    padded=ndi.maximum_filter(occupied,5)
    tiles=Counter()
    for cloud in marks:
        for x,y in cloud:
            i,j=map(int,xy(x,y))
            if 0<=j<image.height and 0<=i<image.width and not padded[j,i]:
                tiles[(int(x//25)*25,int(y//25)*25)]+=1
    write_csv(target/'标线待核.csv','格西m 格南m 候选面数',[[*k,v] for k,v in tiles.most_common()])
    e=doc['extras']
    rows=e['cityIndex']
    targets=[]
    for r in rows:
        k=r[0]
        if not (-2750<=r[3]<=800 and -1230<=r[4]<=3100):continue
        p=shape(e['footprints'][k])
        if p.is_empty:continue
        x,y,X,Y=p.bounds
        i,j=map(int,xy(x,Y));I,J=map(int,xy(X,y))
        i=max(0,i);j=max(0,j)
        jj,ii=np.where(occupied[j:J+1,i:I+1])
        area=int(sp.contains_xy(p,xmin+ii+i+.5,ymax-jj-j-.5).sum())
        note='架空部件' if r[6]>2 else '道路交叠待查' if area>=45 and area>=p.area*.12 else ''
        kind=changes.get(k,('',''))[1]
        level=NOTES.get(kind) or ('通用立面，待逐栋照片' if r[11] in ('地图轮廓与类型化立面','补录地图轮廓与估高') else '保留既有模型')
        targets.append([k,r[1],r[3],r[4],r[5],r[6],r[11],area,note,level])
    write_csv(target/'粤海及周边逐项检查.csv','编号 名称 东m 北m 顶m 底m 原建模依据 道路交叠约m² 平面检查 本轮处理',targets)
    return {'screened':len(targets),'street_overlaps':sum(r[-2]=='道路交叠待查' for r in targets),
            'inventory_pending':sum('通用立面' in r[-1] for r in targets),'road_components':int(n),
            'isolated_projections':len(isolated),'marking_faces':sum(len(v) for v in marks),'mark_tiles':len(tiles)}


def build(source,target):
    assert source.resolve()!=target.resolve()
    assert hashlib.sha256((source/MODEL).read_bytes()).hexdigest()==HASH
    target.mkdir(parents=True,exist_ok=True)
    report=target/'粤海复核'
    report.mkdir(exist_ok=True)
    base=read_glb(source/MODEL)
    s=Scene()
    atlas2_sites.material(s)
    fac.material(s)
    stats=st.streets(s,*base)
    paths=fac.refine(s,base[0]['extras'])
    replacement={g for g,kind in paths.values() if kind!='tech'}|{st.PARK,st.WALKS}
    oldpaths={name for name,v,t in meshes(*base)}
    for g in replacement:assert any(name==g or name.startswith(g+'/') for name in oldpaths),g
    tile=WORK/'yuehai.glb'
    print(s.save(tile),flush=True)
    doc,blob=combine(base,read_glb(tile),crop_parts(*base,fac.ECO),replace_paths=replacement)
    extras=doc['extras']
    changes={**paths,**{k:(fac.MALL,'mall') for k in fac.RETAIL},'B0596':(st.G,'park')}
    catalogue={r[0]:r for r in extras['cityIndex']}
    for k,(path,style) in changes.items():
        extras['metrics'][k][4:]=['本轮参考实景或航片，细节为估绘',NOTES[style]]
        if style not in ('mall','park'):extras['revisionProjects'][k]=path
        if style=='tech':catalogue[k][11]='地图轮廓与航片参考立面'
        previous=extras['revisionSources'].get(k,'')
        extras['revisionSources'][k]=' | '.join(filter(None,[previous,reference(style)]))
    extras['yuehaiRevision']={'details':{k:v[1] for k,v in changes.items()},'roadCheck':stats}
    for ix,filename in enumerate(TABLES):
        with (source/filename).open(encoding='utf-8-sig',newline='') as f:
            header,*table=csv.reader(f)
        for row in table:
            k=row[0]
            if k not in changes:continue
            group,style=changes[k]
            if ix==0:
                row[11]=catalogue[k][11]
                row[13]+=' | '+reference(style)
                if style=='tech':row[14]=group
            else:row[8:10]=extras['metrics'][k][4:]
        with (target/filename).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([header,*table])
    write_csv(report/'重点修订.csv','编号 名称 说明 参考 模型组',
              [[i,catalogue[i][1],NOTES[t],reference(t),g] for i,(g,t) in changes.items()])
    stats.update(audit(doc,blob,changes,report))
    print(stats,flush=True)
    (report/'道路与建筑统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    write_glb(target/MODEL,doc,blob)
    new=read_glb(target/MODEL)
    verify(*new,target)
    for k,(path,kind) in paths.items():
        vs=[v[np.unique(t)] for name,v,t in meshes(*new) if name==path or name.startswith(path+'/')]
        assert vs and abs(max(float(v[:,1].max()) for v in vs)-catalogue[k][5])<.6,k
    print('Validated',len(paths),'individual towers and all index rows',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=WORK/'base')
    parser.add_argument('--target',type=Path,default=WORK/'next')
    build(**vars(parser.parse_args()))
