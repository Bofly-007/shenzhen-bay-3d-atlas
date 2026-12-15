"""Two paired Shahe viewsheets. Keep the full vertical extent of each overview."""
import json

from PIL import Image,ImageDraw
import district_compare as layout


PAGES=[
    ('沙河球场全景与北区',[
        ('shaheOverview','沙河高尔夫球场   /   大沙河以东的湖泊、球道和林带',1),
        ('shaheIslands','西北湖区   /   湖岛、岸边草地与林带',1.12),
        ('shaheClub','北区会所   /   跨水桥和两岸道路',1.15)]),
    ('球道沙坑与南区水岸',[
        ('shaheFairways','中部球道   /   浅色沙坑、果岭与两侧树带',1),
        ('shaheSouth','南部湖区   /   沿岸球道和临水草地',1.1),
        ('shaheWest','球场西侧   /   穿过林带的球车道',1.18)]),
    ('沙河建筑与运动场',[
        ('shaheHomes','东侧临水低层建筑   /   沿水岸与车道分布的坡屋顶、庭院',1.07),
        ('shaheSports','北侧配套   /   大跨度场馆与室外球场',1.12),
        ('shaheFields','东南角   /   足球场、球场及附属设施',1.12)]),
    ('深超总西侧规划示意',[
        ('westPlan','西侧街坊   /   规划示意，局部布局与高度待核',1.02),
        ('westCivic','中信西侧   /   公共空间和慢行联系',1.12),
        ('westNorth','OPPO 周边   /   街道、绿化与现有设施',1.1)]),
    ('滨海大道隧道出入口',[
        ('tunnelAxis','下沉段   /   东西洞口与地面公共空间',1.02),
        ('tunnelWest','西端   /   主路与外侧引道',1.13),
        ('tunnelEast','东端   /   主辅路洞口与分隔带',1.12)])]


def spread(work,out,title,views):
    width,gap=860,24
    heights=(574,439,439)
    page=Image.new('RGB',(width*2+gap*3,180+sum(heights)+74*len(views)),'#f7f7f3')
    draw=ImageDraw.Draw(page)
    draw.text((gap,18),title,font=layout.HEADER,fill=layout.INK)
    draw.text((page.width-gap,37),'深圳湾 3D 建筑图鉴   /   2.0',font=layout.TYPE,anchor='ra',fill=layout.SEA)
    for i,label in enumerate(('修改前','修改后')):
        x=gap+i*(width+gap)
        draw.rectangle((x,86,x+width,128),fill=layout.SEA if i else layout.INK)
        draw.text((x+17,90),label,font=layout.LABEL,fill='white')
    y=130
    for (key,caption,zoom),height in zip(views,heights,strict=True):
        draw.text((gap,y+10),caption,font=layout.LABEL,fill=layout.INK)
        w=round(1140/zoom)
        h=min(760,round(w*height/width))
        l,t=(1140-w)//2,(760-h)//2
        for i,prefix in enumerate(('old-','')):
            with Image.open(work/(prefix+key+'.jpg')) as raw:
                assert raw.size==(1140,760),(prefix,key,raw.size)
                crop=raw.crop((l,t,l+w,t+h))
                page.paste(crop.resize((width,height),Image.Resampling.LANCZOS),(gap+i*(width+gap),y+56))
        y+=height+74
    draw.text((gap,page.height-46),'同机位模型截图   ·   形体与绿化按底图及影像估绘，规划布局和结构细节为示意。',font=layout.TYPE,fill=layout.SEA)
    page.save(out/(title+'.jpg'),quality=94,subsampling=0,optimize=True)


def compare():
    work=layout.ROOT/'dist/shahe'
    out=layout.ROOT/'全景建筑版/沙河球场复核'
    old,new=[json.loads((work/(p+'cameras.json')).read_text(encoding='utf8')) for p in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert len(keys)==len(set(keys)) and set(new)==set(keys) and old==new, '前后机位不一致或缺少指定视角'
    out.mkdir(parents=True,exist_ok=True)
    for title,views in PAGES:
        spread(work,out,title,views)


if __name__=='__main__':
    compare()
