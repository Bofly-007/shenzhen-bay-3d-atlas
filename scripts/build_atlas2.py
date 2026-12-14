"""Rebuild from a pristine 1.0.2 folder. No network or external downloads required."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
import shapely as sp

from atlas2_audit import WORK, ROOT, MODEL, data, meshes, scan, shape, write_csv
from atlas2_sites import ANT, POD, COURT, material, antiya, onebay
from build_directory_atlas import combine, register, read_glb, write_glb
from one_bay import GROUP, TOWERS
from scene import Scene

BASE = 'a536a26d33f53a5478f4a6f41a6fe037f7bed047147b33b2ef8cbad415e706ec'
TABLES = ('建筑部件清单.csv','逐栋尺寸与依据.csv')
NAMES = {
    'B2390':'深圳湾科技生态园1栋-B座', 'B2494':'怡海广场-东座','B2495':'怡海广场-西座',
    'B2530':'深南花园-C座','B2667':'深圳湾科技生态园1区1期-C座','B2693':'大族科技中心南座',
    'B2719':'大冲新城花园-2栋2E座','B3022':'金迪世纪大厦-B栋','B3024':'金迪世纪大厦-A栋',
    'B2289':'香港大学深圳医院住院部-C栋','B2840':'深圳湾科技生态园一区-2栋',
}
# 0 = context or completed, 1 = includes reported construction, 2 = all design scenarios.
# Group-level rules also cover shared structures and components absent from the directory.
STAGE_ROOTS = {
    1: ['Projects/OPPO Headquarters','Projects/Tower C','Projects/CITIC Financial Center',
        'Projects/P0007 Douyin Shenzhen Research Headquarters','Projects/Yinghai',
        'Buildings/Registered eastern parcels'],
    2: [ANT,'Projects/Bay frontage','Projects/Masterplan/Illustrative offices',
        'Projects/Eastern headquarters/DJI Global Headquarters','Buildings/Registered HQ design/iCarbonX four garden bridges']
}
STAGE_CODES = {
    1:'I0100 I0104 P0005 I0140 H0301 B3030 B3028 B2629 B0825 B0826 B0823 B2769 B2768 H0101'.split(),
    2:'I0102 I0103 I0110 I0111 I0112 P0004 H0300 B2957 B2541 B3029 B2856 B2857 B2855 B1436 B2858 B2749 B2544'.split()
}


def apply_stages(doc):
    e=doc['extras']
    groups={**e['revisionProjects'],**e['hqAtlasProjects'],
            'P0006':'Projects/Eastern headquarters/DJI Global Headquarters',
            'P0007':'Projects/P0007 Douyin Shenzhen Research Headquarters'}
    levels={p:n for n,paths in STAGE_ROOTS.items() for p in paths}
    levels.update({groups[k]:n for n,codes in STAGE_CODES.items() for k in codes})
    levels.update({groups[k]:2 for k in groups if k.startswith('H056')})
    found={}
    def visit(i,prefix):
        obj=doc['nodes'][i]
        path=prefix+obj['name']
        found[path]=i
        if path in levels:
            obj.setdefault('extras',{})['atlasStage']=levels[path]
        for child in obj.get('children',()):
            visit(child,path+'/')
    for root in doc['scenes'][doc['scene']]['nodes']:
        visit(root,'')
    assert not levels.keys()-found.keys(),levels.keys()-found.keys()
    e['atlasStages']={k:max((n for path,n in levels.items() if p==path or p.startswith(path+'/')),default=0)
                      for k,p in groups.items()}
    return [(k,groups[k],n) for k,n in sorted(e['atlasStages'].items()) if n]


def assign_names(e, rows):
    points=data('houhai/city-poi-evidence.json.gz')['points']
    labels=[]
    for k,name in NAMES.items():
        p=shape(e['footprints'][k])
        matches=[(uid,sp.Point(q['xy'])) for uid,q in points.items()
                 if q['name']==name and ('内部楼栋' in q['tag'] or '写字楼' in q['tag']) and p.contains(sp.Point(q['xy']))]
        if len(matches)!=1:
            print('unconfirmed',k,name,[q for q in points.values() if q['name']==name])
            continue
        uid,pt=matches[0]
        if pt.distance(p.boundary)<2:
            continue
        others=[code for code,d in rows.items() if code!=k and d[5]>20 and
                d[7]<=pt.x<=d[9] and d[8]<=pt.y<=d[10] and shape(e['footprints'][code]).contains(pt)]
        if others:
            print('ambiguous',k,others)
            continue
        old=rows[k][1]
        assert not old or (k=='B3024' and '咖啡' in old)
        labels.append([k,name,old,uid,round(pt.distance(p.boundary),1)])
        rows[k][1]=name
        rows[k][12]='内部楼栋或办公点位落入对应轮廓'
        e['revisionSources'][k]='https://map.baidu.com/poi/'+uid
    return labels


def verify(doc,blob,folder):
    e=doc['extras']
    records={r[0]:r for r in e['cityIndex']}
    for file in TABLES:
        with (folder/file).open(encoding='utf-8-sig',newline='') as fp:
            header,*rows=csv.reader(fp)
        assert len(rows)==len(records) and {r[0] for r in rows}==records.keys()
        for row in rows:
            assert row[1]==records[row[0]][1] and float(row[5])==records[row[0]][5],row[:6]
    height={}
    inner=shape(e['footprints']['B2763']).interiors[0]
    void=sp.Polygon(inner).buffer(-.4)
    for path,xyz,faces in meshes(doc,blob):
        assert np.isfinite(xyz).all() and faces.max()<len(xyz),path
        if path.startswith(ANT+'/Unit') or path.startswith(GROUP+'/T08/'):
            key='/'.join(path.split('/')[:3])
            height[key]=max(height.get(key,0),float(xyz[:,1].max()))
        if path==POD:
            top=xyz[faces]
            cap=top[np.all(np.isclose(top[:,:,1],5.04),axis=1)]
            for tri in cap:
                assert sp.Polygon([(x,-z) for x,y,z in tri]).intersection(void).area<.01
    assert len(height)==5 and abs(height[GROUP+'/T08']-125)<.1,height
    assert all(abs(height[ANT+'/Unit '+str(n)]-104.35)<.01 for n in range(1,5))
    print('checked',len(records),'records,',sum(bool(r[1]) for r in records.values()),'named, heights',height)


def build(source,output):
    assert source.resolve()!=output.resolve()
    assert hashlib.sha256((source/MODEL).read_bytes()).hexdigest()==BASE,'1.0.2 source required'
    base=read_glb(source/MODEL)
    WORK.mkdir(exist_ok=True,parents=True)
    output.mkdir(exist_ok=True,parents=True)
    report=output/'2.0复核'
    report.mkdir(exist_ok=True)
    s=Scene()
    material(s)
    additions=antiya(s,base[0]['extras'])
    onebay(s,base[0]['extras'])
    tile=WORK/'sites.glb'
    s.save(tile)
    doc,blob=combine(base,read_glb(tile),{},replace_paths={ANT,POD,COURT})
    e=doc['extras']
    e['atlasVersion']='2.0-preview'
    appended=register(e,additions)
    for d in additions:
        e['revisionProjects'][d['id']]=d['group']
        e['revisionSources'][d['id']]=d['source']
    records={r[0]:r for r in e['cityIndex']}
    labels=assign_names(e,records)
    write_csv(report/'楼名修订.csv','编号 名称 原名称 点位UID 至外缘约m',labels)
    stages=apply_stages(doc)
    write_csv(report/'情景分组.csv','编号 名称 可见起始层 依据 模型路径',
              [(k,records[k][1],('底图','施工','方案')[n],records[k][11],path) for k,path,n in stages])
    for i,(x,y,top,floors) in enumerate(TOWERS,1):
        row=next(v for v in records.values() if v[3:5]==[x,y])
        row[5]=top
        k=row[0]
        e['metrics'][k][3]=f'T{i:02d} · 项目专模取整高度，{floors} 层'
        e['revisionProjects'][k]=GROUP+f'/T{i:02d}'
    for idx,file in enumerate(TABLES):
        with (source/file).open(encoding='utf-8-sig',newline='') as f:
            header,*rows=csv.reader(f)
        for row in rows:
            k=row[0]
            entry=records[k]
            if row[1]!=entry[1]:
                row[1]=entry[1]
                if not idx:
                    row[12]=entry[12]
                    row[13]=e['revisionSources'][k]
            if float(row[5])!=entry[5]:
                row[5]=entry[5]
            if idx and (k.startswith('I017') or k=='B2763' or e['revisionProjects'].get(k,'').startswith(GROUP+'/T')):
                row[7:10]=e['metrics'][k][3:]
        with (output/file).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([header,*rows,*appended[idx]])
    e['openParcels']=scan(doc,blob,report)
    e['streetAtlas']=data('houhai/street-labels.json')
    write_glb(output/MODEL,doc,blob)
    verify(*read_glb(output/MODEL),output)
    print('POIs',len(labels),'scenario entries',len(stages))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=ROOT.parent/'备份-1.0.2-20261213'/'全景建筑版')
    parser.add_argument('--output',type=Path,default=WORK/'preview')
    build(**vars(parser.parse_args()))
