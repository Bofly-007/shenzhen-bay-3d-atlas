"""Restore the continuous ground texture on the Binhai tunnel cover.
Control points use local east/north metres traced against Esri World Imagery.
"""
import numpy as np
import shapely as sp
from atlas2_audit import ROOT,MODEL,read_glb,meshes
from build_directory_atlas import combine
from build_atlas2 import verify
from city_detail import indexed
from replace_mapped_parts import _array
from scene import Scene
from yuehai_streets import flat
from talent_park import curve
from atlas2_sites import tree

SOURCE=ROOT/'dist/frames/edition'
WORK=ROOT/'dist/photo/green'
REPORT=ROOT/'全景建筑版/实景核对'
PATCH='Bay2 Binhai edge patch 16'
MARGINS='Streets/Binhai portals/Retained margins'
CIVIC='Projects/Masterplan/Civic spaces'

def restore(doc,blob):
    items={(n,m):p for n,m,p in indexed((doc,blob))}
    patch=items[MARGINS,PATCH]
    ref=items['Landscape/Parkland','Park lawns']
    assert 'TEXCOORD_0' in ref['attributes']
    def uv(p):
        a=_array(doc,blob,p['attributes']['POSITION'])
        return np.column_stack(((a[:,0]+2750)/8550,(3100+a[:,2])/4330)).astype('<f4')
    attr=doc['accessors'][ref['attributes']['TEXCOORD_0']]
    old=np.frombuffer(blob,dtype='<f4',count=2*attr['count'],offset=doc['bufferViews'][attr['bufferView']]['byteOffset']).reshape(-1,2)
    assert np.max(np.abs(old-uv(ref)))<2e-6
    a=_array(doc,blob,patch['attributes']['POSITION'])
    assert len(a)==39 and np.allclose(a[:,1],.22) and 1865<a[:,0].min()<1866 and 2909<a[:,0].max()<2910
    data=uv(patch)
    del old,a
    blob.extend(bytes(-len(blob)%4))
    patch['attributes']['TEXCOORD_0']=len(doc['accessors'])
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews']),componentType=5126,count=len(data),type='VEC2'))
    doc['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=data.nbytes,target=34962))
    blob.extend(data.tobytes())
    doc['buffers']=[dict(byteLength=len(blob))]
    patch['material']=ref['material']
    # Extend only the trunk bases of the existing 91 tree crowns above this deck.
    p=items[CIVIC,'HQ park bark']
    ai=p['attributes']['POSITION']
    a=_array(doc,blob,ai)
    ix=_array(doc,blob,p['indices']).reshape(-1,48)
    q=a[ix].mean(axis=1)
    chosen=(q[:,0]>2065)&(q[:,0]<2450)&(q[:,2]<-364)&(q[:,2]>-440)
    n=int(chosen.sum())
    assert n==91,n
    roots=np.unique(ix[chosen].ravel())
    roots=roots[a[roots,1]<1.71]
    assert len(roots) and a[roots,1].min()>1.61
    a[roots,1]=.21
    doc['accessors'][ai].update(min=a.min(0).tolist(),max=a.max(0).tolist())
    return n

def gardens():
    scene=Scene()
    for k,col in dict(stem='81745b',dark='537859',crown='679257',leaf='8d9f56',
                      tunnelWalk='e1dac7',tunnelEdge='bfbea5',tunnelPath='9c9f92',
                      tunnelLawn='a4bc74',tunnelTile='d3ba7f').items():
        scene.mat('Bay2 '+k,col,.01,.83)
    g='Landscape/Binhai deck gardens/'
    def line(points,width):
        return curve(points,1.75).buffer(width/2,quad_segs=4)
    west=[(1946,425),(1978,410),(1996,396),(2012,379),(2025,357)]
    east=[(2698,360),(2706,374),(2736,388),(2775,395),(2800,405),(2819,423),(2827,441)]
    broad=sp.union_all([line(west,6.2),line(east,7.3)])
    foot=sp.union_all([line(points,w) for points,w in [
        ([(1914,425),(1946,425),(1990,425),(2045,426),(2066,426)],4.8),
        ([(2066,426),(2065,416),(2055,399),(2048,380),(2043,362),(2025,357)],4.3),
        ([(2672,427),(2685,430),(2715,424),(2732,406),(2747,396),(2767,420),(2771,437)],3.6),
        ([(2685,430),(2699,414),(2706,392),(2704,372)],3.8),
        ([(2767,420),(2790,426),(2810,423),(2819,423)],3.35),
        ([(2747,396),(2770,397),(2790,403),(2807,413),(2819,423)],2.8),
        ([(2672,427),(2691,435),(2740,436),(2795,436),(2827,441)],3.5),
        ([(2736,388),(2747,396)],6.5)]])
    lawns=sp.union_all([sp.Polygon([(1948,425),(2065,426),(2062,410),(2046,377),(2043,362),(2026,358),(1992,402)]),
                        sp.Polygon([(2683,431),(2769,436),(2827,440),(2803,409),(2772,395),(2730,386),(2703,369),(2703,407)])])
    flat(scene,g+'Planting','tunnelLawn',lawns,.66)
    flat(scene,g+'Paths','tunnelEdge',foot.union(broad).buffer(.35,quad_segs=3),.94)
    flat(scene,g+'Paths','tunnelWalk',foot.difference(broad),1.01)
    flat(scene,g+'Paths','tunnelPath',broad,1.04)
    for i in range(4):
        for j in range(4):
            if (i+j)%2:continue
            x=2781+i*4.4;y=407+j*3.9
            tile=sp.Polygon([(x-2,y),(x,y-2),(x+2,y),(x,y+2)])
            if tile.disjoint(foot.union(broad)):flat(scene,g+'Planting','tunnelTile',tile,.735)
    # Crown positions follow visible dots on the two lawns. Keep roads clear.
    keep=foot.union(broad)
    for i,(x,y) in enumerate([(1914,391),(1923,391),(1932,390),(1940,390),(1950,390),
                              (1964,431),(1983,431),(1998,431),(2014,431),(2738,406),
                              (2743,410),(2749,412),(2755,415),(2731,424),(2749,430),
                              (2870,379),(2882,378),(2895,379),(2875,424),(2895,426)]):
        if sp.Point(x,y).distance(keep)>2.8:tree(scene,g+'Planting',x,y,.21,2.41,i)
    return scene

def apply(doc,blob):
    WORK.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    tile=WORK/'gardens.glb'
    print(gardens().save(tile))
    layer=read_glb(tile)
    for path,v,ix in meshes(*layer):
        t=v[ix].astype(float)
        assert np.isfinite(t).all() and np.all(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-7),path
    out,b=combine((doc,blob),layer,{},replace_paths=set())
    n=restore(out,b)
    (REPORT/'绿带实景核对.md').write_text(
        '# 滨海大道深超总段隧道上盖\n\n'
        '按东西两端洞口、北侧路口、南侧海岸步道和中部树阵定位。建议正上方观察，中心东 2360 米、北 410 米，视野宽约 1120 米。\n\n'
        '斜线从东 1867.3、北 359.9 延至东 2909.9、北 446.5 米。草地标高均为 0.22 米。旧隧道开口裁切后留有 13 个纯色三角面，紧邻使用纹理的原草地，形成可见色差。该分界在无光照的正投影中也存在。已将这 13 个面恢复为原草地材质，按全图相同坐标计算纹理。未移动道路、洞口或海岸。\n\n'
        f'原有 {n} 棵树的树干底部在约 1.65 米处，现向下延伸接地。中部航片仍有施工区，保留既有未来规划示意树阵，位置不代表已种植。两端可辨的园路、绿地与少量树冠按影像估绘，路宽、铺装、树种与未建区域尚未实测。\n\n'
        '参照 [Esri World Imagery](https://www.arcgis.com/home/webmap/viewer.html?center=113.969,22.52288&level=18&basemap=satellite) 对应已有工程影像 4_2 与 5_2。\n',encoding='utf-8')
    return out,b

if __name__=='__main__':
    verify(*apply(*read_glb(SOURCE/MODEL)),SOURCE)
