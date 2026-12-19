"""Inspect the complete set of plan boundaries against registered overhead references.
Only measurements, local outlines and review flags are retained. No imagery in the GLB.
"""
import json, math
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
import shapely as sp
from atlas2_audit import ROOT, MODEL, shape, read_glb, write_csv
from detail_imagery import ref, WEST, NORTH, DX, DY, CELLS

REPORT=ROOT/'全景建筑版/精细复核'
FINDINGS=REPORT/'建筑影像判读.json'
GENERIC=('地图轮廓与类型化立面','补录地图轮廓与估高')
def cell(x,y):
    return min(7,max(0,int((x-WEST)//DX))),min(3,max(0,int((NORTH-y)//DY)))

def scan(r,p,photo,edges,origin,scale):
    import cv2 as cv
    x,y=origin
    sx,sy=scale
    result={'cell':'%d_%d'%cell(*r[3:5])}
    if p.geom_type!='Polygon' or p.area<12:
        return dict(result,check='小型或多片轮廓')
    def project(ring):
        a=np.asarray(ring.coords)
        return np.rint(np.column_stack(((a[:,0]-x)*sx,(y-a[:,1])*sy))).astype('int32')
    hull=project(p.exterior)
    u,v,w,h=cv.boundingRect(hull)
    if u<4 or v<4 or u+w>=photo.shape[1]-4 or v+h>=photo.shape[0]-4:
        return dict(result,check='跨幅或边缘待核')
    a=photo[v:v+h,u:u+w,:].astype('float32')
    inside=np.zeros((h,w),'uint8')
    rings=[project(t)-(u,v) for t in [p.exterior,*p.interiors]]
    cv.fillPoly(inside,[t.astype('int32') for t in rings],1)
    border=np.zeros_like(inside)
    cv.polylines(border,[rings[0].astype('int32')],True,1,1)
    outline=float(np.mean(edges[v:v+h,u:u+w][border>0]>0))
    bound=min(5,max(1.1,r[5]*.13))
    inner=cv.distanceTransform(np.pad(inside,1),cv.DIST_L2,5)[1:-1,1:-1]>bound*sx
    result['edge']=round(outline,3)
    if inner.sum()<40:return dict(result,check='内部采样不足')
    red,green,blue=a.transpose(2,0,1)
    luma=.299*red+.587*green+.114*blue
    vegetation=(green>red*1.09)&(green>blue*1.09)&(green>52)
    veg=np.mean(vegetation[inner]);dark=np.mean(luma[inner]<58)
    result.update(vegetation=round(float(veg),3),shadow=round(float(dark),3))
    if r[11] not in GENERIC:return dict(result,check='专项形体，保留原依据')
    if r[5]>26 or r[6]>.5:return dict(result,check='高层或架空，透视偏移待核')
    if veg>.25:return dict(result,check='树荫或场地疑点')
    if dark>.35:return dict(result,check='阴影较强')
    if outline<.36:return dict(result,check='屋面边缘不确定')
    if p.area<110:return dict(result,check='可用面积偏小')
    keep=inner&~vegetation&(luma>54)&(luma<243)
    if np.mean(keep[inner])<.60:return dict(result,check='混合地物')
    refgray=np.median(luma[keep]);rgb=np.median(a[keep],axis=0)
    if rgb[2]-rgb[0]>27 and rgb[2]>rgb[1]+9:family='blue'
    elif rgb[0]-rgb[2]>34 and rgb[0]>rgb[1]+19:family='clay'
    else: family='chalk' if refgray>=172 else 'slate' if refgray<112 else 'fog'
    result['tone']=family
    # Isolated rectangular contrasts, set back from the eave. No equipment
    # type or new storey is inferred. Deep shadow and vegetation are rejected.
    gray=cv.GaussianBlur(luma,(3,3),.67)
    contours=[]
    for polarity in (+1,-1):
        high=(gray-refgray)*polarity>max(30,np.median(abs(gray[keep]-refgray))*2.3)
        mask=(high&~vegetation&inside.astype(bool)).astype('uint8')
        mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((2,2),'uint8'))
        for c in cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
            area=cv.contourArea(c)
            if not 7*sx*sy<area<min(.32*p.area,380)*sx*sy: continue
            rect=cv.minAreaRect(c);l,b=rect[1]
            if min(l,b)<1.8*sx or area/(l*b)<.78:continue
            box=cv.boxPoints(rect)
            points=[[round(float(x+(u+ax)/sx),2),round(float(y-(v+ay)/sy),2)] for ax,ay in box]
            q=sp.Polygon(points)
            if not p.contains(q) or q.distance(p.boundary)<bound+.55: continue
            if any(q.distance(sp.Polygon(item[1]))<.65 for item in contours):continue
            contours.append((polarity,points))
    result['patches']=contours
    return dict(result,check='有矩形明暗分区' if contours else '屋面色系参考')

def review():
    import cv2 as cv
    REPORT.mkdir(exist_ok=True,parents=True)
    e=read_glb(ROOT/'dist/future/edition'/MODEL)[0]['extras']
    results={}
    for i,j in CELLS:
        path,left,top,w,h,_=ref(i,j)
        im=np.array(Image.open(path).convert('RGB'))
        sx,sy=im.shape[1]/w,im.shape[0]/h
        edge=cv.Canny(cv.GaussianBlur(cv.cvtColor(im,cv.COLOR_RGB2GRAY),(5,5),1.1),55,115)
        edges=cv.dilate(edge,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)))
        for r in e['cityIndex']:
            if cell(*r[3:5])!=(i,j):continue
            results[r[0]]=scan(r,shape(e['footprints'][r[0]]),im,edges,(left,top),(sx,sy))
    assert len(results)==len(e['cityIndex'])
    FINDINGS.write_text(json.dumps(results,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    print(Counter(d['check'] for d in results.values()))
if __name__=='__main__':review()
