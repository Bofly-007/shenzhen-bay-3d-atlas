"""Rebuild the Shenwan corridor against the local 763bafe inventory."""
import csv
import hashlib
import io
import json
from build_sites import baseline,scene,OUT,previous,TABLES
from atlas2_audit import ROOT,MODEL,data,meshes
from build_atlas2 import verify
from build_directory_atlas import read_glb,write_glb,combine
from build_contours import sources
from ctower_quadrangle import SOURCE as CONCEPT
import tower_c_wrap as wrap
import c_south_garden as gardens
import oppo_canopy as oppo
import shenwan_courts as sw
import bank_district as banks

PRIOR='763bafe'
DIGEST='f26f8b0eba35a651c5c9f88b1913d6c4b01036f055bb64ae88018173405e0a84'
WORK=ROOT/'dist/ribbon'
REPORT=OUT/'街区与总部复核'


def register(e):
    rows={r[0]:r for r in e['cityIndex']}
    notes=e['metrics']
    refs=e['revisionSources']
    changes={}
    def annotate(k,ref,text):
        refs[k]=sources(refs.get(k,''),ref)
        notes[k][5]=text
        changes[k]=text
    for k in ('H0311','H0310','H0410'):
        annotate(k,sources(CONCEPT,wrap.SOURCE,wrap.AERIAL),{
        'H0311':'连续弧檐据展模与封顶照片重新放样，背面开间、檐口进深和金属分格按方案估绘。',
        'H0310':'保留东塔主楼轮廓，依据中庭透视图重绘塔底玻璃、外挑楼板及种植带，层高和退距为估绘。',
        'H0410':'西南侧弧檐顺接玻璃基座，北侧台地与庭院按方案和封顶照片估绘。最高建筑露台 16.85 米。'}[k])
    annotate('I0140',oppo.DESIGN,'四个冠顶与连体曲面统一采用深蓝灰玻璃。门厅和斜向通道据方案估绘，外部场地对应施工期影像。')
    for k,name in sw.SCHOOLS.items():
        rows[k][1]=name
        rows[k][12]='学校名称参照 OpenFreeMap 校园点，分栋按方位标识，实际用途待核。'
        notes[k][4]='按航片估绘采光、设备格栅和屋面，设施与楼层为示意。'
        annotate(k,sources(sw.SCHOOL_MAP,sw.SCHOOL_PIC),'保留地图基底。院落、教学楼遮阳与邻近运动场据航片估绘。')
    for k in sw.HOMES+sw.DC+sw.LOW:
        r=rows[k]
        link='https://www.arcgis.com/home/webmap/viewer.html?center=%.5f,%.5f&level=19&basemap=satellite'%(113.946+r[3]/102832,22.5192+r[4]/111320)
        detail='按影像估绘林庭、屋面和立面，保留地图的建筑基底与原有高度。' if k in sw.HOMES else '按施工期航片估绘场内通道和屋顶分区，单栋功能和现状待核。'
        if k in sw.DC and r[1]:detail='按航片估绘屋面收边和相邻院落，地面细节为示意。'
        annotate(k,link,detail)
        if k in sw.HOMES and r[1] and r[2]=='写字楼':
            r[2]='住宅'
        e['evidenceGrades'].setdefault(k,'底图与航片 · 局部估绘')
    for k in banks.CODES:
        if k=='B3021':
            text='参考三鑫科技近景，重绘六列圆弧开间、三角折面和分段退台，模块尺寸为估绘。'
        elif k in banks.CODES[1:11]:
            text='配楼立面格栅、层间浅色边框、屋面设备和种植据建设影像估绘。'
        elif k in ('B3018','B2748'):
            text='圆角塔身补分层遮阳、设备百叶和内收塔冠。屋顶格构与幕墙间距参考航片估绘。'
        elif k=='H0400':text='按在建影像细化弧形天幕的纵向支承和斜撑，构件尺寸为示意。'
        else:text='保留中庭采光口，增补屋顶铺装、设备区与绿化，分区边界为估绘。'
        annotate(k,sources(banks.BANK_PIC,banks.FACADE if k=='B3021' else ''),text)
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name,PRIOR).decode('utf-8-sig'))))
        for row in table[1:]:
            k=row[0]
            if k not in changes:continue
            row[1]=rows[k][1]
            if i==0:
                if k in sw.SCHOOLS:row[12]=rows[k][12]
                if k in sw.HOMES and rows[k][2]=='住宅':row[2]='residential'
                row[13]=sources(row[13],refs[k])
            else:row[7:10]=notes[k][3:]
        with (WORK/name).open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(table)
    return changes


def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    base,plans,rows=baseline(PRIOR,DIGEST)
    skip=gardens.REPLACE | banks.REPLACE | {oppo.GROUP}|{sw.octs.PREFIX+k for k in sw.SCHOOLS}
    old={m['name'] for m in base[0]['meshes']}
    for key in skip:assert any(n==key or n.startswith(key+'/') for n in old),key
    s=scene()
    sw.palette(s)
    d=data('osm/district-refined.json.gz')
    stats={'tower_c':wrap.build(s,plans,d,gardens.garden),
           'oppo':oppo.build(s,plans,d,smoked=True),
           'schools':sw.schools(s,d,plans,rows),'homes':sw.housing(s,d,plans,rows),
           'forecourts':sw.lots(s,d,plans,rows),
           'banks':banks.build(s,plans,rows,d,base[0]['extras']['hqAtlasProjects'])}
    stats['banks']['moved_intersection_trees']=banks.relocate(base,d,plans)
    print(stats,flush=True)
    stats['tile']=s.save(WORK/'district.glb')
    doc,blob=combine(base,read_glb(WORK/'district.glb'),{},replace_paths=skip)
    for k in ['OPPO Headquarters','OPPO east yards']:
        node,=[n for n in doc['nodes'] if n['name']==k]
        node.setdefault('extras',{})['atlasStage']=1
    new=[m['name'] for m in doc['meshes']]
    for key in skip:
        def inside(n):return n==key or n.startswith(key+'/')
        assert sorted(filter(inside,new))==sorted(filter(inside,s.groups)),key
    mat={m['name']:m for m in doc['materials']}
    mat['Bay2 roadGrey']['pbrMetallicRoughness']['baseColorFactor']=mat['Road surface']['pbrMetallicRoughness']['baseColorFactor']
    e=doc['extras']
    changes=register(e)
    assert len(e['cityIndex'])==len(rows)==5661
    for r in e['cityIndex']:
        assert r[3:11]==rows[r[0]][3:11]
    names={e['hqAtlasProjects'][k]:k for k in ('H0311','H0310','H0410',*banks.CODES)}
    for k in ['I0140',*sw.SCHOOLS]:names[e['revisionProjects'][k]]=k
    top={}
    for path,v,f in meshes(doc,blob):
        for key,k in names.items():
            if path==key or path.startswith(key+'/'):top[k]=max(top.get(k,0),float(v[:,1].max()))
    stats['geometry_tops_m']={k:round(t,2) for k,t in top.items()}
    print(stats['geometry_tops_m'],flush=True)
    assert all(abs(top[k]-rows[k][5])<(.3 if k in banks.CODES else .05) for k in names.values())
    stats['updated_notes']=len(changes)
    e['ribbonReview']=stats
    verify(doc,blob,WORK)
    write_glb(OUT/MODEL,doc,blob)
    for t in TABLES:(OUT/t).write_bytes((WORK/t).read_bytes())
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'核查结果.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats['tile'],hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())


if __name__=='__main__':build()
