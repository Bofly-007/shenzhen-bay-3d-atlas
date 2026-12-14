"""Reference-only imagery in the ignored local build folder."""
from pathlib import Path
import math
from urllib.parse import urlencode
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist' / 'references'
SITES = {'citic':(1710,614,500,460),'onebay':(-833,-1110,340,310),
         'antiya':(2085,1245,360,320),'houhai':(-1120,160,750,800),
         'north':(790,2875,720,450),'bay':(2450,800,1750,1260)}
def request(tag,rect):
    x,y,w,h=rect
    dx=111320*math.cos(math.radians(22.5192))
    bounds=[113.946+(x-w/2)/dx,22.5192+(y-h/2)/111320,
            113.946+(x+w/2)/dx,22.5192+(y+h/2)/111320]
    H=round(1350*(bounds[3]-bounds[1])/(bounds[2]-bounds[0]))
    url='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?'+urlencode({
        'bbox':','.join(f'{v:.8f}' for v in bounds),'bboxSR':4326,'imageSR':4326,'size':f'1350,{H}','format':'jpg','f':'image'})
    path=OUT/(tag+'.jpg')
    if not path.exists():
        result=subprocess.run(['curl.exe','-fsSL','--max-time','12',url],capture_output=True)
        if result.returncode or not result.stdout.startswith(b'\xff\xd8'):
            print('Unavailable',tag,result.returncode,flush=True)
            return
        path.write_bytes(result.stdout)
    print(tag,path.stat().st_size,flush=True)
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for tag,rect in SITES.items():
        request(tag,rect)
