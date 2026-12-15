"""Rebuild the park, road and tall-building revision directly from 751c5e0."""
import csv,hashlib,io,json,subprocess
from pathlib import Path
import shapely as sp
from atlas2_audit import ROOT, MODEL, data, shape, meshes, write_csv
from build_atlas2 import verify, TABLES
from build_directory_atlas import combine, read_glb, write_glb
from build_houhai import source
from replace_mapped_parts import crop_parts
from scene import Scene
from yuehai_streets import surface
import yuehai_facades,atlas2_sites,talent_park as park,atlas_landmarks as city

OUT=ROOT/'全景建筑版'
WORK=ROOT/'dist'/'talent'
REPORT=OUT/'湖岸与高楼复核'
PRIOR='751c5e0'
DIGEST='1ef546749da3390a549d411b01fc1116587d585cb8919caa9dc54359df766822'
REVIEW={
 'Q072':'该期航片北段为成排浅色屋面，南侧可见施工区域。未据此认定公园边线或永久塔楼。',
 'Q253':'靠近场地南侧道路和临时屋面，地表初筛为疑似裸土。影像日期和最终用途待核。',
 'Q331':'邻近树木与既有构筑物，暂保留林下与开放空间，未见足以独立补楼的证据。',
 'Q288':'中兴东侧可辨低层屋面及作业场地。缺乏竣工证明，原八个方案体量仍只在含方案时显示。',
}
def previous(name):
    return subprocess.check_output(['git','show',PRIOR+':全景建筑版/'+name],cwd=ROOT)

