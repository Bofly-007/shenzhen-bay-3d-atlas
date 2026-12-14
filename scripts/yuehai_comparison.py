"""Turn fixed camera screenshots into local comparisons, with no source photographs."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops

WORK=Path(__file__).resolve().parents[1]/'dist'/'houhai-photos'
OUT=WORK/'next'/'粤海复核'
FONT=next(Path(p) for p in ('C:/Windows/Fonts/msyh.ttc','C:/Windows/Fonts/simhei.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if Path(p).exists())
def sheet(name,views):
    w=888
    h=592
    result=Image.new('RGB',(w*2+80,105+len(views)*(h+89)),'#f3f6f4')
    draw=ImageDraw.Draw(result)
    def label(x,y,text,size,color):
        draw.text((x,y),text,font=ImageFont.truetype(str(FONT),size),fill=color)
    label(30,21,'深圳湾  /  '+name,34,'#153e40')
    label(733,26,'本轮改前',25,'#536363')
    label(w+769,26,'本轮改后',25,'#176351')
    for n,(key,caption) in enumerate(views):
        y=89+n*(h+89)
        label(32,y,caption,26,'#283d40')
        left,right=[Image.open(WORK/'views'/(key+'-'+suffix+'.png')).convert('RGB') for suffix in ['base','next']]
        assert ImageChops.difference(left,right).getbbox(),key
        for j,img in enumerate((left,right)):
            result.paste(img.resize((w,h),Image.Resampling.LANCZOS),(32+j*(w+16),y+48))
    result.save(OUT/(name+'.jpg'),quality=94,subsampling=0)
    result.thumbnail((950,1750))
    result.save(WORK/(name+'.jpg'),quality=88)
sheet('道路对照',[('curve','深圳湾文化广场  ·  下穿入口、弯道和沿湖步道'),('avenue','滨海大道  ·  A8 音乐大厦至荣超后海大厦'),('bridge','滨海大道  ·  步桥、分隔带与街树')])
sheet('建筑对照',[('homes','滨海之窗与南山供电大楼  ·  阳台、屋面和内园'),('mall','深圳湾万象城  ·  屋顶分区及商业外檐'),('hotel','安达仕深圳湾  ·  竖框与深色窗带'),('towers','恒裕与联想后海中心  ·  塔冠与层间分格'),('eco','深圳湾科技生态园  ·  办公楼群')])
sheet('片区对照',[('seafront','后海与湾岸  ·  关闭楼名'),('yuehai','粤海及后海周边  ·  关闭楼名')])
