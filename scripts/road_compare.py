"""Build the local illustrated review for the submitted road views."""
import base64,hashlib,json,math
from build_roads import ROOT,MODEL,WORK,DEST
from atlas_windows import unpack
from pathlib import Path

PUB=ROOT/'全景建筑版'
OUT=PUB/'实景核对'
ROWS=[
 ('1','东洞口连接路','补上南北道路、绕洞口辅路和遮光棚，重接人行横道。北口按原车道宽度渐收。','night'),
 ('2','大疆东侧园路','原来穿树的斜支路缺乏图面依据。改成横向接街，南北路径在路外汇合。',''),
 ('3','绿轴北口','把两条过街通道与南北步道、中央分隔带的开口对齐。',''),
 ('4','绿轴西侧','修短横向通道伸出的圆头，把台面接到连续步道。',''),
 ('5','C 塔与公园','从 C 塔前场接入广场及林下步道，避开树干。',''),
 ('6','公园东侧','重接公园至街区支路和纵向通道，处理两端断口。',''),
 ('7','西洞口上盖','航片可辨弧形铺装。保留弧线，两端接入浅色步道，调整铺装颜色。',''),
 ('8','中信与招行之间','按原有路幅接通约 275 米的规划道路，整理侧向步道、树木和过街口。','civic'),
 ('9','中信西侧公园','重接公园支路与门前步道，保留原有廊架。园路和树位按规划估绘。',''),
 ('10','滨海骑行道','清理分区边界的重复铺色，恢复连续的骑行道铺面。',''),
 ('11','滨海公园与立交','重做停车区与滨水入口，恢复两支跨路匝道的高差。车位、桥墩与坡度按图估绘。','eastRamp'),
 ('12','公园入口','去掉插入机动车道的铺装，骑行支路在园内接回步道。',''),
 ('13','春茧南广场','底图和航片都能辨认两座跨路人行桥。按图恢复桥面、楼梯、支撑和栏杆。','stadiumEast'),
 ('14','春茧训练场','原底图记录下层服务通道。修正地面重复路弧，表达下层入口与球场旁铺地，地下内部未建模。','pitch'),
 ('15、16','滨海大道立交','两张图对应同一处。分开上下层道路，修正路缘和车道线，保留地面转向。','westRamp'),
 ('17','运动场侧路口','重排四处过街标线和导流岛。空地及建筑保留，暂未核实学校侧最新建设情况。',''),
 ('18','后海水渠','统一渠面表达，补桥栏、桥头和人行过街。桥栏和渠岸形状按底图估绘。','channel'),
 ('19、20','人才公园出水口','航片和地图均显示蓝色跑道斜跨水面。保留斜向，补桥面、栏杆、步行带及两岸接坡。','bridge')]
def images(key):
    blocks=[]
    for folder,tag in [('before','修改前'),('after','修改后')]:
        raw=(WORK/folder/(key+'.jpg')).read_bytes()
        blocks.append('<figure><figcaption>'+tag+'</figcaption><img alt="'+tag+'模型截图" src="data:image/jpeg;base64,'+base64.b64encode(raw).decode()+'"></figure>')
    return '<div class="pair">'+''.join(blocks)+'</div>'

def review():
    out=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>深圳湾道路复核</title>
<style>body{max-width:1420px;margin:auto;padding:24px;background:#f3f5ef;font:16px/1.65 "Microsoft YaHei",sans-serif;color:#203833}h1,h2{line-height:1.25;margin:12px 0}nav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:22px}a{color:#096859}nav a{background:white;padding:4px 12px;border-radius:6px;text-decoration:none}section{padding:18px;margin:14px 0 28px;background:white;border-radius:10px}figure{margin:0;position:relative}figcaption{position:absolute;top:7px;left:7px;background:#213832df;color:white;padding:3px 9px;font-size:14px;border-radius:5px}figure+figure figcaption{background:#046551df}.pair{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:14px 0}img{width:100%;display:block}summary{cursor:pointer;color:#096859}small{color:#465e59}span{font-weight:400;font-size:17px;margin-right:15px;color:#147762}@media(max-width:780px){body{padding:10px}.pair{grid-template-columns:1fr}section{padding:10px}h1{font-size:24px}h2{font-size:20px}}</style>
<h1>深圳湾道路与步道复核</h1><p>20 张截图对应 18 组视角。两栏均为全景模型，按截图中心和方向取景，左右使用相同镜头。点击图号跳转，部分位置可展开查看桥下、侧面或夜间。</p>
<p>采用 Esri World Imagery 航片与项目缓存的 OpenFreeMap 道路分层资料。航片拍摄日期未核实，在线底图可能更新。深超总按规划建成情景展示。车道宽度、标线、桥面标高、入口、树位和铺装细节为估绘。</p><nav>''']
    vs=json.loads((ROOT/'viewer/road-views.json').read_text())
    for num,name,desc,other in ROWS:
        out.append('<a href="#r'+num.split('、')[0]+'">'+num+'</a>')
    out.append('</nav>')
    for num,name,desc,other in ROWS:
        k=num.split('、')[0]
        key='r'+k
        x,_,y=vs[key][:3]
        lon=113.946+x/(111320*math.cos(math.radians(22.5192)))
        lat=22.5192+y/111320
        url=f'https://www.arcgis.com/home/webmap/viewer.html?center={lon:.6f},{lat:.6f}&level=19&basemap=satellite'
        if int(k) in (2,3,4,5,6,8,9):
            link='<a href="https://toutiao.szhome.com/detail/392228.html">总部基地示意总图</a> · <a href="https://www.archiposition.com/items/e6784baa59">绿轴设计资料</a>'
        else:link='<a href="'+url+'">查看所在位置的卫星底图</a>'
        out.append(f'<section id="{key}"><h2><span>图 {num}</span>{name}</h2>{desc} '+images(key))
        if other:out.append('<details><summary>补充视角</summary>'+images(other)+'</details>')
        out.append('<small>'+link+'　<a href="#">返回图号</a></small></section>')
    (OUT/'道路逐图对比.html').write_text(''.join(out)+'</html>',encoding='utf8')
def report():
    def js(name):return json.loads((WORK/name).read_text(encoding='utf8'))
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    a=js('audit.json')
    assert sha(PUB/MODEL)==a['sha256'] and a['original']==a['revised']
    asar=ROOT/'dist/SZ_3D-道路复核/resources/app.asar'
    assert sha(PUB/'深圳湾_全景建筑.html')==sha(DEST/'深圳湾_全景建筑.html')
    a.update(js('test/checks.json'))
    a.update(html=sha(PUB/'深圳湾_全景建筑.html'),selected=js('search.json'),portable=dict(
        asar=sha(asar),path=str(asar.relative_to(ROOT)),version=json.loads(unpack(asar.read_bytes())[1]['package.json'][0])['version']))
    (OUT/'成品验证.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    review()
    report()
