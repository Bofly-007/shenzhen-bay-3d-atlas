"""Create matched before and after comparisons from the offline viewer tests."""
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
from pathlib import Path

base=Path(__file__).resolve().parents[1]
views=base/'dist'/'v2'/'views'
font=next(Path(p) for p in ('C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simhei.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if Path(p).exists())
def face(size):
    return ImageFont.truetype(str(font),size)
canvas=Image.new('RGB',(1840,2038),'#f6f8f6')
draw=ImageDraw.Draw(canvas)
draw.text((32,17),'深圳湾    /    同机位对照',font=face(35),fill='#20474b')
draw.text((510,30),'1.0.2    原版',font=face(23),fill='#586868')
draw.text((1400,30),'2.0    预览版',font=face(23),fill='#196958')
for i,(key,name) in enumerate([('antiya','安缇雅苑   /   获批方案 · 平台、入口大堂与中庭'),('court','深圳湾 1 号   /   T07 与 T08 之间的南庭院 · 水景与种植示意'),('inner','深圳湾 1 号   /   南裙房内院 · 按地图内环开口')]):
    y=76+i*650
    draw.text((33,y),name,font=face(24),fill='#263e41')
    a,b=[Image.open(views/(key+k+'.png')).convert('RGB') for k in ('1','2')]
    diff=ImageChops.difference(a,b)
    print(key,'difference',ImageStat.Stat(diff).mean)
    assert sum(ImageStat.Stat(diff).mean)>1
    for j,p in enumerate((a,b)):
        canvas.paste(p.resize((880,579),Image.Resampling.LANCZOS),(32+j*896,y+43))
canvas.save(views/'同机位对照.jpg',quality=94,subsampling=0)
canvas.thumbnail((1020,1130))
canvas.save(views/'pairs.jpg',quality=89)
for name in ['mobile','mobile-review','mobile-located','mobile-t08','day','night','review']:
    pic=Image.open(views/(name+'.png'))
    pic.thumbnail((650,570))
    pic.save(views/(name+'.small.png'))
