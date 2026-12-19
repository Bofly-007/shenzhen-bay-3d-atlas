"""Pair the four-tower viewer captures and list the photo references from their audit."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'dist/four'
OUT = ROOT / '全景建筑版/实景核对'
LABELS = {
    'B2676': ('A8 音乐大厦', '通高菱形折面与顶部三道凹口', 'a8', 640, 'a8Top'),
    'B2877': ('盈峰中心', '三角外框逐层转为直框，中段内退', 'a8', 1090, 'inforeTop'),
    'B2677': ('爱尔眼科大厦 · 深圳湾城际酒店', '交替竖梃与两层深色基座', 'aier', 640, 'aierTop'),
    'B2900': ('荣超后海大厦', '圆角玻璃、成对竖肋与放射状屋面梁', 'rong', 640, 'rongTop'),
}
LINKS = {
    'B2676': ['建筑档案', '端墙实拍', '侧面实拍', '屋面航片'],
    'B2877': ['地图定位', '盈峰官方资料', '官方照片', '立面照片一', '立面照片二', '东南向全景', '屋面航片'],
    'B2677': ['大厦定位', '酒店定位', '东南向全景', '酒店入口照片', '屋面航片'],
    'B2900': {'directory':'建筑档案', 'north':'背面实拍', 'southeast':'四塔实景照片',
              'corner':'转角实拍', 'entrance':'入口影像', 'roof':'屋面航片'},
}


def compose(audit):
    width, gap, margin, side = 1056, 30, 44, 660
    starts = (margin, margin+width+gap)
    full = 2*width+gap+2*margin
    header, step = 740, 759
    page = Image.new('RGB', (full, header+len(LABELS)*step+75), '#f4f5f1')
    d = ImageDraw.Draw(page)
    teal, ink, grey = '#096355', '#17373f', '#4c646c'

    def label(x,y,msg,size,color=ink,bold=False):
        font = ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc', size)
        assert d.textbbox((x,y),msg,font=font)[2] < full-22
        d.text((x,y),msg,fill=color,font=font)

    def photo(stage,key,rect):
        with Image.open(WORK/stage/(key+'.jpg')) as img:
            assert img.size == (1280,660)
            assert 0 <= rect[0] < rect[2] <= img.width and 0 <= rect[1] < rect[3] <= img.height
            return img.crop(rect)

    label(margin,22,'滨海大道北侧四塔   /   同机位模型对比',46,bold=True)
    label(margin,95,'修改前',32,grey,True)
    label(starts[1],95,'修改后',32,teal,True)
    for x,stage in zip(starts,('before','after')):
        img = photo(stage,'match',(0,0,1280,660))
        page.paste(img.resize((width,545),Image.Resampling.LANCZOS),(x,154))
    for idx,(code,(title,note,view,center,top)) in enumerate(LABELS.items()):
        y = header+idx*step
        label(margin,y, f'{idx+1:02}   {title}',31,ink,True)
        label(730,y+5, f"{code}   /   {audit['towers'][code]['top']:g} 米",25,grey)
        label(starts[1],y+4,note,26,teal,True)
        for x,stage in zip(starts,('before','after')):
            im = photo(stage,view,(center-182,0,center+182,side))
            page.paste(im,(x,y+61))
            roof = photo(stage,top,(300,0,980,side))
            page.paste(roof,(x+376,y+61))
            # Repeated keys keep the before/after order visible when zoomed in.
            text = '修改前' if stage=='before' else '修改后'
            d.rectangle((x,y+61,x+93,y+99),fill=grey if stage=='before' else teal)
            label(x+9,y+65,text,21,'white',True)
    label(margin,page.height-66,'左右均为模型渲染。每栋依次展示立面和屋顶，实拍依据及估绘范围见《滨海四塔资料》。',26,grey)
    page.save(OUT/'滨海四塔同机位.jpg',quality=95,subsampling=0)


def references(audit):
    lines = [
        '# 滨海大道北侧四塔',
        '[同机位模型前后对比](滨海四塔同机位.jpg) · [打开深圳湾全景](../深圳湾_全景建筑.html)',
        '对比图左侧为修改前的模型，右侧为修改后的模型。第一排复现截图视角，下方从西向东逐栋展示立面和屋顶。每组前后画面使用相同的镜头、白天光照和裁切范围。',
        '可对照[东南方向的四塔实景]('+audit['evidence']['B2900']['sources']['southeast']+')查看各楼的相对位置、幕墙分格和底部退让。各楼的屋面依据为 Esri World Imagery 航片，链接指向对应位置。照片和航片的拍摄时间未核实，在线底图可能更新。高楼屋顶受斜视影响，楼位沿用地面轮廓。',
        '| 从西往东 | 编号 | 模型顶部标高 | 单独保留的相邻部件 |\n|---|---|---:|---|\n' +
        '\n'.join(f"| {LABELS[k][0]} | {k} | {audit['towers'][k]['top']:g} 米 | {audit['towers'][k]['annex']} |" for k in LABELS),
    ]
    for code,(name,*_) in LABELS.items():
        t = audit['towers'][code]
        ev = audit['evidence'][code]
        assert ev['code']==code and ev['name']==t['name'] and t['annexOverlapUpperBound']==0
        src, labels = ev['sources'],LINKS[code]
        pairs = ([(labels[k],src[k]) for k in labels] if isinstance(src,dict)
                 else list(zip(labels,src,strict=True)))
        assert all(url.startswith(('https://','http://')) for _,url in pairs)
        facade = ev['description'].split('。')[0].split('，按航片')[0]
        lines.extend((f'## {name}（{code}）',
                      ' · '.join(f'[{label}]({url})' for label,url in pairs),
                      facade+'。'+ev['roof'],ev['estimate']))
    lines.extend(('## 核查范围',
                  '四座主楼均保留原编号和标高。分别取各主楼低于相邻部件顶部的顶点，检查其平面包络与上表对应部件的地面轮廓，四组相交面积均为 0。楼顶设备的型号和精确数量未核实，图中分区仅表示影像可见的布局。'))
    (OUT/'滨海四塔资料.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')


if __name__=='__main__':
    evidence = json.loads((WORK/'audit.json').read_text(encoding='utf8'))
    compose(evidence)
    references(evidence)
