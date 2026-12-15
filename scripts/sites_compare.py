"""Render comparisons from the 14 delivered camera presets."""
import json
import district_compare as layout


def build():
    layout.WORK=layout.ROOT/'dist/sites'
    layout.OUT=layout.ROOT/'全景建筑版/四处实景复核'
    old,new=[json.loads((layout.WORK/(prefix+'cameras.json')).read_text()) for prefix in ('old-','')]
    assert len(new)==14 and old==new
    layout.spread('航空航天大厦与产学研街坊',[
        ('aeroReverse','从西北看航空航天大厦 2 号楼   /   弯道两侧的建筑高度与屋顶',1.26,532,398),
        ('aeroWest','软件产业基地一侧   /   三座办公楼、酒店庭院和两处施工场地',1.32,570,395),
        ('aeroCourts','湾区创新大厦东侧   /   曲线屋顶、楼间绿地与内院',1.17,560,385),
        ('aero','东南方向总览   /   7 处原通用 5 米楼体按航片估高',1.25,548,385)])
    layout.spread('中兴深圳潮与中国电子总部',[
        ('waveArea','总部片区   /   左图含方案，右图含在建。东侧示意楼群可按分期切换',1.13,570,371),
        ('wave','深圳潮   /   波浪形格网屋面与圆形天井',1.68,570,380),
        ('waveFront','深圳潮   /   起伏的悬挑楼层与漏斗形入口',1.59,568,398),
        ('cec','中国电子深圳湾总部   /   四塔、幕墙与分段环廊',1.28,560,388)])
    layout.spread('深超总C塔开放庭院',[
        ('cCourt','北侧   /   修正悬空层板，四角退台下补入内收的玻璃立面',1.36,568,528),
        ('cReverse','南侧   /   双塔底部过渡、中央通道与园路',1.24,570,515)])
    layout.spread('春茧北侧运动场',[
        ('springOver','从南向北看   /   西侧网球场、中部篮球场、东侧足球场',1.12,570,360),
        ('springTennis','网球场与篮球场   /   蓝色场面、场线、网柱和浅色拱棚',1.19,570,373),
        ('springFootball','足球场与院落楼   /   条纹草坪、天井和场边绿化',1.23,558,360)])


if __name__=='__main__':build()
