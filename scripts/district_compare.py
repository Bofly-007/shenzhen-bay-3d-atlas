"""Compare final district cameras to the previous model rendered with the same controls."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'dist/district'
OUT=ROOT/'全景建筑版/全区与校园复核'
TYPE=ImageFont.truetype('msyh.ttc',22)
HEADER=ImageFont.truetype('msyhbd.ttc',42)
LABEL=ImageFont.truetype('msyhbd.ttc',26)
INK='#143849'
SEA='#176b64'

def spread(title,views):
    width=860
    gutter=24
    height=513
    im=Image.new('RGB',(width*2+3*gutter,180+height*len(views)),'#f7f7f3')
    draw=ImageDraw.Draw(im)
    draw.text((gutter,18),title,font=HEADER,fill=INK)
    draw.text((im.width-gutter,37),'深圳湾 3D 建筑图鉴   /   2.0',font=TYPE,anchor='ra',fill=SEA)
    for j,name in enumerate(('修改前','修改后')):
        x=gutter+j*(width+gutter)
        draw.rectangle((x,86,x+width,128),fill=INK if not j else SEA)
        draw.text((x+17,90),name,font=LABEL,fill='white')
    for i,(key,caption,zoom,cx,cy) in enumerate(views):
        y=130+i*height
        draw.text((gutter,y+10),caption,font=LABEL,fill=INK)
        for j,v in enumerate(('old-','')):
            raw=Image.open(WORK/(v+key+'.jpg'))
            w=round(1140/zoom)
            h=round(w*439/width)
            assert cx>=w//2 and cy>=h//2 and cx+w//2<=raw.width and cy+h//2<=raw.height
            raw=raw.crop((cx-w//2,cy-h//2,cx+w//2,cy+h//2))
            im.paste(raw.resize((width,439),Image.Resampling.LANCZOS),(gutter+j*(width+gutter),y+56))
    draw.text((gutter,im.height-46),'同机位模型截图   ·   方案、楼顶设备、植被位置及部分标高含估绘。',font=TYPE,fill=SEA)
    im.save(OUT/(title+'.jpg'),quality=93,subsampling=0,optimize=True)

def towers():
    im=Image.new('RGB',(1740,1580),'#f7f7f3')
    pen=ImageDraw.Draw(im)
    pen.text((20,16),'深超总地标',font=HEADER,fill=INK)
    pen.text((1718,33),'每组左侧为修改前，右侧为修改后',font=TYPE,anchor='ra',fill=SEA)
    for i,(key,label,width) in enumerate([('yinghaiPair','迎海双塔 · 塔身与裙房',451),('yinghaiGarden','迎海南塔 · 波浪形挑檐与屋顶庭院',451),
                   ('hqAStudy','A 塔 · 屋面与两级露台',460),('hqCStudy','C 塔 · 双塔竖向遮阳及冠部',479)]):
        x=20+i%2*866
        y=81+734*(i//2)
        pen.text((x,y),label,font=LABEL,fill=SEA)
        for j,prefix in enumerate(['old-','']):
            src=Image.open(WORK/(prefix+key+'.jpg'))
            crop=src.crop((570-width//2,0,570+width//2,760))
            crop.thumbnail((412,691),Image.Resampling.LANCZOS)
            im.paste(crop,(x+419*j+(412-crop.width)//2,y+40))
    im.save(OUT/'深超总地标.jpg',quality=94,subsampling=0)

if __name__=='__main__':
    old,new=[json.loads((WORK/(prefix+'cameras.json')).read_text()) for prefix in ['old-','']]
    assert len(new)==18 and old==new
    spread('深大校园与相邻街坊',[
        ('szuPhysics','物理与光电大楼周边   /   连廊和弧形楼翼',1.2,570,384),
        ('szuArc','弧形楼   /   窗带和三层屋顶庭院',1.27,594,394),
        ('szuWest','苏铁轩与木犀轩周边   /   宿舍、庭院和球场',1.36,567,366),
        ('szuEast','沧海校区东侧   /   宿舍外立面与林下步道',1.56,590,378)])
    spread('世界之窗与白石洲',[
        ('worldPark','世界之窗   /   林地、场馆和池景',1.12,570,375),
        ('ringTheatre','环形剧场   /   舞台、看台和棚架',1.56,569,389),
        ('baishiVillage','白石洲街坊   /   屋面、窗带及周边绿化',1.33,486,374),
        ('baishiHomes','白石洲南侧   /   住宅立面与楼间绿化',1.27,552,370)])
    spread('全区建筑与绿化',[
        ('coastalHomes','蔚蓝海岸   /   楼间庭院',1.29,561,369),
        ('riverGroves','大沙河   /   水岸林地',1.12,580,395),
        ('octHomes','华侨城东组团   /   住宅和林荫道',1.49,550,373),
        ('hospitalPark','香港大学深圳医院   /   住院部与院落',1.39,549,351)])
    towers()
