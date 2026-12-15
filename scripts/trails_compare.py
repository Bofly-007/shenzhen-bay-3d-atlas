"""Use matching orthographic camera captures for the lakeside and waterfront trails."""
import json

from PIL import Image
import district_compare as layout


PAGES=[
    ('环湖跑道与星光桥',[
        ('trailOverview','人才公园全景   /   从海滨向西北望，沿蓝色跑道看环湖路线',1.07,570,377),
        ('trailStarSouth','星光桥南端   /   桥面跑道接入南岸弯道，浅色步道向东延伸',1.32,570,391),
        ('trailStarNorth','星光桥北端   /   跑道转向西北，沿岸步道通往海滨',1.32,570,391)]),
    ('双曲桥与南北园路',[
        ('trailDouble','双曲桥   /   桥面两端与岸边跑道的衔接',1.25,570,392),
        ('trailNorthLawn','北岸草坪   /   林缘小径通往环湖跑道',1.14,570,391),
        ('trailSouthWalk','南岸栈道   /   从湖边木栈道看通向跑道的支路',1.13,570,355),
        ('trailGroves','西南岸服务区   /   林下园路与沿湖绿地',1.15,570,383)]),
    ('滨海步道与弧桥',[
        ('trailFan','北段   /   步道沿林缘呈扇形展开',1.16,570,380),
        ('trailArc','中段   /   弧桥两端与滨水步道的衔接',1.12,570,384),
        ('trailSeaLawn','南段   /   草坪边缘的小径与临海林带',1.15,570,386)])]


def compare():
    work=layout.WORK=layout.ROOT/'dist/trails'
    out=layout.OUT=layout.ROOT/'全景建筑版/人才公园园路复核'
    old,new=[json.loads((work/(p+'cameras.json')).read_text(encoding='utf8')) for p in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert len(keys)==len(set(keys)) and set(new)==set(keys) and old==new, '前后机位不一致或缺少指定视角'
    for key in keys:
        for prefix in ('old-',''):
            with Image.open(work/(prefix+key+'.jpg')) as raw:
                assert raw.size==(1140,760), (key,prefix,raw.size)
                raw.verify()
    out.mkdir(parents=True,exist_ok=True)
    for title,views in PAGES:
        layout.spread(title,views)


if __name__=='__main__':
    compare()
