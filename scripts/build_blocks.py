"""Regenerate the street, campus and skyline revision from the last local Git model."""
import csv,hashlib,io,json,subprocess
from pathlib import Path
import shapely as sp
from atlas2_audit import ROOT,MODEL,data,shape,write_csv,meshes
from build_atlas2 import verify,TABLES
from build_directory_atlas import combine,read_glb,write_glb,register
from build_houhai import source
from replace_mapped_parts import crop_parts
from scene import Scene
import atlas2_sites,talent_park,oppo_revision,deepbay_financial,bay_blocks as blocks,szu_tech

OUT=ROOT/'全景建筑版'
WORK=ROOT/'dist'/'blocks'
REPORT=OUT/'街坊与地标复核'
PRIOR='054a4a8'
DIGEST='8d4212f5682069e0fd8f60b050061e18e3b269bcb9d2ca6a5985082d9f28e634'
REVIEW={
    'Q022':'中海外北侧可辨低层沿街屋面及院落。受周边高楼投影影响，裙房边界和高度为估绘。',
    'Q075':'大家保险总部西侧铺地、转弯车道和入口花园，线形按影像估绘。',
    'Q105':'大家保险总部南侧临街入口及小型绿地，保留步行空间。',
    'Q186':'春茧西北角三角绿地、折线平台和铺地，台阶标高暂估。',
    'Q093':'滨海之窗南侧有环形铺地和绿化，保留庭院。',
    'Q130':'滨海之窗住宅之间可见水面与树冠，泳池边缘暂估。',
    'Q146':'漾日湾畔弧形住宅漏建。按屋顶位移估绘五个相连排列的区段，非正式分栋。',
    'Q386':'校舍及住宅间院落，受楼影遮挡，保留树木和通行空间，具体用途待核。',
    'Q002':'钢结构博物馆西侧可见基坑和施工临建，按影像时点表现。',
    'Q009':'中海油南侧施工地。基坑支护结构仅示意，当前进度待核。',
    'Q024':'中海油东南侧可辨临时屋面，低层体量按影像估绘。',
    'Q074':'中建钢构北侧能辨场地及通道，按施工场地示意。',
    'Q399':'接近施工围合边缘与道路，暂按通道及周边临建表达。',
    'Q366':'喜之郎钻石塔附近可见低层作业用房，当前状态待核。'
}

def previous(name):
    return subprocess.check_output(['git','show',PRIOR+':全景建筑版/'+name],cwd=ROOT)

def update_tables(e,records,notes):
    # Replace known rows in place so all unrelated index positions stay identical.
    pack={'cityIndex':[],'metrics':{},'footprints':{}}
    result=register(pack,records)
    existing={r[0]:r for r in e['cityIndex']}
    for item,new in zip(records,pack['cityIndex']):
        k=new[0]
        if k in existing:existing[k][:]=new
        else:e['cityIndex'].append(new)
        e['revisionProjects'][k]=item['group']
        e['revisionSources'][k]=item['source']
        e['evidenceGrades'][k]='方案与照片 · 局部估绘' if k in ('I0140','P0005') else '地图与航片 · 高度估绘'
    for field in ['footprints','metrics']:e[field].update(pack[field])
    for k,(zone,detail) in notes.items():
        e['metrics'][k][4:]=['按航片分区，沿用主体标高，局部机房和女儿墙可能高于该值',detail]
        e['revisionSources'][k]=source(*existing[k][3:5])
        e['evidenceGrades'][k]='航片参考 · 细部估绘'
    for i,name in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(name).decode('utf-8-sig'))))
        indexed={r[0]:r for r in table[1:]}
        for r in result[i]:
            k=r[0]
            if k in indexed:
                if not i and indexed[k][13] and indexed[k][13] not in r[13]:
                    r[13]=indexed[k][13]+' | '+r[13]
                indexed[k][:]=r
            else:table.append(r)
        for k,(zone,detail) in notes.items():
            if i:indexed[k][8:10]=e['metrics'][k][4:]
            else:indexed[k][13]+=' | '+e['revisionSources'][k]
        with (OUT/name).open('w',newline='',encoding='utf-8-sig') as fp:csv.writer(fp).writerows(table)
    write_csv(REPORT/'屋顶与立面.csv','编号 区域 原名称 主体标高m 说明 影像位置',
              [[k,zone,existing[k][1],existing[k][5],detail,e['revisionSources'][k]] for k,(zone,detail) in notes.items()])

