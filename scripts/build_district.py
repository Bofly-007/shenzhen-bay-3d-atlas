"""Rebuild the campus, headquarters, theme park and regional details from 4283025."""
import csv,hashlib,io,json,subprocess
from pathlib import Path
import shapely as sp
from atlas2_audit import ROOT,MODEL,data,shape,write_csv,meshes
from build_atlas2 import verify,TABLES
from build_directory_atlas import combine,read_glb,write_glb
from build_houhai import source
from scene import Scene
import atlas2_sites,talent_park,bay_blocks,city_detail,campus_infill,hq_refine,window_district

OUT=ROOT/'全景建筑版'
REPORT=OUT/'全区与校园复核'
WORK=ROOT/'dist/district'
PRIOR='4283025'
DIGEST='07d36ac3380293e67f226e970948e8190a02a8190b35dc7bc3192706e2c8ead8'

def previous(name):
    return subprocess.check_output(['git','show',PRIOR+':全景建筑版/'+name],cwd=ROOT)

def metadata(e,groups,stats):
    index={r[0]:r for r in e['cityIndex']}
    campus,park=stats['campus'],stats['park']
    paths={**campus['groups'],**park['groups']}
    sources={k:' | '.join(v) for k,v in stats['hq']['hq_sources'].items()}
    sources.update(park['sources'])
    methods={'campus':'校园与周边 · 局部估绘','hq':'方案 · 细节估绘','park':'地图与航片 · 估绘','city':'地图轮廓 · 通用细节'}
    for k,h in park['heights'].items():
        index[k][1]=park['names'][k]
        index[k][5]=h
        index[k][11]='航片参考建模'
        index[k][12]='按所在位置和外形暂称，待核实正式名称'
        e['metrics'][k][3]='由航片比例估高，底图原通用值 5 米'
    results=[]
    changed=set()
    evidence=data('houhai/metric-evidence.json.gz')['records']
    for layer,batch in groups.items():
        for k,(where,note) in batch.items():
            r=index[k]
            assert k not in changed
            changed.add(k)
            if layer=='campus':
                links=[j['url'] for j in evidence.get(k,{}).get('osm_refs',[])]
                sources[k]=' | '.join([*links,source(*r[3:5])])
            elif layer=='park' or where=='香港大学深圳医院':sources[k]=source(*r[3:5])
            if k in paths:e['revisionProjects'][k]=paths[k]
            if k in sources:
                old=e['revisionSources'].get(k,'')
                e['revisionSources'][k]=' | '.join(dict.fromkeys(v for v in [*old.split(' | '),*sources[k].split(' | ')] if v))
            detail=e['metrics'][k]
            if layer=='hq':
                detail[4]=note
                detail[5]='按方案校正建筑细部，沿用原主体标高及分期。'
            else:
                detail[4]='外形及顶高按比例估绘' if k in park['names'] else '沿用主体高度，局部屋面构件可高出主体'
                detail[5]=note
            e['evidenceGrades'][k]=methods[layer]
            results.append([k,r[1],where,r[5],methods[layer],note,sources.get(k,'随原编号的底图与模型轮廓')])
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name).decode('utf-8-sig'))))
        for r in table[1:]:
            k=r[0]
            if k not in changed:continue
            r[1]=index[k][1]
            r[5]=str(index[k][5])
            if i:
                r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=index[k][11:13]
                if k in sources:r[13]=' | '.join(dict.fromkeys(v for v in [*r[13].split(' | '),*sources[k].split(' | ')] if v))
                if k in paths:r[14]=paths[k]
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(table)
    write_csv(REPORT/'部件处理明细.csv','编号 名称 分区 主体标高m 依据 修改及限制 参考',results)
    stats['inventory']=len(index)
    stats['named']=sum(bool(r[1]) for r in index.values())
    stats['parts_updated']={key:len(v) for key,v in groups.items()}
    stats['changed']=len(changed)
    stats['retained']=len(index)-len(changed)
    return paths

def audit(doc,blob,stats,paths):
    verify(doc,blob,OUT)
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    assert len(rows)==5596 and len(e['openParcels'])==409
    tops={}
    for path,v,f in meshes(doc,blob):
        if 'Roof edges and bays' in path or 'Regional woodland' in path:continue
        for k,label in paths.items():
            if path==label or path.startswith(label+'/'):
                tops[k]=max(tops.get(k,0),float(v[:,1].max()))
    assert tops.keys()==paths.keys(),set(paths)-tops.keys()
    for k,h in stats['park']['heights'].items():assert abs(tops[k]-h)<.05,(k,tops[k],h)
    for key,stage in [('I0104',1),('H0301 Yinghai North',1),('Shenzhen Bay Tower A',2),('Tower C',1),
                      ('Shenzhen Bay Financial Center B',1),('OPPO Headquarters',1)]:
        nodes=[n for n in doc['nodes'] if n['name']==key]
        assert len(nodes)==1 and nodes[0]['extras']['atlasStage']==stage
    for file in TABLES:
        with (OUT/file).open(encoding='utf-8-sig',newline='') as fp:
            for r in list(csv.reader(fp))[1:]:
                k=r[0]
                if file==TABLES[1] and k in paths:assert r[7:10]==e['metrics'][k][3:]
                if file==TABLES[0] and k in paths:assert r[14]==paths[k]
    print('checked registered groups',len(tops),flush=True)

def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    store=Path(subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=ROOT,text=True).strip())
    path=store/'lfs/objects'/DIGEST[:2]/DIGEST[2:4]/DIGEST
    assert DIGEST.encode() in previous(MODEL) and hashlib.sha256(path.read_bytes()).hexdigest()==DIGEST
    original,blob=read_glb(path)
    base=original,bytearray(blob)
    del blob
    e=original['extras']
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    d=data('osm/district-refined.json.gz')
    s=Scene()
    atlas2_sites.material(s)
    talent_park.palette(s)
    bay_blocks.materials(s)
    groups,stats,replace,skip={},{},{},set()
    for key,module in [('campus',campus_infill),('hq',hq_refine),('park',window_district)]:
        groups[key],stats[key]=module.build(s,base,d,plans,rows,replace,skip)
        print(key,len(groups[key]),flush=True)
    done=set().union(*(v.keys() for v in groups.values()))
    groups['city'],stats['city']=city_detail.blocks(s,base,plans,rows,done)
    stats['green']=city_detail.plant(s,base,d,data('houhai/waterfront.json.gz'),plans,rows)
    stats['increment']=s.save(WORK/'district.glb')
    print(stats['increment'],stats['city'],stats['green']['added'],flush=True)
    doc,blob=combine(base,read_glb(WORK/'district.glb'),replace,replace_paths=skip)
    paths=metadata(doc['extras'],groups,stats)
    print(stats['parts_updated'],stats['changed'],stats['named'],flush=True)
    doc['extras']['districtReview']=stats
    audit(doc,blob,stats,paths)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print('Model SHA256',hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())
if __name__=='__main__':build()
