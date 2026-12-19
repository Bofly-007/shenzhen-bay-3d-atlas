"""Build the Super Campus and OCT Harbour pass against c53d3bc."""
import csv
import hashlib
import io
import json
from build_sites import baseline,scene,OUT,previous,TABLES
from atlas2_audit import ROOT,MODEL,data,meshes
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
from build_contours import sources
from hq_signature_projects import CT as CTBUH,IMAGE
import shenwan_courts as sw
import super_campus as axis
import hq_terraces as west
import east_gardens as east
import oct_harbour as lake

PRIOR='c53d3bc'
DIGEST='8025e28c19b78473be12b436c7fc8c46660abd185a57b6b12f744911d64a798f'
WORK=ROOT/'dist/estuary'
REPORT=OUT/'总部与湖岸复核'


def register(e,stats):
    rows={r[0]:r for r in e['cityIndex']}
    notes=e['metrics']
    refs=e['revisionSources']
    changed=set()
    def annotate(k,ref,note):
        refs[k]=sources(refs.get(k,''),ref)
        notes[k][5]=note
        changed.add(k)
    for k in east.CODES:
        annotate(k,sources(CTBUH+'35372',CTBUH+'35373'),
                 '参考 Steven Holl 的碳云智能方案，白色圆塔以斜向花园带连接凹曲的研发塔。两组四座花园桥、立面分格、屋顶和水庭均为方案估绘。')
    for k in east.JD_IDS:
        annotate(k,east.JD,'按山水城市方案补空中花园、折线边框与剧场采光顶，设计图和数据库高度有出入，沿用图集高度。')
    for k in west.ANNEXES:
        annotate(k,sources(CTBUH+'47780',CTBUH+'47779'),
                 '四栋配楼向南及内街分级退台，北排 108.8 米、南排 80 米。退距、各级标高和种植按公开图像估绘。')
    annotate('H0400','', '天幕向南连续下弯，玻璃、外墙与肋条按同一曲面估绘。网格间距、裙房接口和支撑无施工尺寸。')
    annotate('H0410','', '保留西南侧弧形翼楼和开敞拱口，增补南侧多层花园步廊、阶梯、弧形展演空间和采光顶。按展模和设计图估绘。')
    for k in (*east.CEC,'H0302','H0301','I0104'):
        annotate(k,IMAGE,notes[k][5]+' 屋面格栅、庭院和入口绿化为估绘。')
    for k in stats['east']['low_roofs']:
        annotate(k,IMAGE,'按影像区分浅色和蓝灰屋面，低层建筑用途及保留期限待核。')
    for k in stats['lake']['refined_roofs']:
        annotate(k,lake.PIC,'依据已登记轮廓与公开影像细化屋顶、沿街立面和绿化。沿用原主体高度，女儿墙、机房和景观为示意。')
    for k,label in lake.NAMES.items():
        assert k in changed and not rows[k][1]
        rows[k][1]=label
        rows[k][12]='OpenFreeMap / OSM · POI 与建筑轮廓对照'
        refs[k]=sources(refs[k],'https://www.openstreetmap.org/#map=17/22.5266/113.9850')
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name,PRIOR).decode('utf-8-sig'))))
        for row in table[1:]:
            k=row[0]
            if k not in changed:continue
            row[1]=rows[k][1]
            if i==0:
                if k in lake.NAMES:row[12]=rows[k][12]
                row[13]=sources(row[13],refs[k])
            else:row[7:10]=notes[k][3:]
        with (WORK/name).open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)
    return len(changed)


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    extra=base[0]['extras']
    groups=extra['hqAtlasProjects']|extra['revisionProjects']
    skip={groups[k] for k in (*west.ANNEXES,*east.CODES)}
    skip.update({east.BRIDGES,axis.CIVIC+'/Planted rooms'})
    skip.update(groups['H0400']+'/'+name for name in west.OLD_ROOF)
    old={m['name'] for m in base[0]['meshes']}
    for path in skip:assert any(n==path or n.startswith(path+'/') for n in old),path
    s=scene()
    sw.palette(s)
    axis.palette(s)
    d=data('osm/district-refined.json.gz')
    landscape,roads=axis.build(s,base,plans)
    print('Campus',landscape,flush=True)
    stats={'axis':landscape,'annex_areas_m2':west.annexes(s,groups,plans,rows),
           'citic':west.vault(s,groups['H0400']),'c':west.tower_c(s),
           'carbon':east.carbon(s,plans),'east':east.gardens(s,plans,rows,roads,d)}
    east.roofs(s,groups,plans,rows)
    stats['lake']=lake.build(s,plans,rows,d)
    stats['tile']=s.save(WORK/'district.glb')
    print('Addition',stats['tile'],flush=True)
    doc,blob=combine(base,read_glb(WORK/'district.glb'),axis.retain_coast(base),replace_paths=skip)
    for path in (axis.AXIS,east.GARDENS,east.COURT,east.BRIDGES,*(groups[k] for k in east.CODES)):
        node,=[n for n in doc['nodes'] if n['name']==path.split('/')[-1]]
        node.setdefault('extras',{})['atlasStage']=2
    new={m['name'] for m in doc['meshes']}
    for path in skip:
        assert not any(n in new for n in old if n==path or n.startswith(path+'/')) or path==east.BRIDGES,path
    assert all(n in new for n in old if n.startswith('Projects/Tower C/'))
    e=doc['extras']
    stats['updated_notes']=register(e,stats)
    assert len(e['cityIndex'])==len(rows)==5661
    for r in e['cityIndex']:assert r[3:11]==rows[r[0]][3:11]
    names={groups[k]:k for k in (*west.ANNEXES,'H0400','H0410','H0310','H0311',*east.CODES,*east.JD_IDS)}
    top={}
    for path,v,f in meshes(doc,blob):
        for name,k in names.items():
            if path==name or path.startswith(name+'/'):top[k]=max(top.get(k,0),float(v[:,1].max()))
    stats['geometry_tops_m']={k:round(t,2) for k,t in top.items()}
    print(stats['geometry_tops_m'],flush=True)
    for k in names.values():assert abs(top[k]-rows[k][5])<.32,(k,top[k],rows[k][5])
    e['estuaryReview']=stats
    verify(doc,blob,WORK)
    write_glb(OUT/MODEL,doc,blob)
    for t in TABLES:(OUT/t).write_bytes((WORK/t).read_bytes())
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'核查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['tile'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
