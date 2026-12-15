"""Update all mapped green surfaces and the two northern fairway blocks."""
import hashlib,json
from build_sites import baseline,scene,OUT,previous,TABLES
import wave_plaza
from atlas2_audit import ROOT,MODEL,data
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
import river_meadows
import atlas_greenery as green

PRIOR='83c653c'
DIGEST='d1941da8f58ed1adaf0767382606b31162c9a79dee0269f4673d1ee426dd3757'
WORK=ROOT/'dist/greens'
REPORT=OUT/'全图绿化复核'


def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    d=data('osm/district-refined.json.gz')
    replace={}
    stats={'fairways':river_meadows.build(s,base,d,plans,replace)}
    wave_plaza.verify(base,plans['H0101'],True)
    stats['wave']=wave_plaza.build(s,plans['H0101'])
    print(stats,flush=True)
    fields=green.colour_field(d)
    points,stats['infill']=green.plant(s,base,d,plans,fields)
    print(stats['infill'],flush=True)
    stats['mapped']=green.audit_regions(d,points,REPORT)
    tex=green.texture(fields,points,WORK)
    stats['geometry']=s.save(WORK/'landscape.glb')
    doc,blob=combine(base,read_glb(WORK/'landscape.glb'),replace,replace_paths=wave_plaza.LEGACY)
    green.attach(doc,blob,tex)
    doc['extras']['greenReview']=stats
    for k in ('cityIndex','footprints','metrics','revisionProjects','openParcels','atlasStages'):
        assert doc['extras'][k]==base[0]['extras'][k]
    wave_plaza.update(doc,previous(TABLES[1],PRIOR),OUT/TABLES[1])
    wave_plaza.verify((doc,blob),plans['H0101'],False)
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['mapped'],stats['geometry'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
