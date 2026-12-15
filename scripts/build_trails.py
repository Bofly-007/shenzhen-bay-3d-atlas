"""Rebuild Talent Park paths and coastal greenways using the 3e73e1f inventory."""
import hashlib,json
from build_sites import baseline,scene,OUT
from atlas2_audit import ROOT,MODEL,data
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
import talent_circuit as tc
import talent_paths as park
import bayfront_walks as coast

PRIOR='3e73e1f'
DIGEST='c8f9a6e88454d5bc6771187eb859255729dc40c3d84264e2078718adbf1b5a31'
WORK=ROOT/'dist/trails'
REPORT=OUT/'人才公园园路复核'


def check(model,base):
    doc,blob=model
    for key in ['cityIndex','footprints','metrics','atlasStages','revisionProjects']:
        assert doc['extras'][key]==base[0]['extras'][key]
    names=[m['name'] for m in doc['meshes']]
    assert all(names.count(n)==1 for n in (*tc.NODES,park.GROUP+'Paths',coast.GROUP+'Estuary footbridge'))
    main=tc.footprint(tc.triangles(model,tc.LOOP,'track'))
    bridges=[tc.footprint(tc.triangles(model,n+'/Running track')) for n in (tc.STAR,tc.DOUBLE)]
    tc.circuit(main,bridges)
    verify(doc,blob,OUT)


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    replace,skip={},set()
    d=data('osm/district-refined.json.gz')
    stats={}
    for key,module in [('loop',tc),('park',park),('coast',coast)]:
        stats[key]=module.build(s,base,d,plans,rows,replace,skip)
        print(key,stats[key],flush=True)
    stats['geometry']=s.save(WORK/'routes.glb')
    doc,blob=combine(base,read_glb(WORK/'routes.glb'),replace,replace_paths=skip)
    doc['extras']['trailReview']=stats
    check((doc,blob),base)
    write_glb(OUT/MODEL,doc,blob)
    check(read_glb(OUT/MODEL),base)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['geometry'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
