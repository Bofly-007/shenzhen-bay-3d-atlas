"""Stage the Windows desktop app for electron-builder --prepackaged.

Supply the installed SZ_3D directory, e.g. D:/apps/SZ_3D. No uninstaller,
user profile, or other local files are copied into the setup payload.
"""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from hashlib import sha256
from shutil import copyfile
import gzip
import json

from PIL import Image

from atlas_windows import ROOT, HTML, PORTABLE, package, unpack

VERSION = '2.0.6'
WORK = ROOT / 'dist' / ('win-' + VERSION)
ICONS = ROOT / 'design/icons'


def icon_resources(files):
    image = Image.open(ICONS / 'atlas.png').convert('RGBA')
    result = {'build/icon.ico': (ICONS / 'atlas.ico').read_bytes(),
              'app/icons/icon.svg': (ICONS / 'atlas.svg').read_bytes()}
    for name, (data, _) in files.items():
        if name.startswith('app/icons/') and name.endswith('.png'):
            size = Image.open(BytesIO(data)).size
            buf = BytesIO()
            image.resize(size, Image.Resampling.LANCZOS).save(buf, format='PNG')
            result[name] = buf.getvalue()
    return result


def check(folder):
    _, files = unpack((folder / 'resources/app.asar').read_bytes())
    info = json.loads(files['app/build-info.json'][0])
    assert info['version'] == json.loads(files['package.json'][0])['version'] == VERSION
    model = gzip.decompress(files['app/model.glb.gz'][0])
    assert sha256(model).hexdigest() == info['model']['sha256']
    assert model == (ROOT / HTML).with_suffix('.glb').read_bytes()
    assert all(files[k][0] == data for k, data in icon_resources(files).items())
    assert files['build/icon.ico'][0] == (folder / 'resources/SZ_3D-atlas.ico').read_bytes()
    assert b'installAtlasRender(e,f)' in files['app/index.html'][0]
    print('Verified Windows', info)


def stage(installed):
    directory = WORK / 'app'
    project = WORK / 'setup'
    (directory / 'resources').mkdir(exist_ok=True, parents=True)
    (project / 'build').mkdir(exist_ok=True, parents=True)
    raw = (installed / 'resources/app.asar').read_bytes()
    _, files = unpack(raw)
    config = json.loads(files['electron-builder.json'][0])
    assert config['appId'] == 'com.sz3d.atlas'
    updated = package(raw, (ROOT / HTML).read_bytes(), release=VERSION, resources=icon_resources(files))
    (directory / 'resources/app.asar').write_bytes(updated)
    copyfile(ICONS / 'atlas.ico', directory / 'resources/SZ_3D-atlas.ico')
    copyfile(ICONS / 'atlas.ico', project / 'build/icon.ico')
    # Use only the runtime files that match the project's portable distribution.
    portable = PORTABLE.parents[3]
    for src in [*portable.glob('*'), *portable.glob('locales/*.pak')]:
        if not src.is_file() or src.suffix.lower() == '.exe':
            continue
        rel = src.relative_to(portable)
        if not (installed / rel).is_file():
            continue
        assert src.read_bytes() == (installed / rel).read_bytes(), rel
        (directory / rel).parent.mkdir(exist_ok=True)
        copyfile(src, directory / rel)
    assert len(list((directory / 'locales').glob('*.pak'))) >= 2
    copyfile(installed / 'SZ_3D.exe', directory / 'SZ_3D.exe')
    helper = installed / 'resources/elevate.exe'
    if helper.is_file():
        copyfile(helper, directory / 'resources/elevate.exe')
    check(directory)
    _, result = unpack(updated)
    (project / 'package.json').write_bytes(result['package.json'][0])
    config['directories']['output'] = '../output'
    config['nsis'].update(guid='d0888067-9c28-5e3f-bbc9-eeaec05f425b',
                          createDesktopShortcut='always',
                          artifactName='SZ_3D-Setup-${version}-x64.${ext}')
    config['publish'] = None
    config['nsis']['differentialPackage'] = False
    config['compression'] = 'normal'
    (project / 'electron-builder.json').write_text(json.dumps(config, indent=2), encoding='utf8')


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('folder', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    (check if args.verify else stage)(args.folder)