def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    store=Path(subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=ROOT,text=True).strip())
    path=store/'lfs'/'objects'/DIGEST[:2]/DIGEST[2:4]/DIGEST
    assert DIGEST.encode() in previous(MODEL) and hashlib.sha256(path.read_bytes()).hexdigest()==DIGEST
    base=read_glb(path)
    e=base[0]['extras']
    rows={r[0]:r for r in e['cityIndex']}
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    d=data('osm/district-refined.json.gz')
    w=data('houhai/waterfront.json.gz')
    s=Scene()
    atlas2_sites.material(s)
    talent_park.palette(s)
    blocks.materials(s)
    replace=crop_parts(*base,blocks.REMAKE)
    records=[deepbay_financial.build(s),oppo_revision.build(s)[0]]
    for a in records:plans[a['id']]=shape(a['loops'])
    skip={a['group'] for a in records}
    skip.update(m['name'] for m in base[0]['meshes'] if m['name'].startswith('Buildings/Map inventory/B0472 '))
    land=blocks.Grounds(s,d,plans,(-1555,-1080,-256,600))
    blocks.residences(s,plans,land,records)
    blocks.plaza_work(s,plans,land,records)
    blocks.museum(s,plans,land,records,base)
    stats=blocks.east(s,base,plans,d,w,records[1])
    stats['courtyard_trees']=land.planted
    stats['clearance']={}
    for a in records:
        k=a['id']
        p=shape(a['loops'])
        road=blocks.surface(d,'road',p.bounds)
        overlap=sum(p.intersection(q).area for j,q in plans.items() if j!=k and q.intersects(p))
        road_area=p.intersection(road).area
        assert overlap<.02 and (road_area<.02 or k=='G0029'),(k,overlap,road_area)
        stats['clearance'][k]=dict(buildings_m2=round(overlap,3),roads_m2=round(road_area,3))
    assert stats['cycle_road_m2']==stats['cycle_water_m2']==0
    print(stats,flush=True)
    notes,more=szu_tech.build(s,base,d,plans,rows,replace,skip)
    stats.update(more)
    stats['tile']=s.save(WORK/'changes.glb')
    print(more,stats['tile'],flush=True)
    doc,blob=combine(base,read_glb(WORK/'changes.glb'),replace,replace_paths=skip)
    e=doc['extras']
    for record in records[:2]:
        nodes=[n for n in doc['nodes'] if n['name']==record['group'].split('/')[-1]]
        assert len(nodes)==1
        nodes[0]['extras']={'atlasStage':1}
    update_tables(e,records,notes)
    sites=[]
    for pt in e['openParcels']:
        k=pt['id']
        if k in REVIEW:
            pt['review']=REVIEW[k]
            sites.append([k,pt['e'],pt['n'],pt['review'],source(pt['e'],pt['n'])])
    assert len(sites)==len(REVIEW)
    write_csv(REPORT/'地块判读.csv','编号 东向m 北向m 判读及限制 影像位置',sites)
    stats.update(inventory=len(e['cityIndex']),named=sum(bool(r[1]) for r in e['cityIndex']),
                 reviewed=sum('review' in pt for pt in e['openParcels']))
    tops={}
    paths={**{a['group']:a['h'] for a in records},szu_tech.TECH+'South tower':246,szu_tech.TECH+'North tower':195}
    for group,v,f in meshes(doc,blob):
        for prefix in paths:
            if group==prefix or group.startswith(prefix+'/'):
                tops[prefix]=max(tops.get(prefix,0),float(v[:,1].max()))
    print(tops,flush=True)
    for key,target in paths.items():assert abs(tops[key]-target)<.08,(key,tops[key],target)
    stats['tops']=tops
    e['blocksReview']=stats
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    (REPORT/'几何检查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Model hash',hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())
if __name__=='__main__':build()
