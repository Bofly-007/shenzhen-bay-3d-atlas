"""Build a side-by-side Windows preview from the existing SZ_3D runtime."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copytree, ignore_patterns
from hashlib import sha256
import gzip
import json

from atlas_windows import ROOT, HTML, unpack, package

def build(runtime,folder,atlas,product_name='SZ_3D 未来全景'):
    assert runtime.is_dir() and not folder.exists()
    assets=Path('resources/app.asar')
    source=(runtime/assets).read_bytes()
    _,files=unpack(source)
    info=json.loads(files['package.json'][0])
    # Separate Electron's single-instance lock and window state from the installed app.
    info['productName']=product_name
    doc=atlas.read_bytes()
    assert b'installBuildingFocus(' in doc and b'id="reviewToggle"' not in doc
    updated=package(source,doc,resources={'package.json':json.dumps(info,ensure_ascii=False,indent=2).encode()})
    copytree(runtime,folder,ignore=ignore_patterns('app.asar'))
    (folder/assets).write_bytes(updated)
    _,result=unpack((folder/assets).read_bytes())
    model=gzip.decompress(result['app/model.glb.gz'][0])
    assert model==atlas.with_suffix('.glb').read_bytes()
    assert b'installBuildingFocus(' in result['app/index.html'][0]
    print('Verified',folder/'SZ_3D.exe',sha256(model).hexdigest())

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,default=ROOT/'dist/win-2.0.3/app')
    parser.add_argument('--output',type=Path,default=ROOT/'dist/SZ_3D-未来全景')
    parser.add_argument('--atlas',type=Path,default=ROOT/HTML)
    parser.add_argument('--product-name',default='SZ_3D 未来全景')
    opts=parser.parse_args()
    build(opts.runtime,opts.output,opts.atlas,opts.product_name)
