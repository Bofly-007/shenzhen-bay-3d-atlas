"""Compare renderings made by viewer/test-blocks.cjs with and without --before."""
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[1]
p=root/'dist/blocks'
out=root/'全景建筑版/街坊与地标复核'
previous,current=[json.loads((p/(v+'cameras.json')).read_text()) for v in ['old-','']]
assert previous==current and len(current)==19
dark='#173940'
green='#14746c'

def font(n,bold=False):
    return ImageFont.truetype('msyhbd.ttc' if bold else 'msyh.ttc',n)

def compare(title,views):
    w=866
    h=494
    gap=22
    row_h=h+76
    canvas=Image.new('RGB',(2*w+gap*3,134+len(views)*row_h+58),'#f7f7f4')
    pen=ImageDraw.Draw(canvas)
    pen.text((gap,18),title,font=font(41,True),fill=dark)
    pen.text((canvas.width-gap,36),'深圳湾 3D 建筑图鉴     /     2.0',font=font(21),anchor='ra',fill=green)
    for j,name in enumerate(['修改前','修改后']):
        x=gap+(w+gap)*j
        pen.rectangle((x,89,x+w,132),fill=[dark,green][j])
        pen.text((x+16,93),name,font=font(24,True),fill='white')
    for i,(tag,label,zoom,center) in enumerate(views):
        y=137+i*row_h
        pen.text((gap,y+14),label,font=font(28,True),fill=dark)
        for j in range(2):
            img=Image.open(p/(('' if j else 'old-')+tag+'.jpg'))
            cx,cy=center
            W=1140/zoom;H=W*h/w
            patch=img.crop((round(cx-W/2),round(cy-H/2),round(cx+W/2),round(cy+H/2)))
            canvas.paste(patch.resize((w,h),Image.Resampling.LANCZOS),(gap+j*(w+gap),y+61))
    pen.text((gap,canvas.height-48),'同机位模型截图     ·     住宅分段、局部高度、设备与绿化均含估绘，施工现状待核。',font=font(21),fill=green)
    canvas.save(out/(title+'.jpg'),quality=94,subsampling=0,optimize=True)

compare('腾讯与软件产业基地',[
 ('tencentRoof','腾讯滨海大厦    /    双塔屋面、百叶与三道连桥',1.86,(578,342)),
 ('software','软件产业基地    /    设备带、立面分格与内院',1.07,(561,349)),
 ('software','滨海大道北侧    /    塔楼顶层与退台',1.61,(551,509))])
compare('深圳大学两校区',[
 ('canghai','沧海校区    /    教学楼群与林荫步道',1.16,(570,372)),
 ('zhili','致理楼周边    /    屋面格栅与窗带',1.2,(580,350)),
 ('northLib','粤海校区    /    图书馆北馆、教学楼与内院',1.17,(560,373)),
 ('dorms','粤海校区    /    宿舍阳台与庭院树木',1.12,(548,384))])
compare('后海街坊',[
 ('riverside','漾日湾畔    /    弧形住宅、东南侧楼体和学校操场',1.47,(634,398)),
 ('window','滨海之窗    /    南侧住宅与泳池庭院',1.25,(546,369)),
 ('overseas','中国海外大厦北侧    /    沿街裙房和庭院',1.47,(556,386)),
 ('dajiaCourt','大家保险总部西侧    /    车道与入口花园',1.47,(560,396))])
compare('地标与海岸',[
 ('oppoForm','OPPO 国际总部    /    四个体量、塔冠与裙房',1.03,(565,437)),
 ('greenAxis','深超总    /    绿轴与水池周边',1.23,(570,384)),
 ('greenCoast','深超总    /    滨海林带与骑行道',1.04,(558,329)),
 ('springWest','春茧西侧    /    折线台地与广场',1.67,(550,406)),
 ('steelMuseum','钢结构博物馆周边    /    圆顶、基坑与临时屋面',1.31,(547,330))])
canvas=Image.new('RGB',(1468,915),'#f7f7f4')
pen=ImageDraw.Draw(canvas)
pen.text((22,16),'深湾金融中心 B 塔',font=font(39,True),fill=dark)
for i,tag in enumerate(['old-bayBFront','bayBFront','old-bayBAngle','bayBAngle']):
    x=22+362*i
    img=Image.open(p/(tag+'.jpg'))
    canvas.paste(img.crop((390,0,738,760)),(x,121))
    pen.text((x+5,75),('正面' if i<2 else '斜侧面')+'   /   '+('修改后' if i%2 else '修改前'),font=font(24,True),fill=green if i%2 else dark)
pen.text((22,884),'按概念图校正双翼高低关系与外轮廓，建筑高度沿用 394.4 米。',font=font(18),fill=dark)
canvas.save(out/'B塔对照.jpg',quality=94,subsampling=0)
