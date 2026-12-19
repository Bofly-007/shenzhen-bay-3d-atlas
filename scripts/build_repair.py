"""Build a separate revision from the retained c95a offline model."""
from pathlib import Path
from hashlib import sha256
import shutil,json,subprocess,sys,importlib
from atlas2_audit import ROOT, MODEL, meshes
from build_atlas2 import verify,TABLES
from build_directory_atlas import read_glb,write_glb
from replace_mapped_parts import _array
import numpy as np

WORK=ROOT/'dist/repair'
PREV=ROOT/'dist/detail_area/edition'
DEST=WORK/'edition'
REPORT=ROOT/'全景建筑版/七图复核'
def stage():
    stage=WORK/'stage'
    stage.mkdir(parents=True,exist_ok=True)
    assert sha256((PREV/MODEL).read_bytes()).hexdigest()=='c95a0dcebe4dada686e832c0c20a6eda923e39440d80475882e66dd1a7b6eda0'
    for name in TABLES:shutil.copyfile(PREV/name,stage/name)
    doc,blob=read_glb(PREV/MODEL)
    for key in ('sites','byte','golf','axis','shores','haixing','szu','north','blocks'):
        module=importlib.import_module('repair_'+key)
        print('build',key,flush=True)
        doc,blob=module.apply(doc,blob)
        if hasattr(module,'update_tables'):module.update_tables(doc,stage)
        if key=='shores':
            write_glb(WORK/'coast.glb',doc,blob)
    verify(doc,blob,stage)
    write_glb(stage/MODEL,doc,blob)
def finalize():
    import repair_register,repair_east
    stage=WORK/'stage'
    DEST.mkdir(parents=True,exist_ok=True)
    for name in TABLES:shutil.copyfile(stage/name,DEST/name)
    doc,blob=read_glb(stage/MODEL)
    doc,blob=repair_east.apply(doc,blob)
    repair_east.update_tables(doc,DEST)
    repair_register.update(doc,DEST)
    for m in doc['meshes']:
        for prim in m['primitives']:
            a=doc['accessors'][prim['indices']]
            f=_array(doc,blob,prim['indices']).reshape(-1,3)
            coords=_array(doc,blob,prim['attributes']['POSITION'])[f].astype('float64')
            keep=np.any(np.cross(coords[:,1]-coords[:,0],coords[:,2]-coords[:,0])!=0,axis=1)
            if keep.all():continue
            assert keep.any(),m['name']
            v=doc['bufferViews'][a['bufferView']]
            start=v.get('byteOffset',0)+a.get('byteOffset',0)
            q=f[keep]
            assert f.nbytes==v['byteLength']
            blob[start:start+q.nbytes]=q.tobytes()
            v['byteLength']=q.nbytes
            a.update(count=q.size,min=[int(q.min())],max=[int(q.max())])
    verify(doc,blob,DEST)
    write_glb(DEST/MODEL,doc,blob)
    print(sha256((DEST/MODEL).read_bytes()).hexdigest(),flush=True)
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)
if __name__=='__main__':
    if '--finalize' not in sys.argv:stage()
    if '--stage' not in sys.argv:finalize()
