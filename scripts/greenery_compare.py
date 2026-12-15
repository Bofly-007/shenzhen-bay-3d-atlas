"""Fifteen comparisons from the two models, with identical camera transforms."""
import json
from shahe_compare import spread
from district_compare import ROOT


PAGES = [
    ('深圳潮架空层', [
        ('waveNorth','北侧近景   /   两处深色玻璃体块遮挡了西侧的网格入口',1.02),
        ('wavePlaza','南面广场   /   悬挑层片、漏斗入口与东侧支撑',1),
        ('waveEast','东南角   /   按方案估绘直柱、斜柱和曲面坡顶，实际节点待核',1.24)]),
    ('沙河球场北段', [
        ('greenRiver','大沙河东岸   /   沿原有水塘补足球道、沙坑与林带',1),
        ('greenPonds','多塘区   /   草坪、果岭与沿岸小路',1.04),
        ('greenFair','深南大道两侧   /   北段球道与林缘',1.07)]),
    ('南山与大沙河', [
        ('greenCampus','深圳大学   /   湖岸林带与草坪',1),
        ('greenSW','南山西部   /   林地与道路边缘',1.04),
        ('greenShore','大沙河口   /   滩地与滨水绿带',1.05)]),
    ('深超总与华侨城', [
        ('greenBay','华侨城   /   湿地与水岸',1),
        ('greenCover','滨海大道   /   隧道上盖与道路两侧',1.05),
        ('greenPark','白石洲   /   公园林带与步道',1.07)]),
    ('山林与滨海绿带', [
        ('greenOCT','华侨城北部   /   林缘过渡',1),
        ('greenEast','东部公园   /   山林与园路',1.02),
        ('greenReeds','东部滨海   /   低灌丛与湿地边缘',1.06)])]


def compare():
    work = ROOT/'dist/greens'
    out = ROOT/'全景建筑版/全图绿化复核'
    old, new = [json.loads((work/(p+'cameras.json')).read_text(encoding='utf8')) for p in ('old-', '')]
    keys = [row[0] for _, views in PAGES for row in views]
    assert len(set(keys))==len(keys)==15 and set(keys)==set(new) and old==new
    for title, views in PAGES:
        spread(work, out, title, views)
    print('15 pairs verified across 5 sheets')


if __name__=='__main__':
    compare()
