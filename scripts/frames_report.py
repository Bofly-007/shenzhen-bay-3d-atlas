"""Same camera, same atlas lights. Both sets are exported by viewer/frames-views.cjs."""
from build_frames import BASE,DEST,WORK,REPORT,TABLES,MODEL,ROOT
import json,csv,hashlib,gzip,base64,re,shutil
from PIL import Image,ImageDraw,ImageFont
def pictures():
    labels={'ali':'阿里中心 · 交错悬挑和连廊','kapok':'木棉花酒店 · 菱形外框','lenovo':'联想后海中心 · 塔冠与侧翼','bay':'深圳湾一号 · 塔群和庭院','central':'中国海外大厦与后海总部区','north':'航天科技广场与周边塔楼','base':'软件产业基地与滨海大道','campus':'深大沧海校区','research':'产学研街坊','mall':'海岸城与保利文化广场','hotel':'后海 M80 与抖音第二总部','houhai':'后海片区全景','towers':'华润深圳湾悦府周边','south':'深圳湾一号与南侧街区'}
    for i,keys in enumerate([['ali','kapok','lenovo'],['base','campus','research','mall'],['central','north','hotel','bay'],['houhai','towers','south']],1):
        w=890;h=459
        im=Image.new('RGB',(2*w+66,(h+68)*len(keys)+105),'#14272e')
        d=ImageDraw.Draw(im)
        for j,t in enumerate(['重建前','重建后']):
            d.text((24+j*(w+18),16),t,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',33),fill=['#e1e6e5','#75ded5'][j])
        for j,k in enumerate(keys):
            y=80+(h+68)*j
            d.text((24,y),labels[k],font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',26),fill='white')
            for a,s in enumerate(['before','after']):
                img=Image.open(WORK/s/(k+'.jpg')).resize((w,h),Image.Resampling.LANCZOS)
                im.paste(img,(24+(w+18)*a,y+44))
        im.save(REPORT/f'同机位对比-{i}.jpg',quality=96,subsampling=0)
def audit():
    sweep={r[0]:r for r in json.loads((WORK/'test/sweep.json').read_bytes())}
    check=json.loads((WORK/'test/checks.json').read_bytes())
    assert not check['sweep']['invalid'] and len(sweep)==5663
    with (REPORT/'合并成品逐项核对.csv').open(encoding='utf-8-sig') as f:head,*a=csv.reader(f)
    issues=[]
    for r in a:
        k=r[0];v=sweep[k]
        assert v[1] and v[2]==k and v[3]>0
        notes=[]
        if not r[2]:notes.append('缺少可靠名称')
        if float(r[7])==5:notes.append('沿用5米标高')
        if abs(float(r[7])-float(r[9]))>1:notes.append('所在组最高点与清单标高相差超过1米')
        if int(r[10])!=v[3]:
            assert k in ('B2903','B2904','B2710')
            notes.append('百度塔楼相接部件联选')
        if notes:issues.append(['、'.join(notes),*r])
    with (REPORT/'待核与联选说明.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(['复核项',*head]);w.writerows(issues)
    check['groups']=len(a)
    check['missing_names']=sum(not r[2] for r in a)
    check['five_metres']=sum(float(r[7])==5 for r in a)
    check['hash']=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest()
    html=MODEL.replace('.glb','.html')
    embedded=re.search(rb'<script id="model-data"[^>]*>([^<]+)',(DEST/html).read_bytes())
    assert hashlib.sha256(gzip.decompress(base64.b64decode(embedded[1]))).hexdigest()==check['hash']
    (REPORT/'离线成品检查.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf8')
    print(check)
if __name__=='__main__':pictures();audit()
