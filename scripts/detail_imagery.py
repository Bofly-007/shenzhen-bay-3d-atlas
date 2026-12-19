"""Reference imagery for interpreting surface classes. Only derived observations go in the atlas."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import math, subprocess, json
from urllib.parse import urlencode
from PIL import Image
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'dist/detail_area'
PHOTOS=WORK/'refs'
WEST,NORTH=-2750,3100
DX,DY=1068.75,1082.5
PX=2.4
CELLS=[(i,j) for i in range(8) for j in range(4)]
def ref(i,j):
    left=WEST+DX*i-65
    top=NORTH-DY*j+65
    w=DX+130
    h=DY+130
    scale=111320*math.cos(math.radians(22.5192))
    bb=[113.946+left/scale,22.5192+(top-h)/111320,113.946+(left+w)/scale,22.5192+top/111320]
    width=round(w*PX)
    height=round(h*PX*math.cos(math.radians(22.5192)))
    opts={'bbox':','.join(f'{v:.8f}' for v in bb),'bboxSR':4326,'imageSR':4326,'size':f'{width},{height}','format':'jpg','f':'image'}
    return PHOTOS/f'{i}_{j}.jpg',left,top,w,h,opts
def fetch(key):
    path,*_,params=ref(*key)
    if path.exists():return
    for dim in (2877,2240,1584,1270):
        base='server.arcgisonline.com'
        raw=[int(v) for v in ref(*key)[5]['size'].split(',')]
        params['size']=f'{dim},{round(dim*raw[1]/raw[0])}'
        url='https://'+base+'/ArcGIS/rest/services/World_Imagery/MapServer/export?'+urlencode(params)
        res=subprocess.run(['curl.exe','-fsSL','--connect-timeout','8','--max-time','50',url],capture_output=True)
        if res.stdout.startswith(b'\xff\xd8'):
            try:
                im=Image.open(BytesIO(res.stdout));im.load()
            except OSError:continue
            path.write_bytes(res.stdout)
            return
    print('Unavailable',key,res.stderr[-70:],res.stdout[:70],flush=True)
if __name__=='__main__':
    PHOTOS.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(3) as pool:list(pool.map(fetch,CELLS))
    print(len(list(PHOTOS.glob('*.jpg'))),'tiles')
