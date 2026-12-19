"""Rebuild five local areas from the 7e38eb1 atlas, without modifying other sites."""
import csv
import hashlib
import io
import json
from build_sites import baseline, scene, OUT, previous, TABLES, trim
from atlas2_audit import ROOT, MODEL, data, meshes
from build_atlas2 import verify
from build_directory_atlas import read_glb, write_glb, combine
from build_contours import sources
from replace_mapped_parts import crop_parts
import shenwan_courts as sw
import super_campus as ax
import survey_hq as hq
import shahe_east_homes as bs
import east_bank_ponds as ep

PRIOR='7e38eb1'
DIGEST='46109cbafcb76d4d71903a5503dbcd81d450300af5afd4fa07ea599b78a3acbf'
WORK=ROOT/'dist/survey'
REPORT=OUT/'招行与沙河东路复核'


def register(e,stats):
    rows={r[0]:r for r in e['cityIndex']}
    notes=e['metrics']
    refs=e['revisionSources']
    changed=set()
    def annotate(k,ref,note):
        refs[k]=sources(refs.get(k,''),ref)
        notes[k][5]=note
        changed.add(k)
    for k,levels in stats['bank'].items():
        h='、'.join(map(str,levels))
        annotate(k,hq.LINK,'按分段地图轮廓及实景重建，三条圆端体量并列，由外向内分别约 '+h+' 米。层间窗带与设备为估绘。')
    annotate('H0410','', '南侧保留主拱口和地面通道，东侧低层连贯收边。露台、台阶及景观依获选方案估绘，施工细节待核。')
    for k in hq.HUI:
        text=('保留主塔梯形冠框，屋面中央圆形构件和辐射格架参考影像估绘。' if k=='B2761'
              else '按图集原轮廓与航片细化屋顶设备、开间和阳台，未逐户实测。' if k in hq.HOMES
              else '按原有轮廓细化商业基座、庭园、楼顶设备和街道衔接，具体构造为估绘。')
        annotate(k,hq.PHOTO,text)
    for k,(height,detail) in stats['homes']['heights'].items():
        assert rows[k][5]==5
        rows[k][1]=bs.NAMES[k]
        rows[k][5]=height
        rows[k][11:13]=['地图轮廓与影像估绘',detail+'。名称为图集方位说明。']
        e['revisionProjects'][k]=bs.PREFIX+k
        e['evidenceGrades'][k]='航片与底图 · 估高'
        notes[k][3:5]=[detail,'按原始底脚重建，屋顶和立面为影像估绘。']
        annotate(k,ep.PIC if k=='B0657' else bs.PHOTO,'依图上轮廓和影像估绘窗格与屋顶。图集方位名，非官方楼名。')
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name,PRIOR).decode('utf-8-sig'))))
        for r in table[1:]:
            k=r[0]
            if k not in changed:continue
            r[1]=rows[k][1]
            r[5]=str(rows[k][5])
            if i==0:
                if k in bs.NAMES:
                    r[11:13]=rows[k][11:13]
                    r[14]=e['revisionProjects'][k]
                r[13]=sources(r[13],refs[k])
            else:r[7:10]=notes[k][3:]
        with (WORK/name).open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)
    return len(changed)


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    extra=base[0]['extras']
    groups=extra['hqAtlasProjects']|extra['revisionProjects']
    skip=hq.REMOVE|{groups[k] for k in hq.ANNEXES}
    old={m['name'] for m in base[0]['meshes']}
    for path in skip:assert any(n==path or n.startswith(path+'/') for n in old),path
    replace=crop_parts(*base,bs.NAMES)
    stats={'trim':trim(base,plans,rows,replace,bs.NAMES)}
    s=scene()
    sw.palette(s)
    ax.palette(s)
    hq.colors(s)
    d=data('osm/district-refined.json.gz')
    stats['bank']=hq.banks(s,d,groups,plans)
    stats['court']=hq.court(s,base)
    stats['hui']=hq.huiyun(s,plans,rows,groups,d)
    stats['homes']=bs.build(s,d,plans,rows,data('houhai/metric-evidence.json.gz')['records'])
    stats['course']=ep.build(s,base,plans,d,replace)
    stats['tile']=s.save(WORK/'district.glb')
    print('Addition',stats['tile'],flush=True)
    doc,blob=combine(base,read_glb(WORK/'district.glb'),replace,replace_paths=skip)
    new={m['name'] for m in doc['meshes']}
    for path in skip:
        assert not any(n in new for n in old if n==path or n.startswith(path+'/')),path
    assert all(n in new for n in old if n.startswith('Projects/Tower C/') and n not in hq.REMOVE)
    e=doc['extras']
    stats['updated_notes']=register(e,stats)
    active={r[0]:r for r in e['cityIndex']}
    assert len(active)==len(rows)==5661 and e['footprints']==extra['footprints']
    assert e['atlasStages']==extra['atlasStages']
    for k,r in active.items():
        assert r[3:5]==rows[k][3:5] and r[6:11]==rows[k][6:11]
        if k not in bs.NAMES:assert r==rows[k]
    names={groups[k]:k for k in (*hq.ANNEXES,'H0410','H0310','H0311','B2761','B3021')}
    names.update({bs.PREFIX+k:k for k in bs.NAMES})
    top={}
    for path,v,f in meshes(doc,blob):
        for name,k in names.items():
            if path==name or path.startswith(name+'/'):top[k]=max(top.get(k,0),float(v[:,1].max()))
    stats['geometry_tops_m']={k:round(t,2) for k,t in top.items()}
    print(stats['geometry_tops_m'],flush=True)
    for k in names.values():assert abs(top[k]-active[k][5])<.32,(k,top[k],active[k][5])
    e['surveyReview']=stats
    verify(doc,blob,WORK)
    write_glb(OUT/MODEL,doc,blob)
    for t in TABLES:(OUT/t).write_bytes((WORK/t).read_bytes())
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'核查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['tile'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
