"""Rebuild the four south-frontage towers, using the podium edition as the baseline."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np
import shapely as sp

from atlas2_audit import ROOT, MODEL, meshes, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb, write_glb
from scene import Scene
import four_a8, four_infore, four_third, four_rongchao

BASE=ROOT/'dist/podium/edition'
WORK=ROOT/'dist/four'
DEST=WORK/'edition'
IDS=('B2676','B2877','B2677','B2900')
WINGS=('B2179','B2178','B2613','B2193')
SCENE='Buildings/Software Base study/'
GROUPS={k:SCENE+k for k in IDS}
SOURCES={
    'B2676':'https://map.baidu.com/poi/02df28bf643393d1dbd89109',
    'B2877':'https://map.baidu.com/poi/642b048a5dcb7fe3de1e52e6',
    'B2677':'https://map.baidu.com/poi/a5531c3a8651799700ec0169',
    'B2900':'https://map.baidu.com/poi/a6cdfe9a6f65ac642806cec6',
}


def update(e, detail):
    records={r[0]:r for r in e['cityIndex']}
    for k,v in detail.items():
        r=records[k]
        r[1]=v['name']
        r[11:13]=['按实景及航片重建','项目定位、立面实拍与屋顶航片']
        m=e['metrics'][k]
        m[4]=v['roof']
        m[5]=v['description']+v['estimate']
        e['evidenceGrades'][k]='实拍及航片核对，局部估绘'
        links=v['sources']
        if isinstance(links,dict):links=list(links.values())
        links=[SOURCES[k], *links, *e['revisionSources'][k].split(' | ')]
        e['revisionSources'][k]=' | '.join(dict.fromkeys(links))
    for file in TABLES:
        with (BASE/file).open(encoding='utf-8-sig',newline='') as f, (DEST/file).open(
                'w',encoding='utf-8-sig',newline='') as out:
            writer=csv.writer(out)
            for row in csv.reader(f):
                k=row[0]
                if k in detail:
                    row[1]=records[k][1]
                    if file==TABLES[0]:
                        row[11:14]=[*records[k][11:13],e['revisionSources'][k]]
                    else:
                        row[-2:]=e['metrics'][k][-2:]
                writer.writerow(row)
    e['fourTowers']=detail


def retained(doc,blob):
    # Compare geometry for every group outside the four tower subtrees.
    digest=hashlib.sha256()
    for path,xyz,ix in meshes(doc,blob):
        if not path.startswith(tuple(v+'/' for v in GROUPS.values())):
            digest.update(path.encode())
            digest.update(xyz)
            digest.update(ix)
    return digest.hexdigest()


def geometry(doc,b):
    e=doc['extras']
    stats={}
    rows={r[0]:r for r in e['cityIndex']}
    for k,wing in zip(IDS,WINGS):
        g=GROUPS[k]
        points=[]
        faces=0
        for mesh in doc['meshes']:
            if not mesh['name'].startswith(g+'/'):continue
            for p in mesh['primitives']:
                from replace_mapped_parts import _array
                v=_array(doc,b,p['attributes']['POSITION'])
                ix=_array(doc,b,p['indices']).reshape(-1,3)
                t=v[ix].astype(float)
                assert np.isfinite(t).all()
                assert np.all(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8),mesh['name']
                faces+=len(ix)
                points.append(v)
        xyz=np.concatenate(points)
        top=float(xyz[:,1].max())
        assert abs(top-rows[k][5])<.03,(k,top,rows[k][5])
        q=xyz[xyz[:,1]<rows[wing][5]][:,[0,2]]*[1,-1]
        other=shape(e['footprints'][wing])
        overlap=sp.convex_hull(sp.multipoints(q)).intersection(other).area
        stats[k]=dict(name=rows[k][1],triangles=faces,top=round(top,3),
                      annex=wing,annexOverlapUpperBound=round(overlap,4))
    return stats


def build():
    DEST.mkdir(exist_ok=True,parents=True)
    doc,b=read_glb(BASE/MODEL)
    original=retained(doc,b)
    s=Scene()
    e=doc['extras']
    assert all(e['revisionProjects'][k]==p for k,p in GROUPS.items())
    detail={}
    for k,mod in zip(IDS,(four_a8,four_infore,four_third,four_rongchao)):
        v=mod.build(s,e)
        assert v['code']==k
        detail[k]=v
    detail['B2900']['roof']='屋面为内退机房与沿周边放射状连接的框梁，梁格及尺寸估绘。'
    detail['B2677']['roof']='中央长条机房、西侧双管带和东侧小型设备，位置与尺寸按航片估绘。'
    detail['B2877']['name']='盈峰中心 · Infore Center'
    detail['B2677']['name']='爱尔眼科大厦 · 深圳湾城际酒店'
    assert set('/'.join(p.split('/')[:3]) for p in s.groups)==set(GROUPS.values())
    # The lighting control allocates tints in traversal order. Preserve all
    # existing light slots when replacing the towers' shared urban materials.
    for name,m in s.materials.items():
        import re
        m['name']=re.sub(r'glass|glazing|window|curtain|lobby','pane',name,flags=re.I)
    part=WORK/'four.glb'
    print(s.save(part),flush=True)
    print(geometry(dict(read_glb(part)[0],extras=e),read_glb(part)[1]),flush=True)
    update(e,detail)
    out,data=combine((doc,b),read_glb(part),{},replace_paths=set(GROUPS.values()))
    write_glb(DEST/MODEL,out,data)
    del doc,b,out,data
    doc,b=read_glb(DEST/MODEL)
    assert retained(doc,b)==original
    verify(doc,b,DEST)
    result=geometry(doc,b)
    print(result,flush=True)
    summary=dict(towers=result,retainedGeometry=original,
                 sha256=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest(),
                 evidence=detail)
    (WORK/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)


if __name__=='__main__':
    build()
