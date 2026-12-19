"""Separate observation dates, map labels, and geometric changes at the record level."""
import gzip, re, json,math
from collections import Counter,defaultdict
from atlas2_audit import ROOT,MODEL,shape,write_csv,data,read_glb
from city_poi_names import role
from repair_blocks import REPORT,WORK,sync_tables
from build_sites import links
import shapely as sp
from detail_observation import cell

SPECIAL={'B0515':'深圳清华研究院大楼（A、C 栋）','B0676':'深圳虚拟大学园（A、B 座）',
         'B1334':'建安山海中心大厦','B1335':'敦煌大厦','B1368':'深南电路大厦',
         'B1233':'康佳苑（1、3号楼）','B1349':'博林贡院（1、3栋）','B1041':'深圳邮电会议中心大厦'}
EXTRA={'IER深港产学研基地-东座','IER深港产学研基地-西座','深圳市高新技术产业园区-R2B座'}
def update(doc,dest):
    e=doc['extras']
    prior=read_glb(ROOT/'dist/detail_area/edition'/MODEL)[0]['extras']
    rows={r[0]:r for r in e['cityIndex']}
    old={r[0]:r for r in prior['cityIndex']}
    keys=list(rows)
    ps={k:shape(e['footprints'][k]) for k in keys}
    tree=sp.STRtree(list(ps.values()))
    candidates=defaultdict(list)
    pts=data('houhai/city-poi-evidence.json.gz')['points']
    for f in ['points','urbanpoints']:
        pts.update(json.loads((WORK/(f+'.json')).read_text(encoding='utf8'))['points'])
    for uid,t in pts.items():
        n=t['name'].strip()
        if not role(n,t['tag']) and n not in EXTRA:continue
        if re.search('停车|公厕|服务站|租赁|公司|公寓[(（]|客栈|饭店|酒店式|营业|办公室|民宿|便利|咖啡|充电|小吃|入口|出口|门$|餐馆|小卖|旅店|旅行社',n):continue
        pt=sp.Point(t['xy'])
        ix=tree.query(pt,predicate='within')
        if len(ix)!=1:continue
        k=keys[ix[0]]
        r=rows[k]
        if r[1] or r[11] in ('仅底图参照','影像可见空地暂绘') or r[5]<4 or r[6]>1:continue
        p=ps[k]
        if p.area<90 or p.area>12000 or p.centroid.distance(pt)>max(35,math.sqrt(p.area)*.72):continue
        distance=p.boundary.distance(pt)
        if distance<2.5:continue
        candidates[k].append((n,uid,round(distance,2)))
    names=[]
    used=set(r[1] for r in rows.values() if r[1])
    for k,items in sorted(candidates.items()):
        n=SPECIAL.get(k)
        if n is None:
            if len(set(t[0] for t in items))!=1:continue
            n=items[0][0]
        if n in used:continue
        if k in SPECIAL and len(items)<2:continue
        if rows[k][5]<9 and '大厦' in n:continue
        r=rows[k]
        r[1]=n
        used.add(n)
        r[12]+='。楼名据轮廓内地图点位，待核'
        srcs=['https://map.baidu.com/poi/'+t[1] for t in items]
        e['revisionSources'][k]=links(e['revisionSources'].get(k,''),*srcs)
        names.append([k,n,'、'.join(t[0] for t in items),min(t[2] for t in items),' | '.join(srcs)])
    sync_tables(doc,dest,{r[0] for r in names})
    write_csv(REPORT/'新增楼名点位.csv','编号 采用名称 点位名称 最小内距m 点位链接',names)
    features=json.loads((WORK/'geo4.json').read_text(encoding='utf8'))['features']
    sources=[]
    for f in features:
        a=f['attributes']
        region=sp.Polygon(f['geometry']['rings'][0]).buffer(0)
        sp.prepare(region)
        sources.append((region,str(a['SRC_DATE']),a['OBJECTID'],a['SRC_RES']))
    findings=[]
    for k,r in rows.items():
        x,y=r[3:5]
        point=sp.Point(113.946+x/(111320*math.cos(math.radians(22.5192))),22.5192+y/111320)
        matches=[s for s in sources if s[0].covers(point)]
        dates=' / '.join(sorted(set(s[1] for s in matches))) or '待核'
        tile='%s_%s'%cell(x,y)
        is_new=not old[k][1] and bool(r[1])
        typ='单项修订' if old[k][5]!=r[5] or prior['revisionProjects'].get(k)!=e['revisionProjects'].get(k) else '补录楼名' if is_new else '保留原体量'
        findings.append([k,r[1],tile,x,y,dates,' '.join(str(s[2])for s in matches),old[k][5],r[5],e['metrics'][k][3],typ,
        '待核' if not r[1] else '有名称或位置描述','通用高度' if e['metrics'][k][3] in ('原底图一般渲染值','面积分档估高') else '见高度口径'])
    write_csv(REPORT/'全域逐项与时相.csv','编号 名称 图幅 东m 北m 影像源日期 元数据ID 原高度m 新高度m 高度口径 此次处理 名称状态 体量状态',findings)
    stats=dict(items=len(keys),source_dates=Counter(t[5] for t in findings),actions=Counter(t[10] for t in findings),
               new_labels=len(names),newly_named=sum(not old[k][1] and bool(r[1]) for k,r in rows.items()),
               unnamed=sum(not r[1] for r in rows.values()),changed_height=sum(t[7]!=t[8] for t in findings),
               generic=sum(t[-1]=='通用高度' for t in findings),remaining5=sum(t[8]==5 and t[-1]=='通用高度' for t in findings))
    print(stats,flush=True)
    (REPORT/'全域变化统计.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    e['repairOverview']=stats
