"""Merge the photographed tower details and the approach repairs into the offline atlas."""
import csv
import hashlib
import json
import shutil
import subprocess

import numpy as np

import landmarks
import lenovo_revision
import waist_revision
import photo_roads
from scene import Scene
from atlas2_audit import ROOT, MODEL, meshes
from build_atlas2 import TABLES, verify
from build_directory_atlas import combine, read_glb, write_glb

BASE = ROOT/'dist/photo/edition'
WORK = ROOT/'dist/podium'
DEST = WORK/'edition'


def update_notes(e):
    notes = {
        'B2922':'对照实拍重做八跨四段折肋、折面幕墙和入口。肋宽、折点标高、入口位置及尺寸估绘。',
        'B2908':'西面白色折线外框与连续银灰竖梃，146 米处转折。侧背面和尺寸估绘。',
        'B2881':'对照联想双塔西面及入口实景，统一分格、银灰竖梃及外框。侧背面及间距估绘。',
    }
    for k in set(lenovo_revision.KEYS)-notes.keys():
        notes[k] = e['metrics'][k][-1].split('。')[0]+'。竖梃与主楼协调，未见侧面和具体间距估绘。'
    for k, note in notes.items():
        e['metrics'][k][-1] = note
    shutil.copyfile(BASE/TABLES[0], DEST/TABLES[0])
    with (BASE/TABLES[1]).open(encoding='utf-8-sig', newline='') as src, (DEST/TABLES[1]).open(
            'w', encoding='utf-8-sig', newline='') as out:
        writer = csv.writer(out)
        for row in csv.reader(src):
            if row[0] in notes:
                row[-1] = notes[row[0]]
            writer.writerow(row)


def upper(doc, blob):
    # Check actual triangles in the office shaft, lantern and crown.
    result = {}
    for path, v, ix in meshes(doc, blob):
        if not path.startswith(landmarks.TOWER):
            continue
        faces = v[ix]
        retained = faces[faces[:,:,1].min(1)>=42]
        if len(retained):
            result.setdefault(path, []).append(hashlib.sha256(retained.tobytes()).hexdigest())
    assert len(result)>=6
    return result


def merge():
    doc, raw = read_glb(BASE/MODEL)
    b = bytearray(raw)
    del raw
    original = upper(doc,b)
    e = doc['extras']
    old = [doc['nodes'][n]['name'] for n in next(n for n in doc['nodes']
           if n['name']=='Landmarks')['children']]
    s = Scene()
    landmarks.tower(s)
    crt = WORK/'tower.glb'
    stats = s.save(crt)
    assert upper(*read_glb(crt)) == original
    r = e['photoRoads']
    if 'palette' not in r:
        r['palette'] = photo_roads.sync_palette(doc)
    if 'seams' not in r:
        r['seams'] = photo_roads.repair_seams(doc, b)
    r['verified'] = photo_roads.inspect(doc,b)
    e['facadeReview'] = {
        'chinaResources': dict(stats, upperChecked=True, references=[76210,77074,77079,77080,77082]),
        'lenovo': lenovo_revision.apply(doc,b),
        'capital': waist_revision.apply(doc,b)
    }
    update_notes(e)
    out, data = combine((doc,b),read_glb(crt),{},replace_paths={landmarks.TOWER.rstrip('/')})
    # Preserve the landmark order used by the existing lighting presets.
    parent = next(n for n in out['nodes'] if n['name']=='Landmarks')
    parent['children'].sort(key=lambda i:old.index(out['nodes'][i]['name']))
    assert old == [out['nodes'][i]['name'] for i in parent['children']]
    assert out['extras']['cityIndex'] == e['cityIndex']
    assert out['extras']['footprints'] == e['footprints']
    return out, data, original


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    doc, b, original = merge()
    write_glb(DEST/MODEL,doc,b)
    del doc, b
    doc, b = read_glb(DEST/MODEL)
    verify(doc,b,DEST)
    assert upper(doc,b)==original
    e = doc['extras']
    assert e['photoRoads']['verified']==photo_roads.inspect(doc,b)
    groups = (landmarks.TOWER, waist_revision.GROUP, photo_roads.PREFIX,
              *(e['revisionProjects'][k]+'/' for k in lenovo_revision.KEYS))
    counts = {g:0 for g in groups}
    for path,v,ix in meshes(doc,b):
        if path.startswith(groups):
            tri = v[ix].astype(float)
            assert np.all(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1.e-8),path
            counts[next(g for g in groups if path.startswith(g))] += len(ix)
    assert all(counts.values())
    out = dict(sha256=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest(),
               triangles=counts, buildings=e['facadeReview'], road=e['photoRoads'])
    (WORK/'result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print(counts,out['sha256'],flush=True)
    subprocess.run(['node','viewer/build-directory-atlas.cjs',str(DEST)],cwd=ROOT,check=True)


if __name__=='__main__':
    build()
