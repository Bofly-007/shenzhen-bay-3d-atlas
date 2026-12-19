"""Build a local road revision without regenerating the atlas buildings."""
import hashlib,json,subprocess,shutil,sys,importlib
import numpy as np
from atlas2_audit import ROOT, MODEL,meshes
from build_atlas2 import TABLES,verify
from build_directory_atlas import read_glb,write_glb
from tri_axis import overlap
BASE=ROOT/'dist/tri/edition'
WORK=ROOT/'dist/roads'
DEST=WORK/'edition'
STAGES=['east','flyover','coast','axis','citic','local','sport']

def signature(doc,b):
    h=hashlib.sha256()
    for n,v,ix in meshes(doc,b):
        if n.startswith(('Buildings/','Landmarks/','Projects/')) and not n.startswith('Projects/Masterplan/Civic spaces'):
            h.update(n.encode());h.update(v[ix].tobytes())
    return h.hexdigest()

def build(stages):
    DEST.mkdir(exist_ok=True,parents=True)
    doc,b=read_glb(BASE/MODEL)
    sig=signature(doc,b)
    for st in stages:
        print(st,flush=True)
        doc,b=importlib.import_module('road_'+st).apply(doc,bytearray(b))
    write_glb(DEST/MODEL,doc,b)
    del doc,b
    for n in TABLES:shutil.copy2(BASE/n,DEST/n)
    doc,b=read_glb(DEST/MODEL)
    verify(doc,b,DEST)
    after=signature(doc,b)
    assert after==sig,'unrelated tower geometry changed'
    e=doc['extras']
    stats={k:v for k,v in e.items() if k in ('road'+st.title() for st in stages)}
    stats.update(sha256=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest(),
                 triangles=sum(len(ix) for _,v,ix in meshes(doc,b)),axisOverlap=overlap(doc,b),
                 original=sig,revised=after)
    assert not any(stats['axisOverlap'].values())
    (WORK/'audit.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print(stats['sha256'],stats['triangles'],flush=True)
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)

if __name__=='__main__':build(sys.argv[1:] or STAGES)
