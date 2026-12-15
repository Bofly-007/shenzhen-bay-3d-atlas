"""Rebuild the stadium landmark, its public realm and the vehicle bridge material."""
import hashlib,json
from build_sites import baseline,scene,OUT
from atlas2_audit import ROOT,MODEL,data
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
from replace_mapped_parts import _array
import cocoon_bowl,cocoon_roof,cocoon_grounds

PRIOR='7072f1a'
DIGEST='f97e80fc345794f94ce0939474d2f930f4fb6aaf707f93ead18f8e42afb7ad00'
WORK=ROOT/'dist/cocoon'
REPORT=OUT/'春茧与立交复核'


def pave(doc,blob):
    # Change the vehicle deck only. No edits to paths, parapets or lane markings.
    road,deck=[next(m for m in doc['materials'] if m['name']==label) for label in ('Road surface','Bridge deck')]
    uses=[(m['name'],p) for m in doc['meshes'] for p in m['primitives']
          if doc['materials'][p['material']] is deck]
    assert uses and all(path=='Streets/Road network' for path,p in uses)
    tri=sum(_array(doc,blob,p['indices']).size//3 for path,p in uses)
    surface=road['pbrMetallicRoughness']
    mat=deck['pbrMetallicRoughness']
    original=mat['baseColorFactor']
    mat['baseColorFactor']=list(surface['baseColorFactor'])
    assert mat==surface
    return dict(deck_triangles=tri,previous_linear_rgba=original,shared_linear_rgba=mat['baseColorFactor'])


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    opening,z,roof=cocoon_roof.build(s)
    stats={'roof':roof,'arena':cocoon_bowl.build(s,opening,z)}
    stats['grounds']=cocoon_grounds.build(s,base,data('osm/district-refined.json.gz'),plans,rows,{},set())
    stats['geometry']=s.save(WORK/'arena.glb')
    doc,blob=combine(base,read_glb(WORK/'arena.glb'),{},replace_paths={cocoon_roof.ROOT_NODE})
    stats['roads']=pave(doc,blob)
    assert sum(n['name']=='Shenzhen Bay Sports Center' for n in doc['nodes'])==1
    for k in ['cityIndex','footprints','metrics','atlasStages','revisionProjects']:
        assert doc['extras'][k]==base[0]['extras'][k]
    doc['extras']['cocoonReview']=stats
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print(stats['geometry'],stats['roads'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
