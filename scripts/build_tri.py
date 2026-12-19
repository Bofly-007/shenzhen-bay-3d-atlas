"""Combine the Baidu block, the HQ garden and DJI, and Binhai tunnel approaches."""
import csv
import hashlib
import json
import subprocess
import numpy as np

from build_atlas2 import TABLES, verify
from atlas2_audit import ROOT, MODEL, meshes
from build_directory_atlas import combine, read_glb, write_glb
from scene import Scene
import build_four
import tri_axis, tri_baidu, tri_garden, tri_north, tri_portal
import dji_atlas as dj

BASE=ROOT/'dist/four/edition'
WORK=ROOT/'dist/tri'
DEST=WORK/'edition'
ANNEX=['百度东塔南侧裙房','百度西塔东侧裙房','百度东塔西北侧基座','荣超总部中心西南附楼',
       '荣超总部中心东附楼','荣超总部中心北侧附楼']
SOURCES=['https://toutiao.szhome.com/detail/392228.html',
         'https://www.archiposition.com/items/e6784baa59',
         'https://landchina.mnr.gov.cn/land/crgg/gpgg/202504/t20250428_9317772.htm']


def update(e,detail):
    rows={r[0]:r for r in e['cityIndex']}
    for i,name in enumerate(ANNEX,1489):
        r=rows['B'+str(i)]
        if not r[1]:r[1]=name
    for k,v in detail.items():
        rows[k][11:13]=['按实景及航片重建','项目照片与屋顶航片，局部估绘']
        e['metrics'][k][4:6]=[v['roof'],v['description']+v['estimate']]
        e['evidenceGrades'][k]='实拍及航片核对，局部估绘'
        links=[*v['sources'],*e['revisionSources'][k].split(' | ')]
        e['revisionSources'][k]=' | '.join(dict.fromkeys(links))
    e['metrics']['P0006'][4:6]=[
        '主体 249.88 米，最高构架另标 299.500。两翼按同一截面和塔冠标高建模。',
        '双翼 55 层，裙房 8 层高 38.38 米。基底面积取公示指标。幕墙、挑台、塔冠和构件衔接依方案估绘。']
    for file in TABLES:
        with (BASE/file).open(encoding='utf-8-sig',newline='') as f, (DEST/file).open(
                'w',encoding='utf-8-sig',newline='') as out:
            writer=csv.writer(out)
            for row in csv.reader(f):
                k=row[0]
                if k in detail or k=='P0006':
                    row[1]=rows[k][1]
                    if file!=TABLES[0]:row[-2:]=e['metrics'][k][-2:]
                    elif k in detail:row[11:14]=[*rows[k][11:13],e['revisionSources'][k]]
                writer.writerow(row)
    e['baiduPhotoReview']=detail


def check(doc,b,paths):
    stats={}
    for path,v,ix in meshes(doc,b):
        if not path.startswith(tuple(paths.values())):continue
        k=max((k for k,w in paths.items() if path==w or path.startswith(w+'/')),
              key=lambda k:len(paths[k]))
        t=v[ix].astype(float)
        assert np.isfinite(t).all()
        areas=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
        assert areas.min()>1.e-8,(path,areas.min())
        item=stats.setdefault(k,dict(faces=0,highest=0))
        item['faces']+=len(ix)
        item['highest']=max(item['highest'],round(float(t[:,:,1].max()),3))
    assert paths.keys()==stats.keys(),paths.keys()-stats.keys()
    assert stats['P0006']['highest']==dj.FRAME_TOP
    assert next(r[5] for r in doc['extras']['cityIndex'] if r[0]=='P0006')==dj.HEIGHT
    # Compare corresponding vertices in the building's unrotated local frame.
    sides={}
    for path,v,ix in meshes(doc,b):
        if not path.startswith(dj.GROUP+'/'):continue
        name=path.split('/')[3]
        if name not in ('West blade','East blade'):continue
        x=v[:,0].astype(float)-dj.CENTER[0]
        y=-v[:,2].astype(float)-dj.CENTER[1]
        a=dj.ANGLE
        sides.setdefault(name,[]).append(np.array([abs(x*np.cos(a)+y*np.sin(a)),
                                                    y*np.cos(a)-x*np.sin(a),v[:,1]]).T)
    diff=np.max(abs(np.vstack(sides['East blade'])-np.vstack(sides['West blade'])))
    assert diff<.001,diff
    stats['P0006']['bladeMirrorErrorM']=round(float(diff),6)
    return stats


def build():
    DEST.mkdir(parents=True,exist_ok=True)
    doc,b=read_glb(BASE/MODEL)
    towers=build_four.geometry(doc,b)
    doc,b=tri_portal.apply(doc,bytearray(b))
    e=doc['extras']
    s=Scene()
    before=tri_axis.overlap(doc,b)
    mapping,stats=tri_axis.register(doc,b,s)
    detail={}
    for mod in (tri_baidu,tri_north,tri_garden):detail.update(mod.build(s,e))
    stats.update(dj.build(s))
    stats.update(before=before,references=SOURCES)
    e['axisRegistration']=stats
    update(e,detail)
    paths={k:e['revisionProjects'][k] for k in detail}
    paths['P0006']=dj.GROUP
    tile=WORK/'block.glb'
    print(s.save(tile),flush=True)
    sub,data=read_glb(tile)
    for n in sub['nodes']:
        if n['name']==dj.GROUP.split('/')[-1]:
            n['extras']=next(v['extras'] for v in doc['nodes'] if v['name']==n['name'])
    print(check(sub|dict(extras=e),data,paths),flush=True)
    out,blob=combine((doc,b),(sub,data),mapping,replace_paths=set(paths.values()))
    del doc,b
    write_glb(DEST/MODEL,out,blob)
    del out,blob
    doc,b=read_glb(DEST/MODEL)
    verify(doc,b,DEST)
    result=check(doc,b,paths)
    stats.update(after=tri_axis.overlap(doc,b))
    assert not any(stats['after'].values()),stats
    assert towers==build_four.geometry(doc,b)
    print(result,stats,flush=True)
    summary=dict(sha256=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest(),
                 towers=result,axis=stats,portal=e['portalPhotoReview'],evidence=detail)
    (WORK/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)


if __name__=='__main__':
    build()
