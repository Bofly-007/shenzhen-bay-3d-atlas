"""Prepare paired crops from the two model revisions, matching all eleven cameras."""
import json
import district_compare as layout


def build():
    layout.WORK=layout.ROOT/'dist/courts'
    layout.OUT=layout.ROOT/'全景建筑版/双曲桥与住宅复核'
    old,new=[json.loads((layout.WORK/(pre+'cameras.json')).read_text()) for pre in ('old-','')]
    assert len(old)==11 and old==new
    layout.spread('双曲桥与住宅街坊',[
        ('inlet','人才公园北侧   /   双曲桥、湖湾与林缘',1.09,564,390),
        ('houhaiHomes','后海住宅区   /   蔚蓝海岸、育德佳园与后海村',1.13,575,371),
        ('village','后海村   /   楼间街巷与屋顶',1.22,570,383),
        ('t2Terraces','联泰超总湾 T2 西北侧   /   水塘边的长条楼与折线联排',1.17,580,385)])
    layout.spread('湖岸与住宅近景',[
        ('parkLawn','双曲桥西岸   /   草坪、环路与滨水步道',1.15,575,375),
        ('inletWood','东岸   /   水边林带和林下步道',1.2,563,377),
        ('azure','蔚蓝海岸   /   住宅阳台与楼间绿地',1.18,572,391),
        ('yude','育德佳园及相邻街坊   /   楼间庭院',1.23,574,361),
        ('bihai','碧海天家园与云海天城世家   /   临街立面',1.15,560,372),
        ('haiyi','海逸苑   /   住宅群与庭院',1.15,564,367)])


if __name__=='__main__':build()
