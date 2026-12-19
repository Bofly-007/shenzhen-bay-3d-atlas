"""Render 12 identical camera pairs for Tower C, OPPO and the OCT school."""
import json
from shahe_compare import spread
from district_compare import ROOT

PAGES=[
    ('C塔西侧和背面',[
        ('ctBack','西塔背侧   /   原深色端墙位置，弧面接回下层玻璃廊',1.08),
        ('ctWest','西侧近景   /   沿塔身下弯的金属竖梃和转角玻璃',1.09),
        ('ctRoof','西北俯视   /   低层裙房和庭院位置',1.10)]),
    ('C塔展模视角',[
        ('ctView','双塔全景   /   西塔 336 米，东塔 400 米，保留塔位和连桥',1),
        ('ctFace','南面拱口   /   外檐向中庭下弯，玻璃基座沿西侧转折',1.02),
        ('ctApproach','东南斜视   /   拱口内侧的回折和露台',1.01)]),
    ('OPPO国际总部',[
        ('opWave','总部全景   /   四个冠顶之间的连接和曲面转角',1),
        ('opRear','北侧斜视   /   塔楼内凹处与架空空间',1),
        ('opGround','南侧近景   /   中庭、入口挑空和斜向步道',1)]),
    ('华侨城中学高中部',[
        ('octPlot','校园全景   /   西侧运动场、东侧校舍和北侧沿街楼',1.05),
        ('octField','运动区   /   蓝色环道、看台、白色顶棚和露天球场',1),
        ('octCourt','校舍近景   /   两侧院落、方形天窗与北侧两段楼',1.01)])]


if __name__=='__main__':
    work=ROOT/'dist/prism'
    out=ROOT/'全景建筑版/三处形体复核'
    before,after=[json.loads((work/(k+'cameras.json')).read_text(encoding='utf8')) for k in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert set(after)==set(keys) and before==after and len(keys)==12
    for title,views in PAGES:
        spread(work,out,title,views)
    print('12 matched views')
