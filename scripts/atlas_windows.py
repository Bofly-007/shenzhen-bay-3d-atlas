"""Update the existing preview from the local HTML or a Git revision, without keeping snapshots."""
import argparse
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess

ROOT=Path(__file__).resolve().parents[1]
HTML='全景建筑版/深圳湾_全景建筑.html'
PORTABLE=ROOT/'dist/SZ_3D-2.0-preview/resources/app/app/index.html'
def unpack(b):
    a,k,l,n=struct.unpack('<4I',b[:16])
    assert a==4 and l==k-4 and k==(n+3)//4*4+8
    header=json.loads(b[16:16+n])
    files={}
    def visit(parent,prefix):
        for name,r in parent.items():
            if 'files' in r:
                visit(r['files'],prefix+name+'/')
                continue
            assert 'offset' in r and not r.get('unpacked')
            start=8+k+int(r['offset'])
            data=b[start:start+r['size']]
            assert sha256(data).hexdigest()==r['integrity']['hash']
            files[prefix+name]=(data,r)
    visit(header['files'],'')
    return header,files

def loader(html):
    return html[html.index(b'async function u_()'):html.index(b'async function f_()')]

def package(raw,html,*,release=None,resources=None):
    header,files=unpack(raw)
    current=files['app/index.html'][0]
    match=re.search(rb'<script id="model-data"[^>]*>([a-zA-Z0-9+/=]+)</script>',html)
    assert match and b'installAtlasRender(e,f)' in html and b'installAtlas2(' in html
    gz=base64.b64decode(match[1],validate=True)
    glb=gzip.decompress(gz)
    assert glb[:4]==b'glTF' and int.from_bytes(glb[8:12],'little')==len(glb)
    main=html[:match.start(1)]+html[match.end(1):]
    main=main.replace(loader(main),loader(current)).replace(b'\r\n',b'\n')
    assert main.count(b'model.glb.gz')==1
    info=json.loads(files['app/build-info.json'][0])
    info['model']=dict(bytes=len(glb),gzipBytes=len(gz),sha256=sha256(glb).hexdigest())
    if release:
        info['version']=release
    updated={'app/build-info.json':(json.dumps(info,indent=2)+'\n').encode(),'app/model.glb.gz':gz,'app/index.html':main}
    if release:
        metadata=json.loads(files['package.json'][0])
        metadata['version']=release
        updated['package.json']=(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n').encode()
    if resources:
        assert resources.keys() <= files.keys()
        updated.update(resources)
    payload=bytearray()
    for name,(prior,r) in files.items():
        content=updated.get(name,prior)
        r.update(size=len(content),offset=str(len(payload)))
        length=r['integrity']['blockSize']
        r['integrity']['hash']=sha256(content).hexdigest()
        r['integrity']['blocks']=[sha256(content[i:i+length]).hexdigest() for i in range(0,len(content),length)]
        payload.extend(content)
    data=json.dumps(header,ensure_ascii=False,separators=(',',':')).encode()
    prefix=data+b'\0'*(-len(data)%4)
    archive=struct.pack('<4I',4,len(prefix)+8,len(prefix)+4,len(data))+prefix+payload
    _,after=unpack(archive)
    assert all(after[k][0]==updated.get(k,value) for k,(value,_) in files.items())
    print('Model',info['model']['sha256'],'app.asar',sha256(archive).hexdigest())
    return archive

def revision(ref):
    data=subprocess.check_output(['git','show',ref+':'+HTML],cwd=ROOT)
    if data.startswith(b'version https://git-lfs.github.com/spec/v1'):
        body=subprocess.check_output(['git','lfs','smudge',HTML],input=data,cwd=ROOT)
        assert b'oid sha256:'+sha256(body).hexdigest().encode() in data
        return body
    return data

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--asar',type=Path,required=True)
    parser.add_argument('--revision',help='e.g. 751c5e0. If omitted, use the working copy')
    parser.add_argument('--apply',action='store_true',help='Write the installed and portable previews')
    args=parser.parse_args()
    assert args.asar.name=='app.asar' and PORTABLE.is_file()
    original=args.asar.read_bytes()
    html=revision(args.revision) if args.revision else (ROOT/HTML).read_bytes()
    update=package(original,html)
    if not args.revision:
        _,content=unpack(update)
        assert gzip.decompress(content['app/model.glb.gz'][0])==(ROOT/HTML).with_suffix('.glb').read_bytes()
    # Prove the current package can be recovered from its existing HTML
    # before writing either destination. No copy of the old version is saved.
    assert package(update,PORTABLE.read_bytes())==original
    if args.apply:
        assert args.asar.read_bytes()==original
        args.asar.write_bytes(update)
        assert args.asar.read_bytes()==update
        PORTABLE.write_bytes(html)
        assert PORTABLE.read_bytes()==html
        print('Installed and portable previews matched')
if __name__=='__main__':
    main()
