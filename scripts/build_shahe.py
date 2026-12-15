"""Shahe, west-side park concept and the two ends of the Binhai underpass."""
import hashlib,json
from atlas2_audit import ROOT,MODEL,data,meshes
from build_sites import scene,baseline,trim,OUT
from build_atlas2 import verify
from build_neighbourhoods import catalogue
from build_directory_atlas import combine,read_glb,write_glb
from bay_blocks import union,record
from build_houhai import source
from replace_mapped_parts import crop_parts
import shenwan_avenue as av
import binhai_gap
import shahe_greens,shahe_paths,shahe_houses,shahe_sport,shahe_club

PRIOR='7960520'
DIGEST='49d338b71b1d78f56b4adaec6ace24bb834886868cabe8d29a2350a9a4b0b677'
WORK=ROOT/'dist/shahe'
REPORT=OUT/'沙河球场复核'


def inventory(notes,stats,entries,zone,description,rows):
    info=stats[zone]
    notes[zone]={}
    info.update(entries=[],names={},heights={},groups={},sources={})
    for k,label,p,h,group in entries:
        notes[zone][k]=(zone,description)
        info['groups'][k]=group
        info['heights'][k]=h
        info['names'][k]=label
        info['sources'][k]=source(p.centroid.x,p.centroid.y)
        if k not in rows:
            item=record(k,label,p,h,zone,description,'航片与相邻楼体比例估高，未实测',group)
            info['entries'].append(item)


def course(s,base,d,plans,rows,replace,skip,stats,notes):
    targets=['B0643','B3083','B0625',*(k for k in av.BLOCKS if k!='B0710')]
    replace.update(crop_parts(*base,targets))
    skip.add('Buildings/Map inventory/B0710 深圳湾超级总部基地规划展览馆')
    stats['trim']=trim(base,plans,rows,replace,[*targets,'B0710'])
    pieces=[]
    additions={}
    for mod,key,note in [
        (shahe_club,'沙河会所','原轮廓，依航片重绘分段坡顶和西南廊。会所主屋脊采用 CNBH2020 有效像元中位数，附廊沿用原高。'),
        (shahe_houses,'东岸临水建筑','按航片定位屋面与庭院，编号仅供图鉴检索。楼高及立面估绘，B0625 沿用原标高。'),
        (shahe_sport,'运动场配套','按影像中的馆顶、条形屋面及棚顶定位。标高与立面为估绘，具体用途待核。')]:
        entries,ground,stats[key]=mod.build(s,d,plans)
        inventory(notes,stats,entries,key,note,rows)
        pieces.append(ground)
        for k,_,p,_,_ in entries:
            assert k not in additions and (k not in plans or p.equals(plans[k]))
            additions[k]=p
    overlay=union(*additions.values())
    conflicts=sum(p.area for p in additions.values())-overlay.area
    assert conflicts<.05,conflicts
    all_plans={**plans,**additions}
    routes,stats['paths']=shahe_paths.build(s,base,d,all_plans,rows,replace,skip,shahe_greens.SITE)
    stats['greens']=shahe_greens.build(s,base,d,all_plans,replace,routes,union(*pieces))
    print(stats['greens'],stats['paths'],flush=True)


def audit(doc,blob,paths):
    verify(doc,blob,OUT)
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    assert len(rows)==len(e['cityIndex']) and len(e['openParcels'])==409
    reverse={g:k for k,g in paths.items()}
    tops={}
    for path,v,f in meshes(doc,blob):
        if path in reverse:
            k=reverse[path]
            tops[k]=max(tops.get(k,0),float(v[f,1].max()))
    assert tops.keys()==paths.keys(),set(paths)-tops.keys()
    for k,h in tops.items():
        assert abs(h-rows[k][5])<.06,(k,h,rows[k])
        assert rows[k][1] and e['revisionProjects'][k]==paths[k]


def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    d=data('osm/district-refined.json.gz')
    notes,stats,replace,skip={},{},{},set()
    course(s,base,d,plans,rows,replace,skip,stats,notes)
    entries,stats['深湾一路周边']=av.architecture(s,plans,rows)
    inventory(notes,stats,entries,'深湾一路周边','沿用现有建筑轮廓，层间、遮阳与屋面细节为估绘。',rows)
    entries,stats['街道方案']=av.plan(s,d,plans)
    inventory(notes,stats,entries,'街道方案','依据林荫大道街道设计推演的遮阳设施，具体位置与形式未经确认。',rows)
    for k in stats['街道方案']['sources']:stats['街道方案']['sources'][k]=av.GUIDE
    stats['tunnel']=binhai_gap.build(s,base,d,plans,rows,replace,skip)
    stats['geometry']=s.save(WORK/'shahe.glb')
    doc,blob=combine(base,read_glb(WORK/'shahe.glb'),replace,replace_paths=skip)
    stats['深湾一路周边']['height_notes']={k:f'CNBH2020 有效像元 {n} 个，中位数 {h} 米，估高'
        for k,(h,n) in stats['深湾一路周边']['grid_heights_and_samples'].items()}
    stats['沙河会所']['height_notes']={'B0643':'CNBH2020 有效像元 15 个，中位数 19.5 米，屋脊估高'}
    stats['街道方案'].update(basis='街道设计推演',roof_note='遮阳廊屋面为示意，位置与尺寸待核',height_notes={k:'廊亭高度为方案推演，未获审批尺寸' for k,*_ in av.PAVILIONS})
    paths=catalogue(doc,notes,stats,PRIOR,REPORT)
    av.stage(doc)
    doc['extras']['shaheReview']=stats
    audit(doc,blob,paths)
    write_glb(OUT/MODEL,doc,blob)
    audit(*read_glb(OUT/MODEL),paths)
    (REPORT/'检查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['geometry'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
