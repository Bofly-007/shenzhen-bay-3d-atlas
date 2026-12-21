"""Build offline Android assets from the current panorama and a pinned signed host."""
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
from atlas_windows import ROOT, HTML, loader

VERSION = '2.0.6'
CODE = 10
WORK = ROOT / 'dist' / ('mobile-' + VERSION)
# Advance the host only after separately signing and checking the new release.
# Do not write unsigned or aligned builds over this file.
SHELL_VERSION, SHELL_CODE = '2.0.6', 10
SHELL = ROOT.parent / f'SZ_3D-Android-{SHELL_VERSION}.apk'
SHELL_HASH = 'e56420fcc3d1668ae47483edf34c49e640f8d65ee8bdd6cf9422b1503371a94d'


def manifest(data, *, source_version=SHELL_VERSION, source_code=SHELL_CODE, version=VERSION, code=CODE):
    # Equal-length UTF-16 replacements keep the Android binary XML string
    # pool intact. Match versionCode by resource ID in the manifest element.
    old, new = (v.encode('utf-16le') for v in (source_version, version))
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
                    assert m[offset+15]==0x10 and struct.unpack_from('<I', m, offset+16)==(source_code,)
                    struct.pack_into('<I', m, offset+16, code)
                    changed += 1
            break
        pos += size
    assert changed==1
    return m


def assets(original, *, source_version=SHELL_VERSION, source_code=SHELL_CODE, version=VERSION, code=CODE):
    html = (ROOT/HTML).read_bytes()
    match = re.search(rb'<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)</script>', html)
    assert match and b'installAtlasRender(e,f)' in html and b'installAtlas2(' in html
    gz = base64.b64decode(match[1], validate=True)
    main = html[:match.start(1)] + html[match.end(1):]
    main = main.replace(loader(main), loader(original.read('assets/index.html')))
    assert main.count(b'model.glb.gz')==1
    data = gzip.decompress(gz)
    assert data == (ROOT/HTML).with_suffix('.glb').read_bytes()
    info = json.loads(original.read('assets/build-info.json'))
    info.update(version=version, model=dict(bytes=len(data), gzipBytes=len(gz), sha256=sha256(data).hexdigest()))
    print(info)
    return {'AndroidManifest.xml':manifest(original.read('AndroidManifest.xml'), source_version=source_version,
                                                   source_code=source_code, version=version, code=code),
            'assets/index.html':main, 'assets/model.glb.gz':gz,
            'assets/build-info.json':(json.dumps(info, indent=2)+'\n').encode()}


if __name__ == '__main__':
    from atlas_android_patch import main
    main()