def build():
    WORK.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    store=Path(subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=ROOT,text=True).strip())
    path=store/'lfs'/'objects'/DIGEST[:2]/DIGEST[2:4]/DIGEST
    assert DIGEST.encode() in previous(MODEL) and hashlib.sha256(path.read_bytes()).hexdigest()==DIGEST
    base=read_glb(path)
    e=base[0]['extras']
    plans={k:sp.orient_polygons(shape(v)) for k,v in e['footprints'].items()}
    rows={r[0]:r for r in e['cityIndex']}
    tall=[k for k,r in rows.items() if not r[1] and r[5]-r[6]>=150]
    evidence=data('houhai/metric-evidence.json.gz')['records']
    d=data('osm/district-refined.json.gz')
    s=Scene()
    atlas2_sites.material(s)
    yuehai_facades.material(s)
    park.palette(s)
    replace=crop_parts(*base,[*park.PARK_IDS,*city.REMAKE])
    stats=park.build(s,base,replace,plans)
    stats['baidu_sections']=city.prove_baidu(base,plans)
    assert min(min(x) for x in stats['baidu_sections'].values())>.92
    assert stats['track_water_overlap_m2']==0 and stats['path_road_overlap_m2']==0
    print(stats,flush=True)
    stats['shelter_posts']={}
    road_audit=[]
    with (OUT/'2.0复核'/'道路交叠待查.csv').open(encoding='utf-8-sig') as f:
        for old in list(csv.reader(f))[1:]:
            k=old[0]
            p=plans[k]
            bounds=p.buffer(6).bounds
            car,walk,viaduct=[surface(d,m,bounds) for m in ('road','path','viaduct')]
            if k in city.SHELTERS:
                assert evidence[k]['attrs']['class']=='roof'
                stats['shelter_posts'][k]=city.canopy(s,k,p,car.union(viaduct),walk)
                verdict='源属性为顶棚，改为架空。柱位避让车行与步行投影'
            else:
                verdict='入口与实际层级待核，保留原轮廓'
            road_audit.append([k,*[round(q.intersection(p).area,2) for q in (car,walk,viaduct)],verdict,source(*rows[k][3:5])])
    write_csv(REPORT/'道路分层核对.csv','编号 车行道投影㎡ 步道投影㎡ 桥面投影㎡ 处理 位置',road_audit)
    for k in city.OFFICES:
        p=plans[k]
        high=[v for j,v in plans.items() if j!=k and rows[j][5]>35 and abs(rows[j][3]-rows[k][3])<130 and p.distance(v)<1]
        city.office(s,k,p,rows[k][5],evidence[k]['attrs']['num_floors'],sp.union_all(high))
    city.eiffel(s)
    stats['tile']=s.save(WORK/'changes.glb')
    print(stats['tile'],flush=True)
    oldname=next(m['name'] for m in base[0]['meshes'] if m['name'].startswith('Buildings/Map inventory/B2537 '))
    doc,blob=combine(base,read_glb(WORK/'changes.glb'),replace,replace_paths={park.BRIDGES,oldname})
    e=doc['extras']
    rows={r[0]:r for r in e['cityIndex']}
    levels={}
    def amend(k,title,group,method,exterior,detail,grade):
        r=rows[k]
        r[1]=title
        r[11]=method
        r[12]=detail
        e['metrics'][k][4:]=[detail,exterior]
        if group:e['revisionProjects'][k]=group
        links=[i['url'] for i in evidence.get(k,{}).get('osm_refs',[])]
        e['revisionSources'][k]=' | '.join([*links,source(*r[3:5])])
        levels[k]=grade
    for k,(title,_) in city.OFFICES.items():
        n=evidence[k]['attrs']['num_floors']
        detail='地图与项目原有楼名' if k=='B2537' else '按地图方位暂称，正式名称待核'
        if k in ('B2985','B2986'):detail='与 A 座轮廓直接共边，分段记录，独立楼数待核'
        amend(k,title,city.ROOT+k,'地图轮廓与分层幕墙',f'底图属性 {n} 层，幕墙、收口与屋面按轮廓估绘',detail,'地图轮廓 · 细部估绘')
    for k,side in zip(city.FUSED,['西','东']):
        amend(k,'百度国际大厦东塔'+side+'侧相接部件',None,'并入已有东塔外观',
              '四层水平截面核对后沿用主塔，保留原始平面编号和标高',
              '与主塔共边，原部件与专模重叠，方位为检索描述','截面复核 · 共用模型')
    for k in city.SHELTERS:
        name='后海架空顶棚' if k=='B0368' else '东侧园路廊架 · '+{'B1293':'南段','B1295':'中段','B1297':'北段'}[k]
        amend(k,name,city.ROOT+k,'顶棚与立柱','顶棚底面约 4.49 米，立柱位置为示意','按源数据 roof 属性解释，名称按位置暂称','地图属性 · 构造估绘')
    for k in park.PARK_IDS:
        label={'B0471':'人才公园西南岸服务建筑','B0597':'人才公园西岸临湖建筑'}.get(k,'人才公园北岸张拉篷 · '+k)
        amend(k,label,park.LAND+'/Pavilions/'+k,'航片参考外形',
              '篷顶与支柱按轮廓示意' if k in park.SHADE else '按地图保留平面轮廓，屋面与门廊估绘',
              '按方位及外观暂称，未确认实际运营名称','航片参考 · 构造估绘')
    amend('B2982','世界之窗 · 埃菲尔铁塔',city.TOWER,'影像参考地标','四脚、弧拱、桁架、观景台及塔尖按比例估绘',
          '世界之窗内塔位与形体识别，现场尺寸未核实','位置核对 · 比例估绘')
    rows['B2982'][5]=108
    e['metrics']['B2982'][3]='按约三分之一比例估绘，原地图值 170 m，待实测'
    for k,note in city.WATCH.items():
        levels[k]='待核 · 沿用原状'
        e['metrics'][k][4]=note
    for point in e['openParcels']:
        if point['id'] in REVIEW:point['review']=REVIEW[point['id']]
    # Track location evidence separately from quantitative height and façade evidence.
    coverage=[]
    for k,r in rows.items():
        name=r[1]
        if k not in levels:
            m=e['metrics'][k]
            if e['atlasStages'].get(k)==2:level='方案情景'
            elif e['atlasStages'].get(k)==1:level='在建情景'
            elif '类型化' in r[11] or '估高' in r[11]:level='通用模型'
            elif '估' in str(m[3:]):level='含估绘'
            else:level='按条目依据'
            levels[k]=level
        coverage.append([k,name,levels[k],r[5],e['metrics'][k][3],r[11],e['metrics'][k][4]])
    write_csv(REPORT/'全图数据口径.csv','编号 名称 依据分类 顶标高m 高度说明 形体依据 说明',coverage)
    write_csv(REPORT/'高层部件核对.csv','编号 定位名称 原顶部m 采用顶部m 底部m 层数或空 依据分类 复核结论 参考位置',
              [[k,rows[k][1],170 if k=='B2982' else rows[k][5],rows[k][5],rows[k][6],evidence[k]['attrs'].get('num_floors',''),levels[k],e['metrics'][k][4],source(*rows[k][3:5])] for k in tall])
    e['evidenceGrades']=levels
    e['talentReview']=stats
    e['sharedTowerComponents']={k:'B2740' for k in city.FUSED}
    for i,filename in enumerate(TABLES):
        table=list(csv.reader(io.StringIO(previous(filename).decode('utf-8-sig'))))
        for r in table[1:]:
            k=r[0]
            if k not in city.REMAKE+park.PARK_IDS+list(city.WATCH):continue
            r[1]=rows[k][1]
            r[5]=str(rows[k][5])
            if i==0 and k not in city.WATCH:
                r[11:13]=rows[k][11:13]
                r[13]+=' | '+e['revisionSources'][k]
                r[14]=city.BAIDU if k in city.FUSED else e['revisionProjects'][k]
            elif i==1:r[7:10]=e['metrics'][k][3:]
        with (OUT/filename).open('w',newline='',encoding='utf-8-sig') as fp:csv.writer(fp).writerows(table)
    stats['initial_tall']=len(tall)
    stats['named']=sum(bool(r[1]) for r in rows.values())
    stats['reviewed_parcels']=sum('review' in p for p in e['openParcels'])
    (REPORT/'几何检查.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    verify(doc,blob,OUT)
    write_glb(OUT/MODEL,doc,blob)
    verify(*read_glb(OUT/MODEL),OUT)
    print('Model hash',hashlib.sha256((OUT/MODEL).read_bytes()).hexdigest())
if __name__=='__main__':
    build()
