"""Matched views from the signed-off green atlas and this revision."""
import json
from shahe_compare import spread
from district_compare import ROOT

PAGES=[
    ('C塔西侧弧廊',[
        ('cGallery','西塔内庭   /   六片悬空暗板改为连续玻璃廊、水平檐口与花园',1.12),
        ('cWing','西南转角   /   外檐与下方商业退台的衔接',1.22),
        ('cArc','南侧入口   /   两塔之间保留可见的开放空间',1.09)]),
    ('中兴总部施工场地',[
        ('zteSite','中兴总部   /   航片所见施工阶段，其他楼栋落位待核',1.08),
        ('zteYard','东侧近景   /   东西向通道、作业面及场边设施',1.19),
        ('zteLink','南北衔接   /   两栋办公楼和深圳潮之间的施工区',1.07)]),
    ('中兴总部办公楼',[
        ('zteEast','东侧全景   /   两栋楼的幕墙、挑出段和设备层',1.1),
        ('zteMain','主塔   /   斜屋面和出挑部位',1.27),
        ('zteSecond','第二栋   /   退台、入口和设备格架',1.19)])]


if __name__=='__main__':
    work=ROOT/'dist/forecourts'
    out=ROOT/'全景建筑版/C塔与中兴复核'
    before,after=[json.loads((work/(k+'cameras.json')).read_text(encoding='utf8')) for k in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert set(after)==set(keys) and before==after and len(keys)==9
    for title,views in PAGES:
        spread(work,out,title,views)
    print('9 matched views')
