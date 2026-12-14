"""Match the local review cameras. The sheets contain atlas renders only."""
from PIL import Image,ImageChops,ImageDraw,ImageFont
import houhai_comparison as layout


def elevations(title,columns,caption):
    # Crop the same side margins on both rows to keep all four full-height
    # elevations at the native scale of the viewer.
    width,height=376,760
    stride=width+16
    result=Image.new('RGB',(2*38+4*stride-16,1926),'#f5f5f1')
    d=ImageDraw.Draw(result)
    ink,green,muted='#162f35','#0e625d','#506969'
    def label(x,y,text,size,c=ink):
        d.text((x,y),text,fill=c,font=ImageFont.truetype(str(layout.FONT),size))
    label(38,26,'深圳湾    /    '+title,42)
    label(result.width-418,43,'2.0 预览    ·    同机位模型对照',26,muted)
    label(38,100,caption,26,green)
    d.line((38,157,result.width-38,157),fill='#b2c6bf',width=2)
    for i,(key,side,note) in enumerate(columns):
        x=38+i*stride
        label(x,181,side,31,green)
        label(x,231,note,22,muted)
        pair=[]
        for j,(version,tag) in enumerate([('next','改后'),('base','改前')]):
            im=Image.open(layout.WORK/'views'/f'{key}-{version}.png').convert('RGB')
            assert im.size==(1140,760)
            im=im.crop((570-width//2,0,570+width//2,height))
            pair.append(im)
            y=275+j*(height+35)
            result.paste(im,(x,y))
            d.rectangle((x,y,x+84,y+45),fill=green if j==0 else muted)
            label(x+16,y+6,tag,24,'white')
        assert ImageChops.difference(*pair).getbbox()
    label(38,1858,'方位以模型底图为准。折点高度和门厅尺寸为照片估值，西面遮挡处参考设计图和相邻立面推定。',25,muted)
    result.save(layout.OUT/(title+'.jpg'),quality=96,subsampling=0)
    result.thumbnail((900,1150))
    result.save(layout.WORK/(title+'.jpg'),quality=94)


if __name__=='__main__':
    layout.WORK=layout.WORK.parent/'corner'
    layout.OUT=layout.WORK.parent/'excellence'/'next'/'幕墙复核'
    layout.OUT.mkdir(exist_ok=True)
    elevations('乐信四立面对照',[
        ('lexEast','东面','左侧折返，右侧接北面'),
        ('lexNorth','北面','右侧合拢，上部短斜片分排'),
        ('lexWest','西面','左侧接北面，右下是门厅'),
        ('lexSouth','南面','右侧折返，左下是门厅')],
        '面向各立面观察。东、南面的上部折线在东南角交汇，北、西面的中下部折线在西北角交汇。')
    elevations('乐信跨角对照',[
        ('lex','东北角','东、北两面沿转角延续'),
        ('lexSE','东南角','上部交汇，低处呈 V 形'),
        ('lexSW','西南角','门厅向内斜收，折带在其上方'),
        ('lexNW','西北角','中下部交汇，西侧为估绘')],
        '东北角参照双楼实拍，西南角参照逸湖五街街拍。另两个角结合相邻立面及 NBBJ 设计图还原。')
    layout.sheet('中金转角对照',[('crown','倒三角银边沿圆角转折，斜撑位于玻璃内侧'),
                             ('cornerSide','侧面  ·  竖直幕墙延续到屋顶'),
                             ('overhead','俯视  ·  圆角顶板与上部轮廓')])
