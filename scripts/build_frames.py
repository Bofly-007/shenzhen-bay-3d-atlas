"""Rebuild and validate the five screenshot areas, retaining the previous edition."""
from pathlib import Path
import shutil,sys,csv,hashlib,subprocess,importlib,json
import numpy as np
from atlas2_audit import ROOT,MODEL,read_glb,meshes,write_csv
from build_atlas2 import TABLES,verify
from build_directory_atlas import write_glb
from replace_mapped_parts import _array
from collections import Counter
BASE=ROOT/'dist/repair/edition'
WORK=ROOT/'dist/frames'
DEST=WORK/'edition'
REPORT=ROOT/'全景建筑版/五图重建'
def geom(doc,b):
    discarded=0
    for m in doc['meshes']:
        for p in m['primitives']:
            a=doc['accessors'][p['indices']]
            f=_array(doc,b,p['indices']).reshape(-1,3)
            xyz=_array(doc,b,p['attributes']['POSITION'])[f].astype('float64')
            keep=np.any(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])!=0,axis=1)
            if keep.all():continue
            assert keep.any(),m['name']
            v=doc['bufferViews'][a['bufferView']]
            start=v.get('byteOffset',0)+a.get('byteOffset',0)
            q=f[keep];discarded+=len(f)-len(q)
            assert f.nbytes==v['byteLength']
            b[start:start+q.nbytes]=q.tobytes()
            v['byteLength']=q.nbytes
            a.update(count=q.size,min=[int(q.min())],max=[int(q.max())])
    return discarded
def signatures(e):
    return {r[0]:(r.copy(),e['metrics'][r[0]].copy(),e['revisionProjects'].get(r[0])) for r in e['cityIndex']}
def build():
    DEST.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256((BASE/MODEL).read_bytes()).hexdigest()=='adb3b704bb8cdea1ea79456c9edd6ee9de313d1d7d22e47ed4e7ba046390370d'
    for f in TABLES:shutil.copyfile(BASE/f,DEST/f)
    doc,b=read_glb(BASE/MODEL)
    original=signatures(doc['extras'])
    changes={}
    for name in ('court','water','park','houhai','m80'):
        if name=='m80' and '--preview' in sys.argv:continue
        module=importlib.import_module('frames_'+name)
        old=signatures(doc['extras'])
        print('build',name,flush=True)
        doc,b=module.apply(doc,b)
        module.update_tables(doc,DEST)
        current=signatures(doc['extras'])
        assert old.keys()==current.keys()
        for k in current:
            if old[k]!=current[k]:
                assert k not in changes,(k,changes[k],name)
                changes[k]=name
        print(Counter(changes.values()),flush=True)
    print('zero area',geom(doc,b),flush=True)
    doc['extras']['framesAreas']=changes
    verify(doc,b,DEST)
    write_glb(DEST/MODEL,doc,b)
    del doc,b
    doc,b=read_glb(DEST/MODEL)
    verify(doc,b,DEST)
    e=doc['extras']
    counts=Counter();tops=Counter()
    for path,v,ix in meshes(doc,b):
        q=v[ix.ravel(),1].max()
        while path:
            counts[path]+=len(ix)
            tops[path]=max(tops[path],float(q))
            path=path.rpartition('/')[0]
    audit=[]
    for k,group in sorted(changes.items(),key=lambda a:(a[1],a[0])):
        r,metric,path=current[k]
        assert counts[path],(k,path)
        audit.append([k,group,r[1],r[2],*r[3:5],original[k][0][5],r[5],r[6],round(tops[path],2),counts[path],
                      r[11],e['evidenceGrades'].get(k),*metric[3:],path,e['revisionSources'].get(k)])
    write_csv(REPORT/'合并成品逐项核对.csv','编号 分区 名称或位置 分类 东m 北m 旧标高m 新标高m 底标高m 所在组最高点m 所在组三角面 做法 资料等级 高度口径 屋面 立面 模型组 来源',audit)
    print(len(audit),hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest(),flush=True)
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)
if __name__=='__main__':build()
