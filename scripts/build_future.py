"""Compose an offline future scene from a separate 2.0.3 source directory."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess

import shapely as sp

from atlas2_audit import ROOT, MODEL, shape
from build_atlas2 import TABLES, verify
from build_directory_atlas import read_glb, write_glb
import future_buildings
import future_plans
import future_ground

REPORT = ROOT/'全景建筑版/未来全景复核'
DEST = ROOT/'dist/future/edition'


def check_parcels(e):
    # The circles are open-space candidates, not cadastral boundaries.
    rows = {r[0]:r for r in e['cityIndex'] if r[11] != '仅底图参照'}
    polygons = {k:shape(e['footprints'][k]) for k in rows}
    keys, values = list(polygons), list(polygons.values())
    tree = sp.STRtree(values)
    with (REPORT/'开放空间复核.csv').open('w', encoding='utf-8-sig',newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(['候选编号','东m','北m','检查半径m','原地表判读','既有证据','相交模型编号','范围内建筑投影占比%','复核口径'])
        for site in e['openParcels']:
            circle = sp.Point(site['e'],site['n']).buffer(site['r'])
            nearby = tree.query(circle, predicate='intersects')
            ids = sorted(keys[k] for k in nearby)
            percent = sp.union_all([values[k] for k in nearby]).intersection(circle).area/circle.area*100
            writer.writerow([site['id'],site['e'],site['n'],site['r'],site['cover'],site.get('review',''),
                             ' '.join(ids),round(percent,2),
                             '按现有依据与现版模型对照' if site.get('review') else '仅检查覆盖，永久用途待核'])


def assemble(source, output, reuse):
    if not reuse:
        assert source.resolve()!=output.resolve()
        future_buildings.build(source,future_buildings.WORK)
    output.mkdir(exist_ok=True,parents=True)
    REPORT.mkdir(exist_ok=True,parents=True)
    for name in TABLES:
        shutil.copyfile(future_buildings.WORK/name,output/name)
    doc,blob=future_plans.apply(*read_glb(future_buildings.WORK/MODEL))
    future_plans.update_tables(doc,output)
    doc,blob=future_ground.apply(doc,blob)
    check_parcels(doc['extras'])
    write_glb(output/MODEL,doc,blob)
    del doc,blob
    model=read_glb(output/MODEL)
    verify(*model,output)
    e=model[0]['extras']
    assert set(e['metrics'])==set(e['footprints'])==set(r[0] for r in e['cityIndex'])
    assert not any('Illustrative offices' in m['name'] for m in model[0]['meshes'])
    print('Verified merged model',sha256((output/MODEL).read_bytes()).hexdigest(),flush=True)
    del model
    future_buildings.audit(output)
    subprocess.run(['node',str(ROOT/'viewer/build-directory-atlas.cjs'),str(output)],check=True,cwd=ROOT)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,help='2.0.3 directory containing model and both CSVs')
    parser.add_argument('--output',type=Path,default=DEST)
    parser.add_argument('--reuse-buildings',action='store_true')
    args=parser.parse_args()
    if not args.input and not args.reuse_buildings:
        parser.error('Supply --input or --reuse-buildings')
    assemble(args.input,args.output,args.reuse_buildings)
