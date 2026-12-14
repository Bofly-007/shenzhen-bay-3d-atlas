"""Pair uncropped camera-matched views. All images are local atlas renders."""
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

WORK = Path(__file__).resolve().parents[1]/'dist'/'crossings'
OUT = WORK/'next'/'后海复核'
FONT = next(Path(p) for p in ('C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simhei.ttf',
              '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if Path(p).exists())


def sheet(title, pairs):
    w,h = 1026,684
    result = Image.new('RGB',(2*w+88,136+len(pairs)*(h+100)),'#f5f5f1')
    draw = ImageDraw.Draw(result)
    def label(x,y,text,size,color):
        draw.text((x,y),text,font=ImageFont.truetype(str(FONT),size),fill=color)
    label(32,27,'深圳湾   /   '+title,40,'#143f40')
    label(2*w-438,44,'2.0 预览     ·     同一机位     /     关闭标注',26,'#587371')
    for n,(key,caption) in enumerate(pairs):
        y = 115+n*(h+100)
        label(32,y,'0'+str(n+1)+'    '+caption,30,'#1d393b')
        label(w-56,y,'改前',27,'#646a6b')
        label(2*w-26,y,'改后',27,'#176352')
        left,right = [Image.open(WORK/'views'/f'{key}-{v}.png').convert('RGB') for v in ('base','next')]
        assert left.size==right.size==(1140,760) and ImageChops.difference(left,right).getbbox()
        for j,im in enumerate((left,right)):
            result.paste(im.resize((w,h),Image.Resampling.LANCZOS),(32+j*(w+24),y+62))
    result.save(OUT/(title+'.jpg'),quality=94,subsampling=0)
    result.thumbnail((800,1550))
    result.save(WORK/(title+'.jpg'),quality=90)


if __name__=='__main__':
    sheet('步桥衔接',[('walk','万象城至文化广场  ·  跨路步桥全景'),('low','桥侧  ·  桥面降坡与支撑位置'),
                     ('landing','公园一端  ·  桥头顺接原有步道')])
    sheet('两处街坊',[('lexin','乐信大厦北侧  ·  街巷、低层建筑、施工场地和北侧办公楼'),
                     ('sun','阳光金融大厦周边  ·  庭院、临时屋面与办公楼'),
                     ('plaza','卓越后海金融中心旁  ·  绿岛与落客空间')])
    sheet('剧院与商业街区',[('shops','保利剧院与相邻两片商业楼  ·  片区全景'),
                       ('theatre','深圳保利剧院  ·  曲面外壳与入口'),
                       ('court','商业街区  ·  露台、跨街连廊与天窗')])
