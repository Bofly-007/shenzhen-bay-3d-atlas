"""Generate aligned before / after plates from viewer/podium-views.json captures."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'全景建筑版/实景核对'
WORK=ROOT/'dist/podium'
BOLD='C:/Windows/Fonts/msyhbd.ttc'
REGULAR='C:/Windows/Fonts/msyh.ttc'


def plate(title, filename, rows, width=930):
    pairs=[]
    for key, label, box in rows:
        pair=[]
        for stage in ('before','after'):
            img=Image.open(WORK/stage/(key+'.jpg')).crop(box)
            pair.append(img.resize((width,round(width*img.height/img.width)),Image.Resampling.LANCZOS))
        pairs.append((label,pair))
    canvas=Image.new('RGB',(2*width+100,152+sum(pair[0].height+78 for _,pair in pairs)),'#f5f5f0')
    d=ImageDraw.Draw(canvas)
    def line(x,y,t,sz,ink='#23383f',font=REGULAR):
        d.text((x,y),t,fill=ink,font=ImageFont.truetype(font,sz))
    line(40,23,title,40,font=BOLD)
    line(40,92,'修改前',26,'#596c71',BOLD)
    line(width+60,92,'修改后',26,'#05685f',BOLD)
    y=141
    for label,pair in pairs:
        for x,img in zip((40,width+60),pair):
            canvas.paste(img,(x,y))
        y+=pair[0].height
        line(40,y+12,label,24)
        y+=78
    canvas.save(OUT/(filename+'.jpg'),quality=95,subsampling=0)


if __name__=='__main__':
    plate('中国华润大厦  /  塔脚与入口','华润塔脚同机位',[
        ('base','01   柱脚与斜撑向上衔接，折面玻璃退至金属构件后方。',(124,45,1156,649)),
        ('lobby','02   雨棚下方补齐三角支架，玻璃门和上亮窗分开。',(102,143,1178,609)),
        ('canopy','03   从斜上方看雨棚折脊、分格和边框。入口开间及进深按照片估绘。',(50,56,1230,638))])
    plate('后海  /  联想后海中心与深创投广场','联想与深创投同机位',[
        ('lenovo','01   联想后海中心双塔。清理重叠的深浅线条，保留悬挑和屋顶。',(340,0,900,640)),
        ('front','02   深创投广场正立面。八跨折肋沿高度分四段交替汇合。',(449,0,831,660)),
        ('detail','03   深创投广场近景。分开折面玻璃、银白肋与层间收边。',(231,65,1049,590))],580)
    plate('滨海大道与沙河西路  /  立交接缝','立交路面同机位',[
        ('roads','01   立交全景。主线、辅路和匝道沿用相邻路面的材质，保留高差与投影。',(0,0,1280,660)),
        ('ramp','02   东段衔接。沿相邻道路边缘收口，修复切口露绿和边线突断。',(140,95,1140,562))])
