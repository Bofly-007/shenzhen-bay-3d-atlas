"""Build Android from the same checked offline HTML and GLB as Windows.

Keep signed APKs in the parent of the checkout. Align/sign the unsigned
output with Android build-tools, then use --verify on the signed APK.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
from zipfile import ZipFile

from PIL import Image, ImageDraw

from atlas_android import assets, ROOT, WORK, VERSION, SHELL, SHELL_HASH

ICONS = ROOT / 'design/icons'


def icon_assets(src, name):
    if not name:
        return {}
    base = ICONS / name
    icon = Image.open(base.with_suffix('.png')).convert('RGBA')
    assert icon.size == (1024, 1024)
    result = {'assets/icons/icon.svg': base.with_suffix('.svg').read_bytes()}
    # Fill the full adaptive layer. The Android launcher applies its own
    # mask to the inner 72 dp of the 108 dp asset. Do not double mask it.
    expanded = Image.new('RGBA', (1536, 1536), icon.getpixel((512, 8)))
    expanded.alpha_composite(icon, (256, 256))
    rounded = icon.copy()
    mask = Image.new('L', icon.size)
    ImageDraw.Draw(mask).ellipse((0, 0, 1023, 1023), fill=255)
    rounded.putalpha(mask)
    for key in src.namelist():
        if key.startswith('res/mipmap-') and key.endswith('.png'):
            image = expanded if 'foreground' in key else rounded if 'round' in key else icon
        elif key.endswith('splash_logo.png') or (key.startswith('assets/icons/') and key.endswith('.png')):
            image = icon
        else:
            continue
        size = Image.open(BytesIO(src.read(key))).size
        buf = BytesIO()
        image.resize(size, Image.Resampling.LANCZOS).save(buf, format='PNG')
        result[key] = buf.getvalue()
    return result


def build(check, name):
    assert sha256(SHELL.read_bytes()).hexdigest() == SHELL_HASH
    with ZipFile(SHELL) as src:
        # Reuse only the Android host and its native loader. An older APK
        # must never provide the map, catalogue, or WebGL viewer.
        edited = assets(src)
        updated = edited['assets/index.html']
        assert updated.count(b'installAtlasRender(e,f)') == 1
        info = json.loads(edited['assets/build-info.json'])
        edited.update(icon_assets(src, name))
        files = [i for i in src.infolist() if not i.filename.startswith('META-INF/')]
        if not check:
            WORK.mkdir(parents=True, exist_ok=True)
            check = WORK / ('atlas-'+VERSION+'-unsigned.apk')
            with ZipFile(check, 'w') as out:
                for entry in files:
                    k = entry.filename
                    out.writestr(k, edited[k] if k in edited else src.read(k), compress_type=entry.compress_type)
        with ZipFile(check) as out:
            assert sorted(k for k in out.namelist() if not k.startswith('META-INF/')) == sorted(i.filename for i in files)
            for entry in files:
                k = entry.filename
                assert out.read(k) == (edited[k] if k in edited else src.read(k)), k
            print('Verified', len(files), 'files including current offline map and renderer')
            print('Model', info['model']['sha256'], 'HTML', sha256(updated).hexdigest())
            print(check.name, sha256(check.read_bytes()).hexdigest(), check.stat().st_size)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', type=Path)
    parser.add_argument('--icon', choices=[i.stem for i in ICONS.glob('*.svg')], default='atlas')
    args = parser.parse_args()
    build(args.verify, args.icon)


if __name__ == '__main__':
    main()
