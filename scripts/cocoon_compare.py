"""Use identically framed images of the installed model and its predecessor."""
import json
from PIL import Image,ImageDraw
import district_compare as layout

def compare():
    work=layout.WORK=layout.ROOT/'dist/cocoon'
    out=layout.OUT=layout.ROOT/'全景建筑版/春茧与立交复核'
    old,new=[json.loads((work/(p+'cameras.json')).read_text())for p in ('old-','')]
    assert old==new and len(new)==7
    page=Image.new('RGB',(1620,1148),'#f7f7f3')
    draw=ImageDraw.Draw(page)
    draw.text((21,16),'滨海大道立交与深圳湾体育中心',font=layout.HEADER,fill=layout.INK)
    for i,p in enumerate(['old-','']):
        x=21+799*i
        draw.rectangle((x,88,x+779,132),fill=layout.SEA if i else layout.INK)
        draw.text((x+16,92),'修改后' if i else '修改前',font=layout.LABEL,fill='white')
        def insert(key,crop,size,y):
            im=Image.open(work/(p+key+'.jpg')).crop(crop)
            page.paste(im.resize(size,Image.Resampling.LANCZOS),(x,y))
        insert('bayInterchange',(90,168,1050,606),(780,356),144)
        insert('cocoonRoof',(48,66,1092,699),(780,473),571)
    draw.text((21,515),'车行桥面和匝道统一采用主路灰色，保留原车道线。',font=layout.LABEL,fill=layout.INK)
    draw.text((21,1064),'春茧   /   分区网壳、采光顶、漏斗与主体育场。看台和景观细节按图估绘。',font=layout.LABEL,fill=layout.INK)
    page.save(out/'立交与春茧对照.jpg',quality=95,subsampling=0)
    layout.spread('春茧近景',[
        ('cocoonBowl','主体育场   /   八道浅蓝跑道、草坪和分区看台',1.15,570,379),
        ('cocoonFunnel','大树广场   /   菱形网壳向中央下收，西侧采光顶分格',1.28,570,390),
        ('cocoonGarden','南侧   /   弧形外缘、广场与步道',1.2,570,380),
        ('cocoonPond','东侧   /   外檐与水岸林带',1.12,576,398)])


if __name__=='__main__':compare()
