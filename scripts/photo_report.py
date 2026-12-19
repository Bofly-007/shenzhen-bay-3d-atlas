from build_photo import BASE,DEST,WORK,REPORT,MODEL,TABLES,ROOT
from pathlib import Path
from collections import Counter
from PIL import Image,ImageDraw,ImageFont
import csv,json,re,hashlib,gzip,base64
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]
def pictures():
    titles={'green':'滨海大道隧道上盖 · 草地接缝与园路','roads':'滨海大道与沙河西路 · 主辅路和匝道','viaduct':'大沙河口 · 桥面分层和接坡','top':'沿河方向 · 立交与绿岛',
            'bay':'深圳湾一号 · 南北两地块','street':'深圳湾一号 · 东侧退台与斜顶玻璃厅','crown':'深圳湾一号 · 主塔冠部','garden':'深圳湾一号 · 南院及步廊',
            'mall':'中洲、天利、海岸城和保利片区','tower':'创投大厦 · 顶部斜撑与屋顶围护','ali':'阿里中心 · 四塔与连接段',
            'base':'软件产业基地','campus':'深圳大学沧海校区','north':'鹏润达广场和航天科技广场','center':'后海中心街坊'}
    for name,keys in [('立交与绿带',['green','roads','top','viaduct']),('深圳湾一号',['bay','street','garden','crown']),('商圈与总部',['tower','mall','ali']),('其他片区',['base','campus','north','center'])]:
        w=960;h=495
        im=Image.new('RGB',(w*2+60,len(keys)*(h+62)+98),'#f5f5f0')
        d=ImageDraw.Draw(im)
        font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',31)
        for i,l in enumerate(['修订前','修订后']):d.text((20+(w+20)*i,13),l,['#434c50','#076962'][i],font)
        for j,k in enumerate(keys):
            y=70+(h+62)*j
            d.text((20,y),titles[k],'#233b44',ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25))
            for i,tag in enumerate(['before','after']):
                a=Image.open(WORK/tag/(k+'.jpg')).resize((w,h),Image.Resampling.LANCZOS)
                im.paste(a,(20+i*(w+20),y+43))
        im.save(REPORT/(name+'同机位.jpg'),quality=95,subsampling=0)
def report():
    prior=REPORT.parent/'五图重建'
    groups={r[0]:r for r in read(prior/'合并成品逐项核对.csv')}
    revised={r[0]:r for r in read(REPORT/'合并成品逐项核对.csv')}
    audit={}
    for p in (list(REPORT.glob('*.csv'))+[prior/'图一M80逐栋核对.csv']):
        if p.name.startswith(('全部','合并','待核')):continue
        for r in read(p):
            k=r[0]
            if p.name.startswith('深圳湾'):grade='竣工影像与航片';notes=r[5:7];src=r[7]
            elif p.name.startswith('商圈'):grade=r[2];notes=r[3:5];src=' | '.join(r[5:7])
            elif p.name.startswith(('校园','北段')):grade=r[2];notes=r[3:5];src=r[5]
            elif p.name.startswith(('软件','南段')):grade=r[2];notes=r[4:5];src=r[5]
            elif p.name.startswith('中段'):grade=r[3];notes=r[4:5];src=' | '.join(r[5:7])
            elif p.name.startswith('图一M80'):grade='方案及底图';notes=r[4:5];src=r[7]
            else:continue
            assert k in groups and k not in audit,k
            state='未核清' if grade in ('待核','未核清，保留','保留原估绘') else ('规划及底图' if grade=='方案及底图' else '有图像参照')
            action='按图修正' if k in revised and k!='B2771' else '保留'
            assert state!='未核清' or action=='保留'
            audit[k]=[k,r[1] or groups[k][2],p.stem,state,grade,action,*groups[k][4:6],' '.join(notes),src]
    assert set(audit)==set(groups)
    print(Counter((r[3],r[5]) for r in audit.values()))
    for name,rows in [('全部339项影像核对',audit.values()),('待核实景', [r for r in audit.values() if r[3]=='未核清'])]:
        with (REPORT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as fp:
            w=csv.writer(fp);w.writerow(['编号','原名或方位','分区依据表','核对情况','资料范围或原结论','本次几何','东m','北m','说明和限制','原始资料或前版依据']);w.writerows(sorted(rows,key=lambda r:(r[2],r[0])))
    data=json.loads((WORK/'test/checks.json').read_bytes())
    sweep={r[0]:r for r in json.loads((WORK/'test/sweep.json').read_bytes())}
    assert len(sweep)==5663 and not data['sweep']['invalid']
    for k in groups:assert sweep[k][1] and sweep[k][2]==k and sweep[k][3]>0,k
    html=MODEL.replace('.glb','.html')
    body=re.search(rb'<script id="model-data"[^>]*>([^<]+)',(DEST/html).read_bytes())
    sha=hashlib.sha256((DEST/MODEL).read_bytes()).hexdigest()
    assert sha==hashlib.sha256(gzip.decompress(base64.b64decode(body[1]))).hexdigest()
    data.update(sha256=sha,scope=len(groups),revised_geometry=sum(r[5]=='按图修正' for r in audit.values()),unresolved=sum(r[3]=='未核清' for r in audit.values()))
    (REPORT/'成品验证.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':report();pictures()
