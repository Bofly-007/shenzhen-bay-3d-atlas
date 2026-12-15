"""Four local corrections on the reviewed 3b1e3be panorama."""
from collections import Counter
from pathlib import Path
import csv, hashlib, io, json, subprocess
import numpy as np
import shapely as sp

from atlas2_audit import ROOT, MODEL, data, shape, meshes, write_csv
from build_atlas2 import verify, TABLES
from build_directory_atlas import read_glb, write_glb, register, combine
from replace_mapped_parts import _array
from scene import Scene
import atlas2_sites, talent_park, bay_blocks, city_detail
import zte_precinct, ctower_court, spring_fields, aerospace_district

OUT=ROOT/'全景建筑版'
REPORT=OUT/'四处实景复核'
WORK=ROOT/'dist/sites'
PRIOR='3b1e3be'
DIGEST='0de62baf72bbd22a9737d6d107f69db8b2184ef49439167df70200add8815dc5'


def previous(name,ref=PRIOR):
    return subprocess.check_output(['git','show',ref+':全景建筑版/'+name],cwd=ROOT)


def baseline(ref=PRIOR,digest=DIGEST):
    store=Path(subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=ROOT,text=True).strip())
    path=store/'lfs/objects'/digest[:2]/digest[2:4]/digest
    assert digest.encode() in previous(MODEL,ref) and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    doc,blob=read_glb(path)
    e=doc['extras']
    return ((doc,bytearray(blob)),{k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()},
            {r[0]:r for r in e['cityIndex']})


def scene():
    s=Scene()
    atlas2_sites.material(s)
    talent_park.palette(s)
    bay_blocks.materials(s)
    return s


def trim(base,plans,rows,replace,selected=None,original=None):
    # Reproduce only the old trim on the original roof plates. Removing by a
    # bounding rectangle here would also affect roofs of adjoining buildings.
    doc,blob=base
    e=doc['extras']
    if selected is None:selected=[*aerospace_district.TARGETS,*spring_fields.ALT]
    targets={k for k in selected
             if e['evidenceGrades'][k]=='地图轮廓 · 通用细节'}
    src=dict(doc,extras=dict(e,evidenceGrades=dict.fromkeys(targets,'通用模型')))
    detail=scene()
    if original:
        source,plans,rows=baseline(*original)
    else:source=src,blob
    done,_=city_detail.blocks(detail,source,plans,rows,set(rows)-targets)
    del source
    assert set(done)==targets,targets-set(done)
    match={}
    for name,mats in detail.groups.items():
        for mat,batch in mats.items():
            xyz=np.asarray(batch.p,dtype='<f4').reshape(-1,3)
            faces=np.asarray(batch.i).reshape(-1,3)
            match[name,mat]=Counter(t.tobytes() for t in xyz[faces])
    total=0
    for name,mat,p in city_detail.indexed(base):
        pool=match.get((name,mat))
        if not pool:continue
        key=p['indices']
        assert key not in replace
        ix=_array(*base,key).reshape(-1,3)
        xyz=_array(*base,p['attributes']['POSITION'])
        keep=np.ones(len(ix),dtype=bool)
        for i,t in enumerate(xyz[ix]):
            tag=t.tobytes()
            if pool[tag]:
                pool[tag]-=1
                keep[i]=False
        total+=int((~keep).sum())
        if not keep.all():replace[key]=ix[keep].tobytes()
    missing={k:sum(v.values()) for k,v in match.items() if sum(v.values())}
    assert not missing and total,missing
    return dict(parts=len(targets),triangles=total)


def links(*items):
    return ' | '.join(dict.fromkeys(url for item in items for url in item.split(' | ') if url))


