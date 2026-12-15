"""Compare the delivered panorama and c168b0a at the same camera transforms."""
import json
from PIL import Image,ImageDraw
import district_compare as dc


def build():
    dc.WORK=dc.ROOT/'dist/neighbourhoods'
    dc.OUT=dc.ROOT/'全景建筑版/后海与粤海街坊复核'
    old,new=[json.loads((dc.WORK/(pre+'cameras.json')).read_text()) for pre in ('old-','')]
    assert len(new)==12 and old==new
    page=Image.new('RGB',(1440,1153),'#f7f7f3')
    draw=ImageDraw.Draw(page)
    draw.text((26,17),'后海与粤海街坊',fill=dc.INK,font=dc.HEADER)
    draw.text((1415,36),'深圳湾 3D 建筑图鉴    /    同机位对照',font=dc.TYPE,fill=dc.SEA,anchor='ra')
    for i,(key,title,crop,note) in enumerate([
        ('polySouth','保利剧院南侧',(328,15,813,736),'校园与球棚、水岸步道、观海台院落'),
        ('yuehaiBlocks','粤海街道文体中心周边',(301,16,845,740),'田径场、校舍、住宅与商业基座')]):
        x=24+710*i
        draw.text((x,91),title,font=dc.LABEL,fill=dc.INK)
        for j,(prefix,name) in enumerate([('old-','修改前'),('','修改后')]):
            im=Image.open(dc.WORK/(prefix+key+'.jpg')).crop(crop)
            # Use one portrait frame for each pair so that the streets align.
            width=338
            height=round(im.height*width/im.width)
            px=x+346*j
            draw.rectangle((px,139,px+width-1,179),fill=dc.SEA if j else dc.INK)
            draw.text((px+12,142),name,font=dc.TYPE,fill='white')
            page.paste(im.resize((width,height),Image.Resampling.LANCZOS),(px,183))
        draw.text((x,703),note,font=dc.TYPE,fill=dc.SEA)
        key2=('polyCampus','yuehaiFields')[i]
        for j,prefix in enumerate(['old-','']):
            im=Image.open(dc.WORK/(prefix+key2+'.jpg')).crop((159,30,980,728))
            page.paste(im.resize((338,287),Image.Resampling.LANCZOS),(x+j*346,751))
    draw.text((24,1062),'同一组左右相机位置和朝向一致。局部标高、屋面设备及绿化按航片估绘。',font=dc.TYPE,fill=dc.SEA)
    page.save(dc.OUT/'两处街坊对照.jpg',quality=95,subsampling=0)
    dc.spread('后海商业街与水岸',[
      ('polyCampus','保利剧院南侧   /   教学楼、田径场与北端顶棚',1.18,560,390),
      ('guanhaitai','观海台   /   住宅楼翼、庭院与园路',1.16,580,394),
      ('canalBank','水岸步道   /   保留底图水面与过街通道',1.15,558,387),
      ('retailNorth','商业街北侧   /   办公塔楼和商业基座的屋面细节',1.18,585,365)])
    dc.spread('粤海校园与住宅',[
      ('yuehaiFields','粤海街道文体中心两侧   /   两座田径场和校舍',1.26,565,386),
      ('yuehaiHall','文体中心所在楼   /   浅色大跨屋顶与设备区',1.28,561,344),
      ('shallowBay','卓越浅水湾   /   楼间花园、立面和屋顶',1.36,567,369),
      ('longyu','珑御府周边   /   住宅楼翼和庭院',1.31,561,365),
      ('donghai','东海万豪广场   /   商业基座与六处住宅部件',1.38,574,374),
      ('ecoHomes','深圳湾科技生态园相邻街坊   /   高层住宅及林下空间',1.25,555,405)])


if __name__=='__main__':build()
