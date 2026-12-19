"""Create matched views of the bank, C, Huiyun, east bank and Baishizhou."""
import json
from shahe_compare import spread
from district_compare import ROOT

PAGES=[
    ('招行四栋配楼与内街',[
        ["bankBay","招行配楼 · 南立面   /   外高内低的三条圆端体量",1.027],
        ["bankAerial","招行配楼 · 屋顶   /   十二段独立屋面和内街",1.027],
        ["bankEntry","招行配楼 · 内街   /   从南侧复看两侧商业入口",1.027]]),
    ('C塔南入口',[
        ["ctSouth","C 塔 · 东南侧俯看   /   打开南侧通道，保留原塔身和弧檐",1.027],
        ["ctArrival","C 塔 · 南入口   /   门厅和东侧裙楼之间的台阶",1.027],
        ["ctPlatform","C 塔 · 南侧台地   /   低区踏步、采光顶与露台",1.027]]),
    ('汇云中心与瑧湾汇',[
        ["huiPlan","深湾汇云中心 · 全景   /   东西两片商业基座和塔楼",1.027],
        ["huiA","瑧湾汇 · 住宅与屋面   /   分栋屋顶、阳台窗带、设备间",1.027],
        ["huiCourt","深圳湾睿印 · 共享院落   /   上盖花园和人行通道",1.027]]),
    ('汇云中心主塔与低区',[
        ["huiOffice","汇云中心 · 办公楼   /   G、H 栋与附属屋顶",1.027],
        ["huiMain","汇云中心 · 主塔上部   /   冠顶中央构件和外围格架",1.027],
        ["huiSouth","汇云中心 · 南侧街坊   /   沿街屋顶和内院",1.027]]),
    ('大沙河东岸球道',[
        ["riverCourse","大沙河东岸 · 多塘球场   /   保留池塘和河道范围",1.027],
        ["riverLake","多塘球场 · 水岸和球车道   /   沿岸树带和过水小桥",1.027],
        ["riverNorth","多塘球场 · 北侧球道   /   重新划分的球道和沙坑",1.027]]),
    ('练习场和运动区',[
        ["riverRange","多塘球场 · 练习区   /   弧形棚、草地和边线",1.027],
        ["riverTennis","多塘球场 · 东侧运动区   /   三片球场和林带",1.027],
        ["riverClub","多塘球场 · 练习区南端   /   依原轮廓重建，采用高度数据估高",1.027]]),
    ('白石洲住宅与庭院',[
        ["shiPlan","白石洲 · 沙河东路东侧   /   同方向查看住宅和校园",1.027],
        ["shiHomes","白石洲 · 弧形住宅   /   修正住宅高度与庭院树带",1.027],
        ["shiCourt","白石洲 · 庭院与水景   /   折线平面、林间通道和水景",1.027]]),
    ('白石洲校园和沿街楼',[
        ["shiCampus","白石洲 · 校园运动区   /   按原场地范围估绘跑道和球场",1.027],
        ["shiBlocks","白石洲 · 中段住宅   /   楼间空间、街道和连续林带",1.027],
        ["shiStreet","白石洲 · 北侧街角   /   保留北侧施工场地",1.027]])]

if __name__=='__main__':
    work=ROOT/'dist/survey'
    out=ROOT/'全景建筑版/招行与沙河东路复核'
    before,after=[json.loads((work/(k+'cameras.json')).read_text(encoding='utf8')) for k in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert set(after)==set(keys) and before==after and len(set(keys))==24
    for title,views in PAGES:
        spread(work,out,title,views)
    print('24 matched views')
