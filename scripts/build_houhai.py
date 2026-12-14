"""Build the Houhai follow-up from the preserved 708ea55 preview."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import shapely as sp

from atlas2_audit import MODEL, ROOT, data, meshes, shape, write_csv
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb, register, write_glb
from replace_mapped_parts import crop_parts
from scene import Scene
import atlas2_sites
import houhai_blocks as blocks
import houhai_walks as walks
import yuehai_facades
from yuehai_streets import surface

WORK=ROOT/'dist'/'crossings'
HASH='11dcfe2341f05974eecc1e8b28af24e4c9ae7cd0812c02bd9bde03aa3791761c'
PARCELS={
    'Q014':'乐信北侧可辨四栋低层楼和邻近施工场地。位置与高度估绘，名称按方位暂定。',
    'Q322':'乐信与万象城之间保留通道和绿化。高楼遮挡，铺地及树位为示意。',
    'Q039':'可辨临时屋面和庭院。保留落客空间，影像有高楼遮挡，未确认新塔楼。',
    'Q110':'既有低层部件保留。临建与施工场地按影像时点示意，当前进度待核。'
}


def source(x,y):
    lon=113.946+x/(111320*math.cos(math.radians(22.5192)))
    return f'https://www.arcgis.com/home/webmap/viewer.html?center={lon:.6f},{22.5192+y/111320:.6f}&level=19&basemap=satellite'


def check_export(folder,stats,projects):
    doc,blob=read_glb(folder/MODEL)
    verify(doc,blob,folder)
    e=doc['extras']
    index={r[0]:r for r in e['cityIndex']}
    assert len(index)==len(e['cityIndex'])==len(e['footprints'])==5590
    groups={e['revisionProjects'][k]:k for k in projects}
    highest={}
    sample,_=walks.walk_sampler((doc,blob))
    joins=0
    for path,v,t in meshes(doc,blob):
        for group,k in groups.items():
            if path==group or path.startswith(group+'/'):
                highest[k]=max(highest.get(k,0),float(v[t,1].max()))
        assert path!=walks.PROM
        if path==walks.PROM+'/Park/Deck':
            for x,y,h in stats['park_join']['end']:
                a,b,c=v[np.argmin(np.linalg.norm(v-[x,h,-y],axis=1))]
                assert math.dist([x,h,-y],[a,b,c])<.001 and abs(b-sample((a,-c)))<.001
                joins+=1
        if path in ('Buildings/Map inventory/B2821 深圳保利剧院','Buildings/Map inventory/B2540 阳光金融大厦'):
            raise AssertionError(path)
    assert joins==2 and highest.keys()==set(projects)
    for k,h in highest.items():
        assert abs(h-index[k][5])<.35,(k,h)
    assert len(e['openParcels'])==409 and sum('review' in r for r in e['openParcels'])==4
    print('Checked joined park walk, 14 groups and four parcel notes',flush=True)


def build(source_dir,target):
    assert target.resolve()!=source_dir.resolve()
    assert hashlib.sha256((source_dir/MODEL).read_bytes()).hexdigest()==HASH
    report=target/'后海复核'
    report.mkdir(exist_ok=True,parents=True)
    base=read_glb(source_dir/MODEL)
    e=base[0]['extras']
    plans={k:sp.orient_polygons(shape(e['footprints'][k])) for k in blocks.CHANGES}
    s=Scene()
    atlas2_sites.material(s)
    yuehai_facades.material(s)
    blocks.materials(s)
    roads=surface(data('osm/district-refined.json.gz'),'road',(-1720,-390,-470,587))
    stats=walks.build(s,base,roads)
    blocks.theatre(s,plans['B2821'],roads)
    blocks.retail(s,plans,roads)
    poi=data('houhai/city-poi-evidence.json.gz')['points']['02bfb4f01f3a868895ca076a']
    additions=blocks.lexin(s,roads,e,source(-707,57),source(-615,128),poi)
    blocks.finance(s,plans,roads,e)
    tile=target.parent/'houhai-sites.glb'
    print(s.save(tile),stats,flush=True)
    named={'Buildings/Map inventory/B2540 阳光金融大厦','Buildings/Map inventory/B2821 深圳保利剧院'}
    doc,blob=combine(base,read_glb(tile),crop_parts(*base,blocks.CHANGES),replace_paths=named|{walks.PROM})
    walks.clear_fixtures(doc,blob)
    e=doc['extras']
    more=register(e,additions)
    catalogue={r[0]:r for r in e['cityIndex']}
    changes=dict(blocks.CHANGES)
    changes.update({d['id']:(d['name'],d['group'],d['exterior']) for d in additions})
    evidence=[]
    for k,(name,g,note) in changes.items():
        row=catalogue[k]
        ref=source(*row[3:5]) if k in blocks.CHANGES else next(d['source'] for d in additions if d['id']==k)
        if k in blocks.CHANGES:
            old=row[1]
            row[1]=name
            row[11]='地图轮廓与航片参考立面'
            e['metrics'][k][4:]=['航片参考，构件估绘'+('，名称按方位暂定' if not old else ''),note]
        e['revisionProjects'][k]=g
        e['revisionSources'][k]=' | '.join(filter(None,[e['revisionSources'].get(k),ref]))
        evidence.append([k,name,row[5],note,e['metrics'][k][4],ref,g])
    for i,file in enumerate(TABLES):
        with (source_dir/file).open(encoding='utf-8-sig',newline='') as fp:
            head,*table=csv.reader(fp)
        for row in table:
            k=row[0]
            if k not in blocks.CHANGES:
                continue
            row[1]=catalogue[k][1]
            if i==0:
                row[11]=catalogue[k][11]
                row[13]=' | '.join(filter(None,[row[13],e['revisionSources'][k]]))
                row[14]=e['revisionProjects'][k]
            else:
                row[8:10]=e['metrics'][k][4:]
        with (target/file).open('w',encoding='utf-8-sig',newline='') as fp:
            csv.writer(fp).writerows([head,*table,*more[i]])
    for r in e['openParcels']:
        if r['id'] in PARCELS:
            r['review']=PARCELS[r['id']]
            evidence.append([r['id'],'历史候选点','',r['review'],'影像时点，日期待核',source(r['e'],r['n']),blocks.PLAZAS])
    evidence.extend([
        ['Park','文化广场步桥','','桥头与步道三角面衔接','坡度和构造估绘',source(-539,-285),walks.PROM],
        ['West','万象城西连桥','','两端与商业楼接合','构造估绘',source(-632,-216),walks.PROM],
        ['Shopping','商业街区连廊','','连接西平台和东侧商业楼','线路与标高估绘',source(-1430,133),walks.RETAIL]])
    write_csv(report/'地块与建筑依据.csv','编号 名称 顶高m 处理 依据 参考位置 模型组',evidence)
    stats.update(inventory=len(catalogue),revised=list(blocks.CHANGES),added=[d['id'] for d in additions])
    e['houhaiRevision']=stats
    (report/'桥梁检查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    write_glb(target/MODEL,doc,blob)
    check_export(target,stats,changes)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source-dir',type=Path,default=WORK/'base')
    parser.add_argument('--target',type=Path,default=WORK/'next')
    build(**vars(parser.parse_args()))
