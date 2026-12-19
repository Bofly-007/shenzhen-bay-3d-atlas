"""Generate the seven matched view sheets from the offline viewer."""
import json
from shahe_compare import spread
from district_compare import ROOT

PAGES=[
    ('C塔背面与庭院',[
        ("ctPortal","从北侧看拱口   /   双塔底部的玻璃退台和贯通庭院",1.09),
        ("ctNorth","北侧入口   /   屋顶花园、回廊与庭院阶梯",1.04),
        ("ctStreet","西侧沿街   /   弧檐与塔身、玻璃裙房的交接",1.03)]),
    ('C塔西塔弧线',[
        ("ctFlow","西塔转角   /   将连续弯折的竖梃改为平顺的下弯曲线",1.07),
        ("ctFold","拱口近景   /   下沿转角和内退玻璃基座",1.07),
        ("ctSilk","南面全貌   /   两塔弧线和中庭入口",1.03)]),
    ('中信与招行总部',[
        ("banks","总部全景   /   招行主塔的折面与中信双塔的幕墙细节",1.02),
        ("bankAtrium","中信金融中心   /   弧形天幕、低层裙房与屋面",1.22),
        ("bankSouth","招商银行   /   四栋配楼、层间遮阳和屋顶花园",1.16)]),
    ('深湾二路与总部街坊',[
        ("bankRoad","深湾二路   /   路口衔接与行道树退让，车道为建成情景示意",1),
        ("bankRoofs","招行主塔以南   /   配楼、街道和院落",1.08),
        ("dcPlaza","神州数码双塔   /   地面通道、低楼和庭院",1.1)]),
    ('OPPO与东侧场地',[
        ("opTone","OPPO   /   塔身、冠顶和中庭统一采用深蓝灰玻璃",1.06),
        ("opCourtEast","东侧场地   /   场内通道、低楼与植被",1.05),
        ("opLot","场地近景   /   依施工期航片估绘成排低楼与临时设施",1.05)]),
    ('白石三道两校运动场',[
        ("twinFields","两校全景   /   环道与临街树带分开布置",1.09),
        ("westFields","深圳外国语学校国际部   /   西侧跑道和校舍",1.05),
        ("eastFields","深湾小学   /   东侧跑道、球场与院落",1.05)]),
    ('中信红树湾与红树西岸',[
        ("citicPark","中信红树湾北区   /   住宅屋面、林庭与步道",1.09),
        ("citicSouth","中信红树湾南区   /   两列住宅与园路",1.03),
        ("mangroveCourt","红树西岸   /   林地、庭院水景与沿街建筑",1.1)])]


if __name__=='__main__':
    work=ROOT/'dist/ribbon'
    out=ROOT/'全景建筑版/街区与总部复核'
    before,after=[json.loads((work/(k+'cameras.json')).read_text(encoding='utf8')) for k in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert set(after)==set(keys) and before==after and len(set(keys))==21
    for title,views in PAGES:
        spread(work,out,title,views)
    print('21 matched views')
