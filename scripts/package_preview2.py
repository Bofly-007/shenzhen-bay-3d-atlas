"""Create an isolated Windows preview from an existing SZ_3D Electron runtime."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copyfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
APP='SZ_3D-2.0-preview'


def package(runtime,source,destination):
    assert runtime.name=='SZ_3D' and destination.name==APP and not destination.is_relative_to(runtime)
    resources=destination/'resources'/'app'
    for part in ('app','build'):
        (resources/part).mkdir(parents=True,exist_ok=True)
    (destination/'locales').mkdir(exist_ok=True)
    for part in runtime.iterdir():
        if part.is_file() and (part.suffix.lower() in {'.dat','.dll','.pak','.bin','.json','.txt','.html'} or part.name=='SZ_3D.exe'):
            copyfile(part,destination/(APP+'.exe' if part.name=='SZ_3D.exe' else part.name))
    for part in (runtime/'locales').glob('*.pak'):
        copyfile(part,destination/'locales'/part.name)
    for part in ('LICENSE','NOTICE.md'):
        copyfile(ROOT/part,destination/part)
    entry=ROOT/'macos'
    with Image.open(entry/'icon.png') as img:
        img.convert('RGBA').save(resources/'build'/'icon.ico',sizes=[(16,16),(32,32),(48,48),(128,128),(256,256)])
    copyfile(entry/'preload.cjs',resources/'preload.cjs')
    main=(entry/'main.cjs').read_text('utf-8')
    assert 'com.sz3d.atlas' in main and "title: 'SZ_3D'" in main
    main=main.replace('com.sz3d.atlas','com.sz3d.atlas.preview2').replace("title: 'SZ_3D'","title: 'SZ_3D 2.0 预览'")
    main=main.replace('const APP_DIR =',"""app.setName('SZ_3D 2.0 Preview');
app.setPath('userData', path.join(app.getPath('appData'), 'SZ_3D-preview-2'));
const APP_DIR =""")
    (resources/'main.cjs').write_text(main,encoding='utf-8')
    (resources/'package.json').write_text(json.dumps({'name':'sz3d-preview-2','version':'2.0.0-preview.1',
        'productName':'SZ_3D 2.0 Preview','main':'main.cjs'},indent=2),encoding='utf-8')
    atlas=source/'深圳湾_全景建筑.html'
    copyfile(atlas,resources/'app'/'index.html')
    for a,b in [(atlas,resources/'app'/'index.html'),(runtime/'SZ_3D.exe',destination/(APP+'.exe'))]:
        assert hashlib.sha256(a.read_bytes()).digest()==hashlib.sha256(b.read_bytes()).digest()
    assert not (destination/'resources'/'app.asar').exists()
    print(destination,'runtime and offline page verified',sum(x.is_file() for x in destination.rglob('*')))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--source',type=Path,default=ROOT/'全景建筑版')
    package(**vars(parser.parse_args()),destination=ROOT/'dist'/APP)
