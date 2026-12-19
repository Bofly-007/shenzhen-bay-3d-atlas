"""Matched camera comparisons from the running viewer, no reference photos."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'dist/detail_area'
OUT=ROOT/'全景建筑版/精细复核'
def draw(name,title,rows,w=920):
    h=round(w*660/1280)
    total=2*w+60
    a=Image.new('RGB',(total,123+(h+70)*len(rows)),'#f5f5ef')
    d=ImageDraw.Draw(a)
    def text(x,y,v,size=24,col='#253f40'):
        d.text((x,y),v,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=col,anchor='lm')
    d.rectangle((0,0,total,68),fill='#183d3a')
    text(25,33,title,29,'#f8f6ed')
    text(total-224,33,'深圳湾  /  模型对照',21,'#c7d9ce')
    for i,(key,caption) in enumerate(rows):
        y=68+i*(h+70)
        text(24,y+34,'改前',22,'#646b68')
        text(w+36,y+34,'改后',22,'#19624d')
        text(w+120,y+34,caption,21)
        for j,folder in enumerate(['before','after']):
            src=Image.open(WORK/folder/(key+'.jpg'))
            assert src.size==(1280,660)
            a.paste(src.resize((w,h),Image.Resampling.LANCZOS),(22+j*(w+16),y+67))
    text(22,a.height-27,'同机位模型渲染  /  建筑形体、标高、种植和材料含估绘，影像日期与规划阶段可能有差异。',19,'#576862')
    a.save(OUT/(name+'对照.jpg'),quality=94,subsampling=0)
if __name__=='__main__':
    draw('图一','01    金地威新软件科技园',[('first','十字楼与南区屋面  ·  园路、网球和篮球场'),('office','北区十字楼  ·  采光口、屋顶和立面'),('gemdale','南北组团  ·  楼高与周边关系')])
    draw('图二','02    金证科技大楼以北',[('second','矩形林地与相邻楼栋  ·  画面上方朝东'),('canopy','树冠与空隙  ·  构筑物和屋面'),('digital','楼间关系  ·  屋顶运动场与设备区')])
    draw('街区','03    道路与绿化',[('street','科技园支路  ·  路缘与行道树'),('roof','华侨城  ·  中央隔离带和沿街绿化'),('cocoon','春茧  ·  对照同一场馆周边的变化')])
    draw('场馆','04    形体与屋面',[('stand','B0539  ·  田径场看台与西侧顶篷'),('tent','B1048  ·  放射状屋面与中央圆顶'),('fan','B1124  ·  扇形场馆'),('atrium','B0893  ·  裙楼上的双峰张拉顶')])
    draw('截图','深圳湾    /    两处截图位置',[('first','图一  ·  金地威新软件科技园'),('second','图二  ·  金证科技大楼以北')],w=720)
