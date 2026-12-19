"""Rebuild the west return of Tower C, OPPO and the OCT senior campus."""
import csv
import hashlib
import io
import json
from math import dist

from build_sites import baseline, scene, OUT, previous, TABLES
from atlas2_audit import ROOT, MODEL, data, meshes
from build_atlas2 import verify
from build_directory_atlas import read_glb, write_glb, combine, register
import tower_c_wrap as wrap
import oppo_canopy as oppo
import oct_secondary as school

PRIOR='48c06d1'
DIGEST='414ce933da1b49b6c12fc053fb0ecab8581ec78cbea9948e39a0d09a7410d210'
WORK=ROOT/'dist/prism'
REPORT=OUT/'三处形体复核'


def sources(*values):
    return ' | '.join(dict.fromkeys(s for v in values for s in v.split(' | ') if s))


def index(e):
    rows={r[0]:r for r in e['cityIndex']}
    notes=e['metrics']
    refs=e['revisionSources']
    notes['H0311'][5]=wrap.DETAIL
    notes['H0410'][5]='西南侧玻璃基座沿西塔弧檐退台。庭院及穿行空间保留，四角最高绿化露台面 16.85 米，尺度为估绘。'
    for k in ('H0311','H0410'):
        refs[k]=sources(refs[k],wrap.SOURCE,wrap.AERIAL,'https://www.skyscrapercenter.com/building/x/40115',
                        'https://www.skyscrapercenter.com/building/x/40116')
    notes['I0140'][3:]=['CTBUH 公开高度约 199.8 米，沿用图鉴 199.75 米，另三峰估高',
                         '四个弧形冠顶和两道下凹连接参考方案与施工航片',oppo.NOTE]
    refs['I0140']=sources(refs['I0140'],oppo.HEIGHT,oppo.DESIGN,oppo.AERIAL)
    for k,part in school.CODES.items():
        rows[k][1]=school.TITLE+' · '+part
        rows[k][11:13]=['航片参考 · 估绘',school.EVIDENCE]
        refs[k]=sources(refs[k],school.SOURCE,school.MAP)
        notes[k][4:]=['中部方形天窗按影像估绘' if k=='B0715' else '按影像估绘屋面、女儿墙和楼梯间',school.NOTE]
        e['evidenceGrades'][k]='航片与底图 · 局部估绘'
    # The original triangular footprint masked the west end of the taller block.
    p=school.WEST
    e['footprints']['B0716']=[list(p.exterior.coords)[:-1]]
    rows['B0716'][3:5]=[round(float(c),1) for c in p.centroid.coords[0]]
    rows['B0716'][7:11]=[round(float(c),1) for c in p.bounds]
    corners=p.minimum_rotated_rectangle.exterior.coords
    lengths=sorted([round(dist(corners[i],corners[i+1]),1) for i in (0,1)],reverse=True)
    notes['B0716'][:4]=[*lengths,round(p.area,2),'沿用原范围 CNBH2020 估高 27.8 米，重划基底后未实测']
    entries=[]
    for k,part,p,h in school.EXTRAS:
        project=school.PREFIX+k
        refs[k]=sources(school.SOURCE,school.MAP)
        e['revisionProjects'][k]=project
        e['evidenceGrades'][k]='航片与底图 · 估绘'
        roof,detail={
            'OC103':('北端白色连拱顶棚','屋面位置据影像判读，拱数、柱距和净高为示意。'),
            'OC104':('田径场东侧长条顶盖','看台台阶、顶盖和支撑按影像估绘。')
        }.get(k,('沿街折线屋面和格栅按影像估绘',school.NOTE))
        entries.append(dict(id=k,name=school.TITLE+' · '+part,type='校园建筑',
            x=p.centroid.x,y=p.centroid.y,h=h,min_h=0,bbox=list(p.bounds),
            loops=[list(p.exterior.coords)[:-1]],group=project,source=refs[k],
            mode='航片参考 · 估绘',evidence=school.EVIDENCE,roof=roof,exterior=detail,
            height_basis='按航片屋顶偏移和邻楼比例估高，未实测' if k in ('OC101','OC102') else '依设施比例估高，未实测'))
    additions=register(e,entries)
    changed=set(school.CODES)|{'H0311','H0410','I0140'}
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name,PRIOR).decode('utf-8-sig'))))
        for r in table[1:]:
            k=r[0]
            if k not in changed:continue
            r[1]=rows[k][1]
            if i==0:
                r[3:13]=rows[k][3:13]
                r[13]=sources(r[13],refs[k])
                r[14]=e['revisionProjects'].get(k) or e['hqAtlasProjects'][k]
            else:
                r[2:5]=notes[k][:3]
                r[7:10]=notes[k][3:]
        table.extend(additions[i])
        with (WORK/name).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows(table)


def build():
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    s=scene()
    d=data('osm/district-refined.json.gz')
    skip=wrap.REMOVE|{oppo.GROUP}|{school.PREFIX+k for k in school.CODES}
    old={m['name'] for m in base[0]['meshes']}
    def inside(name,key):
        return name==key or name.startswith(key+'/')
    for key in skip:assert any(inside(n,key) for n in old),key
    stats={'tower_c':wrap.build(s,plans,d),'oppo':oppo.build(s,plans,d),
           'oct_school':school.build(s,plans,rows,d)}
    print(stats,flush=True)
    stats['tile']=s.save(WORK/'rebuilt.glb')
    doc,blob=combine(base,read_glb(WORK/'rebuilt.glb'),{},replace_paths=skip)
    new=[m['name'] for m in doc['meshes']]
    for key in skip:
        assert sorted(n for n in new if inside(n,key))==sorted(n for n in s.groups if inside(n,key)),key
    node,=[n for n in doc['nodes'] if n['name']=='OPPO Headquarters']
    node.setdefault('extras',{})['atlasStage']=1
    e=doc['extras']
    index(e)
    updated={r[0]:r for r in e['cityIndex']}
    assert len(updated)==len(rows)+len(school.EXTRAS)
    assert all(updated[k]==r for k,r in rows.items() if k not in school.CODES)
    names={e['hqAtlasProjects'][k]:k for k in ('H0311','H0310','H0410')}
    for k in ['I0140',*school.CODES,*(a[0] for a in school.EXTRAS)]:
        names[e['revisionProjects'][k]]=k
    top={}
    for path,v,f in meshes(doc,blob):
        for key,k in names.items():
            if inside(path,key):
                top[k]=max(top.get(k,0),float(v[:,1].max()))
    assert all(abs(top[k]-updated[k][5])<.05 for k in names.values()),top
    stats['heights_m']={k:round(val,2) for k,val in top.items()}
    stats['inventory']=len(updated)
    print(stats['heights_m'],flush=True)
    e['contourReview']=stats
    verify(doc,blob,WORK)
    write_glb(OUT/MODEL,doc,blob)
    for name in TABLES:(OUT/name).write_bytes((WORK/name).read_bytes())
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'核查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['tile'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
