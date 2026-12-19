"""Aligned views and the geometry checks for the local panorama."""
import hashlib
import json
from pathlib import Path
import podium_compare as pc
from build_tri import ROOT, WORK, MODEL
from build_directory_atlas import read_glb
from city_detail import indexed
from tri_portal import GROUP
from tri_axis import overlap
from atlas_windows import unpack


def pictures():
    pc.WORK=WORK
    pc.plate('深超总  /  中央绿轴与白石支一街  ·  规划模型','中央绿轴同机位',[
        ('axis','01   保留大疆楼位，绿轴南段按地块东界收回。',(272,25,966,635)),
        ('bend','02   弯道在看台外收口，园路绕过车行道。末端形状为估绘。',(126,30,1154,596)),
        ('entry','03   深湾二路交叉口。切开横穿车道的路缘，补上斑马线。',(160,110,1120,550))],810)
    pc.plate('大疆全球总部  /  双翼、塔冠与裙房  ·  规划模型','大疆同机位',[
        ('djiTop','01   两侧挑台按同一楼层贴合斜面，调整双翼接缝。',(240,50,1040,627)),
        ('ridge','02   两翼塔冠使用相同标高，支撑杆在中轴处与顶杆连接。',(395,9,885,539)),
        ('lobby','03   八层裙房、连桥与圆厅。玻璃分格、栏杆及尺寸估绘。',(178,118,1102,608))],786)
    pc.plate('滨海大道  /  隧道西口与地面分流  ·  模型对比','滨海隧道同机位',[
        ('west','01   西洞口全景。坡道与相邻主路使用同一路面材质。',(0,129,1280,515)),
        ('fork','02   接通北侧道路与地面辅路，调整灯杆、路缘和斑马线。',(185,0,1225,642)),
        ('open','03   保留下沉坡度，补建遮光棚。棚架分格和高度估绘。',(82,0,1198,606))],984)
    pc.plate('百度国际大厦与荣超总部中心  /  街区模型','百度街区同机位',[
        ('group','01   百度双塔与北侧荣超总部中心。楼位保留，重建屋顶和裙楼。',(159,0,1055,660)),
        ('terraces','02   交错平台、内退开口与幕墙分格。',(128,0,1152,620)),
        ('plaza','03   园内小径、林带、门前铺地与裙房。树位按航片估绘。',(53,0,1227,660))],906)


def record():
    load=lambda path:json.loads(path.read_text(encoding='utf8'))
    audit=load(WORK/'audit.json')
    stats=load(WORK/'test/checks.json')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    folder=ROOT/'全景建筑版'
    assert sha(folder/MODEL)==audit['sha256']
    doc,b=read_glb(folder/MODEL)
    assert overlap(doc,b)==audit['axis']['after']
    ramp={}
    for n,m,p in indexed((doc,b)):
        if n.startswith(GROUP) and m in ('Road surface','Bay2 Portal road'):
            ramp[n]=doc['materials'][p['material']]['pbrMetallicRoughness']
    assert len(ramp)==9 and len({str(v) for v in ramp.values()})==1
    stats.update(sha256=audit['sha256'],html=sha(folder/'深圳湾_全景建筑.html'),
                 triangles=sum(doc['accessors'][p['indices']]['count']//3 for _,_,p in indexed((doc,b))),
                 portal=audit['portal'],axis=audit['axis'],rampMaterialsMatched=8,
                 selected=load(ROOT/'dist/four/search.json')+load(WORK/'search.json'))
    pkg=ROOT/'dist/SZ_3D-片区复核/resources/app.asar'
    files=unpack(pkg.read_bytes())[1]
    import gzip
    assert hashlib.sha256(gzip.decompress(files['app/model.glb.gz'][0])).hexdigest()==audit['sha256']
    stats['portable']=dict(asar=sha(pkg),version=json.loads(files['package.json'][0])['version'],
                           path=str(pkg.relative_to(ROOT)))
    assert len(stats['selected'])==8 and not stats['sweep']['invalid']
    print(stats['triangles'],stats['sha256'],stats['portable'])
    (pc.OUT/'成品验证.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':
    pictures()
    record()
