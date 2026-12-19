"""Rebuild the C2 arcade, two ZTE offices and the intervening work site."""
import csv, io, json, hashlib
from build_sites import baseline,scene,OUT,previous,TABLES
from atlas2_audit import ROOT,MODEL,data,meshes
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
import ctower_arcade as arcade
import zte_offices as offices

PRIOR='d79bc23'
DIGEST='8378571dfa75d3ac06c9ff51751dca15024f516a83da231999c3c7bfeb6500b4'
WORK=ROOT/'dist/forecourts'
REPORT=OUT/'C塔与中兴复核'


def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    d=data('osm/district-refined.json.gz')
    skip=arcade.LEGACY|offices.LEGACY|{arcade.CORNER,arcade.TERRACES}
    old={m['name'] for m in base[0]['meshes']}
    assert skip<=old,skip-old
    stats={'west_arcade':arcade.build(s,d,plans),
           'zte':offices.build(s,d,plans)}
    print(stats,flush=True)
    stats['tile']=s.save(WORK/'precinct.glb')
    doc,blob=combine(base,read_glb(WORK/'precinct.glb'),{},replace_paths=skip)
    assert not (arcade.LEGACY|offices.LEGACY)&{m['name'] for m in doc['meshes']}
    node,=[n for n in doc['nodes'] if n['name']=='ZTE site works']
    node.setdefault('extras',{})['atlasStage']=1
    e=doc['extras']
    for key in ('atlasStages','cityIndex','footprints','openParcels','greenReview'):
        assert e[key]==base[0]['extras'][key]
    notes={'H0311':arcade.NOTE,
           'H0410':'四角裙房依方案估绘。西南侧退台顺接西塔弧檐，保留中央庭院与穿行空间，最高绿化露台面 16.85 米。',
           **offices.NOTES}
    table=list(csv.reader(io.StringIO(previous(TABLES[1],PRIOR).decode('utf-8-sig'))))
    for row in table[1:]:
        k=row[0]
        if k in notes:
            row[-1]=e['metrics'][k][-1]=notes[k]
            assert row[7:]==e['metrics'][k][3:]
    top={}
    names={e['hqAtlasProjects'][k]:k for k in ('H0311','H0310','H0410','B2768','B2769','H0101')}
    for path,v,f in meshes(doc,blob):
        for key,k in names.items():
            if path.startswith(key+'/'):
                top[k]=max(top.get(k,0),float(v[:,1].max()))
    assert all(abs(top[k]-rows[k][5])<.05 for k in names.values()),top
    stats['heights_m']={k:round(val,2) for k,val in top.items()}
    print(stats['heights_m'])
    e['forecourtReview']=stats
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    with (OUT/TABLES[1]).open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'核查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['tile'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
