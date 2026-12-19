"""Matched offline views of the axis, headquarters, lake and medical campus."""
import json
from shahe_compare import spread
from district_compare import ROOT

PAGES=[
    ('中央绿轴全景',[
        ["axisPlan","中央绿轴 · 南北全景   /   横向俯看三个分区及两处过街衔接",1.03],
        ["axisStation","中央绿轴 · 车站广场   /   东侧进站与西侧 C 塔入口",1.03],
        ["axisArts","中央绿轴 · 演艺草坪   /   南侧草坪与水湾",1.03]]),
    ('林间步道与车站广场',[
        ["axisWood","中央绿轴 · 生态林   /   北段生态林和林间小径",1.03],
        ["axisGlass","中央绿轴 · 采光顶   /   车站的水晶山丘采光顶",1.03],
        ["axisLawn","中央绿轴 · 林下看台   /   林缘看台和草坪",1.03]]),
    ('碳云总部与入口',[
        ["icGroup","碳云与京东 · 街区   /   北侧街坊与庭院",1.03],
        ["icTower","碳云 · 空中花园   /   斜向种植带和四座花园桥",1.03],
        ["icCourt","碳云 · 入口与水院   /   低区入口和水庭",1.03]]),
    ('碳云屋顶与京东总部',[
        ["icRoof","碳云 · 顶部花园   /   双塔屋面和桥端",1.03],
        ["icJD","京东 · 东西塔   /   沿塔间凹槽布置的空中花园",1.03],
        ["icHub","京东 · 剧场前场   /   剧场与展厅入口",1.03]]),
    ('东侧总部街坊',[
        ["hqEastPlan","深超总 · 东侧四街坊   /   四街坊总览",1.03],
        ["hqPhones","传音、迎海与中国电子   /   核对建筑间的空地、低楼和通道",1.03],
        ["hqRing","中国电子 · 环院   /   环院、连体与屋面",1.03]]),
    ('联泰与深圳潮周边',[
        ["hqRow","联泰超总湾 · 院落   /   低层办公楼之间的树带",1.03],
        ["hqWavePlot","深圳潮 · 东侧街坊   /   中兴与东侧规划用地",1.03],
        ["hqPhoneLow","传音与迎海 · 沿街   /   临街裙房和露台",1.03]]),
    ('中信天幕',[
        ["vaultWest","中信 · 西侧天幕   /   玻璃和支撑采用同一截面",1.03],
        ["vaultHigh","中信 · 弧面网格   /   从高处看纵向网格过渡",1.03],
        ["vaultLow","中信 · 南侧檐下   /   裙房和低檐衔接",1.03]]),
    ('招行四栋配楼',[
        ["cmbSteps","招行 · 四栋配楼   /   从南面看四栋配楼的退台",1.03],
        ["cmbSide","招行 · 侧看退台   /   分段收进的楼层",1.03],
        ["cmbRoof","招行 · 台地花园   /   北排和南排的台地花园",1.03]]),
    ('C塔基座与拱下步廊',[
        ["ctSteps","C 塔 · 南侧基座   /   保留双塔弧线，补足入口层次",1.03],
        ["ctArcade","C 塔 · 拱下步廊   /   跨接花园和临街台阶",1.03],
        ["ctEastGate","C 塔 · 绿轴侧入口   /   从绿轴回看东侧入口",1.03]]),
    ('欢乐海岸与岛群',[
        ["ocLake","欢乐海岸 · 湖区全景   /   保留原有水面和岛屿",1.03],
        ["ocVillas","欢乐海岸 · 西岸岛群   /   低层组团、岸线与步道",1.03],
        ["ocStage","欢乐海岸 · 水秀岸边   /   水秀剧场的扇形看台",1.03]]),
    ('水街与港大医院',[
        ["ocMall","欢乐海岸 · 北岸商业   /   购物中心与岸边步行带",1.03],
        ["ocCreek","欢乐海岸 · 东岸水街   /   沿水街的商业建筑和绿地",1.03],
        ["ocMedical","港大医院 · 院区   /   院区北部与外围道路",1.03]])]

if __name__=='__main__':
    work=ROOT/'dist/estuary'
    out=ROOT/'全景建筑版/总部与湖岸复核'
    before,after=[json.loads((work/(k+'cameras.json')).read_text(encoding='utf8')) for k in ('old-','')]
    keys=[row[0] for _,views in PAGES for row in views]
    assert set(after)==set(keys) and before==after and len(set(keys))==33
    for title,views in PAGES:
        spread(work,out,title,views)
    print('33 matched views')