def metadata(doc,groups,stats):
    e=doc['extras']
    wave,fields,aero=stats['wave'],stats['fields'],stats['aero']
    entries=fields.pop('entries')
    additions=register(e,entries)
    for place in entries:
        k=place['id']
        fields['groups'][k]=place['group']
        fields['sources'][k]=place['source']
        groups['fields'][k]=('春茧北侧',place['exterior'])
    index={r[0]:r for r in e['cityIndex']}
    for k,h in aero['heights'].items():
        index[k][5]=h
        e['metrics'][k][3]='原底图为通用值 5 米，按航片投影与邻栋层数估高，未实测'
    for k,name in aero['names'].items():index[k][1]=name
    for k in aero['groups']:
        index[k][11:13]=['底图与航片参考建模','沿用地图轮廓。楼名按地图点位或相邻楼位暂定，细部为估绘。']
    for k in spring_fields.ALT:index[k][11:13]=['仅底图参照','底图与所见场地冲突，保留原编号作对照']
    for k in zte_precinct.RING:
        e['atlasStages'][k]=1
        index[k][11:13]=['结构封顶报道 · 竣工状态待核','结构封顶报道与项目图鉴，细部按比例估绘']
    cec,=[r for r in e['hqStages'] if r['id']==40542]
    cec.update(stage='Structurally Topped Out',url=zte_precinct.CEC)
    for name,value in {**wave['stages'],'North pitch':1,'Spring field base map':0}.items():
        node,=[n for n in doc['nodes'] if n['name']==name]
        node.setdefault('extras',{}).update({'atlasStage':value} if value else {'referenceOnly':True})
    paths={}
    report=[]
    grade={'aero':'地图与航片 · 估绘','fields':'航片参考 · 估绘','court':'方案 · 局部估绘','wave':'方案与施工资料 · 估绘'}
    for area,notes in groups.items():
        for k,(where,note) in notes.items():
            row=index[k]
            assert k not in paths
            if k in stats[area].get('groups',{}):
                e['revisionProjects'][k]=stats[area]['groups'][k]
            paths[k]=e['hqAtlasProjects'].get(k) or e['revisionProjects'].get(k)
            if not paths[k]:assert k in ('B0609','B0610')
            sources=links(e['revisionSources'].get(k,''),stats[area]['sources'][k])
            e['revisionSources'][k]=sources
            kind='底图参照 · 待核' if k in spring_fields.ALT else grade[area]
            e['evidenceGrades'][k]=kind
            detail=e['metrics'][k]
            if k in spring_fields.ALT:detail[4]='原底图轮廓，保留通用标高'
            elif k in aero['groups']:detail[4]='立面和屋面细节依影像估绘'
            elif k in zte_precinct.RING:detail[4]='环廊标高和设备位置估绘。报道另列最高塔结构高度 158 米。'
            elif k in ('B0609','B0610'):detail[4]='沿用原主体高度，屋面收边略高'
            detail[5]=note
            report.append([k,row[1],where,row[5],kind,note,sources])
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name).decode('utf-8-sig'))))
        table.extend(additions[i])
        for r in table[1:]:
            k=r[0]
            if k not in paths:continue
            r[1]=index[k][1]
            r[5]=str(index[k][5])
            if i:r[7:10]=e['metrics'][k][3:]
            else:
                r[11:13]=index[k][11:13]
                r[13]=links(r[13],e['revisionSources'][k])
                if paths[k]:r[14]=paths[k]
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(table)
    write_csv(REPORT/'部件复核.csv','编号 名称 分区 主体标高m 依据 修改及限制 参考',report)
    stats.update(inventory=len(index),named=sum(bool(r[1]) for r in index.values()),
                 parts={k:len(v) for k,v in groups.items()},added=len(entries),changed=len(paths)-len(entries))
    return {k:path for k,path in paths.items() if path}


def audit(doc,blob,paths):
    verify(doc,blob,OUT)
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    assert len(rows)==5598 and len(e['openParcels'])==409
    tops={}
    by_path={v:k for k,v in paths.items()}
    for path,v,f in meshes(doc,blob):
        while path:
            if path in by_path:
                k=by_path[path]
                tops[k]=max(tops.get(k,0),float(v[f,1].max()))
                break
            path=path.rpartition('/')[0]
    assert tops.keys()==paths.keys(),set(paths)-tops.keys()
    for k in [*aerospace_district.TARGETS,*zte_precinct.RING,*spring_fields.ALT,'H0101','H0410',
              'B2768','B2769','H0310','H0311','I0621','I0622']:
        assert abs(tops[k]-rows[k][5])<.05,(k,tops[k],rows[k][5])
    for k in [*zte_precinct.RING,'H0101','H0310','H0311','H0410']:assert e['atlasStages'][k]==1
    assert all(e['atlasStages']['H056'+str(j)]==2 for j in range(8))
    for i,file in enumerate(TABLES):
        with (OUT/file).open(encoding='utf-8-sig',newline='') as fp:
            for r in list(csv.reader(fp))[1:]:
                k=r[0]
                if k not in paths:continue
                if i:assert r[7:10]==e['metrics'][k][3:]
                else:assert r[14]==paths[k] and r[11:13]==rows[k][11:13]
    print('checked',len(tops),'paths',flush=True)


def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline()
    d=data('osm/district-refined.json.gz')
    s=scene()
    groups,stats,replace,skip={},{},{},set()
    stats['replaced_trim']=trim(base,plans,rows,replace)
    for area,module in [('wave',zte_precinct),('court',ctower_court),('fields',spring_fields),('aero',aerospace_district)]:
        groups[area],stats[area]=module.build(s,base,d,plans,rows,replace,skip)
        print(area,len(groups[area]),flush=True)
    stats['increment']=s.save(WORK/'sites.glb')
    doc,blob=combine(base,read_glb(WORK/'sites.glb'),replace,replace_paths=skip)
    paths=metadata(doc,groups,stats)
    doc['extras']['siteReview']=stats
    audit(doc,blob,paths)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print('Model SHA256',hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
