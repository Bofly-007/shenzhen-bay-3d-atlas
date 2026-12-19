"""Build from the fixed 67b1 future edition. Keep the baseline and all source photos separate."""
from pathlib import Path
import json,hashlib,shutil,subprocess
from atlas2_audit import ROOT,MODEL
from build_directory_atlas import read_glb,write_glb
from build_atlas2 import verify,TABLES
import detail_first,detail_second,detail_streets,detail_fabric,detail_forms,detail_neighbors
from detail_observation import REPORT

SRC=ROOT/'dist/future/edition'
OUT=ROOT/'dist/detail_area/edition'
FIRST=set('B0628 B0629 B0634 B0637 B0638 B0640 B0641 B0645 B0646'.split())
def build():
    OUT.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    assert hashlib.sha256((SRC/MODEL).read_bytes()).hexdigest()=='67b1b7a346129bc75bbf374946e589f9789fda92f94a9e386dda11105287ff1a'
    for file in TABLES:shutil.copyfile(SRC/file,OUT/file)
    doc,blob=read_glb(SRC/MODEL)
    for module in [detail_first,detail_second,detail_neighbors,detail_forms,detail_streets]:
        print('Building',module.__name__,flush=True)
        doc,blob=module.apply(doc,blob)
        if hasattr(module,'update_tables'):module.update_tables(doc,OUT)
    doc,blob=detail_streets.apply_verges(doc,blob)
    write_glb(OUT.parent/'with_verges.glb',doc,blob)
    finalize(doc,blob)

def finalize(doc,blob):
    doc,blob=detail_fabric.apply(doc,blob,FIRST.union(detail_second.IDS,detail_forms.IDS,detail_neighbors.IDS))
    write_glb(OUT/MODEL,doc,blob)
    del doc,blob
    doc,blob=read_glb(OUT/MODEL)
    verify(doc,blob,OUT)
    for m in doc['materials']:
        for key in ['normalTexture','occlusionTexture']:
            if key in m:assert m[key]['index']<len(doc['textures'])
    print('Detail GLB',hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest(),flush=True)
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(OUT)],cwd=ROOT,check=True)
if __name__=='__main__':build()
