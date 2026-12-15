"""Rebuild the offline assets in the verified SZ_3D 1.0.2 WebView shell.

Run with the project's 1.0.2 APK, align and sign with Android build-tools, then
use --verify on the result. No keystore access or signing data is needed here.
"""
import argparse
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import zipfile
from atlas_windows import ROOT, HTML, loader

VERSION = '2.0.0'
CODE = 4
WORK = ROOT / 'dist/mobile'
SHELL = WORK / 'atlas-v102.apk'
SHELL_HASH = 'ed743f10d29733ad4d9c0db505c3f0397fe35d5aa89fd07512bebc1b13390bde'


def manifest(data):
    # Equal-length UTF-16 replacements keep the Android binary XML string
    # pool intact. Match versionCode by resource ID in the manifest element.
    old, new = (v.encode('utf-16le') for v in ('1.0.2', VERSION))
    assert len(old)==len(new) and data.count(old)==1
    m = bytearray(data.replace(old, new))
    assert struct.unpack_from('<HHI', m)==(3, 8, len(m))
    pos, changed = 8, 0
    ids = ()
    while pos < len(m):
        tag, header, size = struct.unpack_from('<HHI', m, pos)
        assert 8<=header<=size<=len(m)-pos
        if tag==0x180:
            ids = struct.unpack_from('<%dI' % ((size-header)//4), m, pos+header)
        if tag==0x102:
            start, stride, n = struct.unpack_from('<HHH', m, pos+24)
            for i in range(n):
                offset = pos + header + start + i*stride
                name, = struct.unpack_from('<I', m, offset+4)
                if name<len(ids) and ids[name]==0x0101021b:
                    assert m[offset+15]==0x10 and struct.unpack_from('<I', m, offset+16)==(3,)
                    struct.pack_into('<I', m, offset+16, CODE)
                    changed += 1
            break
        pos += size
    assert changed==1
    return m


def assets(original):
    html = (ROOT/HTML).read_bytes()
    match = re.search(rb'<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)</script>', html)
    assert match and b'waveNorth' in html and b'greenRiver' in html
    gz = base64.b64decode(match[1], validate=True)
    main = html[:match.start(1)] + html[match.end(1):]
    main = main.replace(loader(main), loader(original.read('assets/index.html')))
    assert main.count(b'model.glb.gz')==1
    data = gzip.decompress(gz)
    assert data == (ROOT/HTML).with_suffix('.glb').read_bytes()
    info = json.loads(original.read('assets/build-info.json'))
    info.update(version=VERSION, model=dict(bytes=len(data), gzipBytes=len(gz), sha256=sha256(data).hexdigest()))
    print(info)
    return {'AndroidManifest.xml':manifest(original.read('AndroidManifest.xml')),
            'assets/index.html':main, 'assets/model.glb.gz':gz,
            'assets/build-info.json':(json.dumps(info, indent=2)+'\n').encode()}


def build(verify):
    assert sha256(SHELL.read_bytes()).hexdigest()==SHELL_HASH
    with zipfile.ZipFile(SHELL) as original:
        changed = assets(original)
        files = [r for r in original.infolist() if not r.filename.startswith('META-INF/')]
        if not verify:
            verify = WORK/'atlas-unsigned.apk'
            with zipfile.ZipFile(verify, 'w') as output:
                for r in files:
                    name = r.filename
                    content = changed[name] if name in changed else original.read(name)
                    method = zipfile.ZIP_STORED if name=='assets/model.glb.gz' else r.compress_type
                    output.writestr(name, content, compress_type=method)
        with zipfile.ZipFile(verify) as actual:
            names = [n for n in actual.namelist() if not n.startswith('META-INF/')]
            assert sorted(names)==sorted(r.filename for r in files)
            for r in files:
                key = r.filename
                expected = changed[key] if key in changed else original.read(key)
                assert actual.read(key)==expected, key
        print(verify.name, sha256(verify.read_bytes()).hexdigest(), verify.stat().st_size)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', type=Path)
    build(parser.parse_args().verify)
