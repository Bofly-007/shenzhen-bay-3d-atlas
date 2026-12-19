"""Bundle the two sets of viewer/detail-views.cjs renders into one offline HTML."""
import base64
from collections import Counter
import csv
from io import BytesIO
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'dist/detail_area'
REPORT = ROOT / '全景建筑版/精细复核'
VIEWS = [
    ('first','金地威新软件科技园','图一','北区两栋十字楼在画面右侧。拖动分界线，沿中央绿地查看球场、园路及两侧屋面。'),
    ('second','金证科技大楼及周边','图二','画面上方朝东。对照中间林地、左侧大跨屋面和右侧金证科技大楼的圆形采光顶。'),
    ('gemdale','金地威新软件科技园','园区斜视','从侧面比较南北两排办公楼的高低关系、折线楼和运动场。'),
    ('digital','数字技术园与金证科技大楼','数字技术园','从南侧观察屋面设备与相邻建筑的高低关系。'),
    ('canopy','金证科技大楼北侧林地','楼间林地','比较树冠分布、林地空隙和露土。树冠代表植被范围，单株位置仍为估绘。'),
    ('office','科技园办公楼','办公楼','观察楼体转角、屋面与立面分格。'),
    ('street','科技园街道','园区道路','沿路口比较道路边界、建筑轮廓和沿街树冠。'),
    ('highway','滨海大道沿线','滨海大道','查看快速路与周边街区的衔接。'),
    ('block','南山西部街坊','西部街坊','查看密集街坊的外墙、屋面与街巷。'),
    ('roof','华侨城街区','东部屋面','放大观察建筑屋顶、街道与周边空地。'),
    ('stand','B0539　校园田径场','看台','场地中间保留跑道与足球场。看台座席、过道与西侧起伏顶篷按影像估绘。'),
    ('tent','B1048　圆形屋盖','圆顶','对比原平顶和放射状折面。圆顶高度、索网和沿廊分跨均为估绘。'),
    ('fan','B1124　扇形场馆','扇形场馆','北侧扇形屋面与南侧矩形屋面分开建模。'),
    ('atrium','B0893　酒店裙房','张拉顶','西侧白色双峰顶、东南角采光顶与已有高楼。屋顶曲率为示意。'),
    ('arc','B1331　弧形长屋面','弧形长屋面','根据影像中的条带、弧线和南侧圆头估绘，内部用途待核。'),
    ('ring','B0136　圆形南翼','圆形南翼','屋顶运动场、弧形退台与北侧连体厅。'),
    ('court','B1094　临湖建筑','临湖建筑','对照沿湖立面与屋面放射状构件。'),
    ('cocoon','深圳湾体育中心','春茧','以体育场为参照，比较邻近道路和植被。')
]
TILES = [f'{i}_{j}' for j in range(4) for i in range(8)]


def jpeg(raw):
    return 'data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii')


def build():
    source=REPORT/('全域逐项与时相.csv' if (REPORT/'全域逐项与时相.csv').exists() else '全域楼体处理.csv')
    with source.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    counts=Counter(r.get('参考图幅',r.get('图幅')) for r in rows)
    if counts.keys()-set(TILES):
        raise ValueError(f'Unknown tiles {counts.keys()-set(TILES)}')
    records=[]
    for key,title,label,hint in VIEWS+[(k,'','','') for k in TILES]:
        is_tile=key in TILES
        if is_tile:
            i,j=map(int,key.split('_'))
            label='ABCDEFGH'[i]+str(j+1)
            title='图幅 '+label
            hint=f'参考图幅 {key} 对应 {counts[key]:,} 条部件记录。画面边缘与相邻图幅略有重叠。'
        record=dict(key=key,title=title,label=label,hint=hint,tile=is_tile,count=counts[key])
        dims=[]
        for version in ('before','after'):
            raw=(SOURCE/version/(key+'.jpg')).read_bytes()
            with Image.open(BytesIO(raw)) as im:
                if im.format!='JPEG':
                    raise ValueError(key)
                im.load()
                dims.append(im.size)
                if version=='after':
                    if is_tile:
                        w,h=im.size
                        # Preserve north-up axis order, crop only the spare camera margin.
                        dx=w*1068.75/1140
                        dy=h*1082.5/1140
                        im=im.crop(((w-dx)/2,(h-dy)/2,(w+dx)/2,(h+dy)/2))
                    im.thumbnail((172,172))
                    thumb=BytesIO()
                    im.save(thumb,'JPEG',quality=85)
                    record['thumb']=jpeg(thumb.getvalue())
            record[version]=jpeg(raw)
        if dims[0]!=dims[1]:
            raise ValueError(f'{key}: mismatched comparison dimensions {dims}')
        record['ratio']=dims[0][0]/dims[0][1]
        records.append(record)
    data=json.dumps(records,separators=(',',':'),ensure_ascii=False)
    out=REPORT/'全图对照.html'
    out.write_text(PAGE.replace('@PAIRS@',str(len(records))).replace('@TOTAL@',f'{len(rows):,}').replace('@DATA@',data),encoding='utf-8')
    print(out,len(records),'pairs',len(rows),'records',out.stat().st_size,'bytes')


PAGE = r"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>深圳湾 · 全图对照</title>
<style>
*{box-sizing:border-box}
:root{--ink:#162f33;--muted:#57716f;--sea:#00695e;--edge:#cfdbd7;--light:#e4f2ec;--gold:#ffd67a;font:14px/1.55 "Segoe UI","Microsoft YaHei UI","PingFang SC",sans-serif;color:var(--ink);background:#f1f4f1}
body{margin:0}main,.wrap{margin:auto;width:min(96%,1680px)}
button{font:inherit;border:none;border-radius:7px;background:none;color:inherit;cursor:pointer;transition:background-color .13s;touch-action:manipulation}
button:focus-visible,[tabindex]:focus-visible{outline:3px solid #d39000;outline-offset:2px}
button:hover{background:#e6eeeb}button:disabled{cursor:default;opacity:.4}
header{background:#122f32;color:#f6faf7}
header .wrap,.line,nav,.group{display:flex;align-items:center}
header .wrap,.line{justify-content:space-between}
header .wrap{height:66px}
nav{gap:12px}h1,h2,h3,p{margin:0}h1{font-size:18px;letter-spacing:.04em;font-weight:600}
h1 em{font-weight:400;font-style:normal;border-left:1px solid #63817e;padding-left:16px;margin-left:16px}
header .info{display:flex;gap:23px;font-size:13px;color:#cee1de}header b{color:var(--gold);font:600 16px/1.2 Consolas,monospace}
main{display:grid;grid-template-columns:minmax(0,1fr) clamp(340px,25vw,396px);gap:20px;align-items:start;padding:22px 0 28px}
article,aside{min-width:0;background:white;border:1px solid #d6e0dc;border-radius:14px;overflow:hidden;box-shadow:0 3px 10px #142c3005}
article{position:sticky;top:12px}
.head{padding:18px 21px 16px;gap:12px}
h2{font-size:clamp(17px,1.42vw,24px);font-weight:650;line-height:1.3}
.overline{color:var(--sea);font:600 12px/1.3 Consolas,monospace;letter-spacing:.09em;margin-bottom:6px}
.group{gap:4px}
.head .group{flex:none}
.ico{display:inline-flex;justify-content:center;align-items:center;border:1px solid var(--edge);height:35px;min-width:35px;padding:0 8px}
svg{display:block;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
#mat{background:#172f31;position:relative;display:grid;place-items:center;overflow:hidden}
#stage{overflow:hidden;position:relative;touch-action:none;user-select:none;cursor:ew-resize}
#stage.pan{cursor:grab}#stage.pan:active{cursor:grabbing}
#stage img{position:absolute;inset:0;width:100%;height:100%;object-fit:fill;transform-origin:center;pointer-events:none}
#layer{position:absolute;inset:0;overflow:hidden;clip-path:inset(0 50% 0 0)}
#drag{position:absolute;height:100%;top:0;width:40px;left:50%;transform:translateX(-50%);z-index:4;cursor:ew-resize;display:grid;place-items:center}
#drag::before{content:"";position:absolute;inset:0 calc(50% - 1px);width:2px;background:white;box-shadow:0 0 5px #0007}
#drag span{display:grid;place-items:center;position:relative;width:37px;height:37px;background:white;border-radius:100%;box-shadow:0 1px 12px #091f2380}
#drag:focus-visible span{outline:3px solid #eeae33}
#drag[hidden],.tag[hidden]{display:none}
.tag{pointer-events:none;position:absolute;top:14px;left:15px;background:#142c30ea;color:white;border-radius:5px;padding:4px 12px;font-size:13px;font-weight:600}
#newtag{right:15px;left:auto;background:var(--gold);color:#253c37}
.controls{padding:14px 18px;border-bottom:1px solid #e1e8e6;gap:8px;flex-wrap:wrap}
.modes{padding:3px;background:#eaf0ed;border-radius:9px}
.modes button{padding:6px 14px;font-weight:500;white-space:nowrap}
.modes button[aria-pressed=true]{background:var(--sea);color:white}
#ratio{font:600 14px Consolas,monospace;width:65px;height:35px}
.caption{padding:16px 20px;min-height:91px;color:#405958}
.how{color:var(--muted);font-size:12px;margin-top:7px}
aside{padding:18px}
h3{font-size:15px;line-height:1.5;font-weight:650}
.sub{color:var(--muted);font-size:12px}
#priority{display:grid;gap:8px;margin-top:10px}
#priority button{display:flex;align-items:center;gap:11px;text-align:left;padding:5px;border:1px solid #dae3df;font-weight:600}
#priority button img{width:86px;height:45px;object-fit:cover;border-radius:4px}
#priority small{display:block;font-size:11px;color:var(--muted);font-weight:500}
#priority button[aria-pressed=true],#details button[aria-pressed=true]{border-color:var(--sea);background:var(--light);color:var(--sea)}
section+section{border-top:1px solid #dce5e1;margin-top:16px;padding-top:15px}
#grid{display:grid;grid-template-columns:repeat(8,1fr);border-radius:6px;overflow:hidden;margin:10px 0 6px;background:#152b2c;gap:1px}
#grid button{position:relative;isolation:isolate;aspect-ratio:1;overflow:hidden;border-radius:0;font:600 12px Consolas,monospace;background:#143934;color:white;padding:0;text-shadow:0 1px 3px #000}
#grid img{opacity:.54;width:100%;height:100%;position:absolute;inset:0;z-index:-1}#grid button:hover img{opacity:.27}
#grid button[aria-pressed=true],#grid button:focus-visible{box-shadow:inset 0 0 0 3px var(--gold);color:var(--gold);background:#06211e}
#grid button[aria-pressed=true] img{opacity:.23}
#details{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}
#details button{border:1px solid #d9e2df;font-size:13px;padding:7px 0}
.boundary{font-size:12px;color:var(--muted);line-height:1.75}
.boundary strong{color:#355451}
body.large{overflow:hidden}
.large article{position:fixed;inset:0;border-radius:0;border:0;z-index:5;display:grid;grid-template-rows:auto minmax(0,1fr) auto}
.large .caption{display:none}
@media(max-width:1030px){main{display:block}.wrap,main{width:min(96%,920px)}article{position:relative;top:auto}aside{margin-top:14px;display:grid;grid-template-columns:1fr 1fr;gap:20px}section+section{border:none;margin:0;padding:0}.head{padding:12px 14px}}
@media(max-width:690px){.wrap,main{width:96%}header .wrap{height:54px}h1{font-size:16px}h1 em{padding-left:9px;margin-left:9px}.info span:last-child{display:none}header .info{font-size:11px}header b{font-size:13px}main{padding-top:10px}aside{display:block;padding:14px}section+section{margin-top:15px;padding-top:14px;border-top:1px solid #e2e7e3}.head{padding:13px 12px;gap:6px}.controls{padding:9px 10px;gap:6px}.modes button{padding:7px 8px;font-size:13px}.group{gap:2px}.ico{min-width:32px;height:32px;padding:0 6px}#ratio{width:47px;font-size:12px}.caption{padding:12px 14px;font-size:13px}.how{font-size:11px}.tag{font-size:11px;top:8px;left:8px;padding:3px 8px}#newtag{right:8px;left:auto}.large .head{padding:7px 10px}.large .overline{display:none}#expand{margin-left:1px}}
@media(max-height:500px){.large .head{padding:5px 12px}.large .overline{display:none}.large .controls{padding:6px 14px}}
</style></head><body>
<header><div class="wrap">
<nav><svg viewBox="0 0 32 34" width="29" height="32" stroke="none" fill="none" aria-hidden="true"><path fill="#ffd67a" stroke="none" d="M1 32V20H6V32ZM9 32V9H14V32ZM17 32V1H22V32ZM25 32V14H30V32Z"/></svg>
<h1>深圳湾<em>全图对照</em></h1></nav>
<div class="info"><span><b>@PAIRS@</b> 组同机位对照</span><span><b>@TOTAL@</b> 条部件记录</span></div>
</div></header>
<main>
<article>
<div class="line head">
<div aria-live="polite"><div class="overline" id="overline"></div><h2 id="title"></h2></div>
<div class="group">
<button class="ico" id="prev" aria-label="上一组" title="上一组"><svg width="18" height="18" viewBox="0 0 24 24"><path d="M15 5 8 12l7 7"/></svg></button>
<button class="ico" id="next" aria-label="下一组" title="下一组"><svg width="18" height="18" viewBox="0 0 24 24"><path d="m9 5 7 7-7 7"/></svg></button>
<button class="ico" id="expand" title="放大查看" aria-label="放大查看"><svg width="18" height="18" viewBox="0 0 24 24"><path id="expicon"/></svg></button>
</div></div>
<div id="mat">
<div id="stage">
<img id="newpic" alt="修改后"><div id="layer"><img id="oldpic" alt="修改前"></div>
<span id="oldtag" class="tag">改前</span><span id="newtag" class="tag">改后</span>
<div id="drag" role="slider" aria-label="改前画面占比" aria-valuemin="2" aria-valuemax="98" aria-valuenow="50" tabindex="0">
<span><svg width="25" height="25" viewBox="0 0 26 26"><path d="m9 8-5 5 5 5M17 8l5 5-5 5"/></svg></span></div>
</div></div>
<div class="line controls">
<div class="group modes"><button data-mode="old">改前</button><button data-mode="split">拖动对照</button><button data-mode="new">改后</button></div>
<div class="group">
<button id="minus" class="ico" aria-label="缩小" title="缩小"><svg width="18" height="18" viewBox="0 0 24 24"><path d="M5 12h14"/></svg></button>
<button id="ratio" aria-label="重置缩放" title="重置缩放">100%</button>
<button id="plus" class="ico" aria-label="放大" title="放大"><svg width="18" height="18" viewBox="0 0 24 24"><path d="M5 12h14M12 5v14"/></svg></button>
</div></div>
<div class="caption"><p id="hint"></p><p class="how">双击画面放大，拖动画面平移。点击百分比可复位。</p></div>
</article>
<aside>
<section><div class="line"><h3>截图对应区域</h3><span class="sub">同角度俯视</span></div><div id="priority"></div></section>
<section><div class="line"><h3>全图选区</h3><span class="sub">北 ↑　西在左侧</span></div>
<div id="grid" aria-label="八列四行图幅"></div>
<div class="sub" id="status">数字为各格的部件记录数。点击任一格查看。</div></section>
<section><h3>更多视角</h3><div id="details"></div></section>
<section class="boundary"><strong>模型与资料范围</strong><p>两侧均为模型渲染。图幅按清单的“参考图幅”统计，同一栋楼可含多个部件。缺少竣工图的高度、立面、屋面设备和植被细节仍为估绘，规划楼栋不代表已经建成。</p></section>
</aside>
</main>
<script type="application/json" id="views">@DATA@</script>
<script>
const records=JSON.parse(document.getElementById('views').textContent);
const $=id=>document.getElementById(id);
const stage=$('stage'),mat=$('mat'),drag=$('drag'),buttons=[],modes=[...document.querySelectorAll('[data-mode]')];
const clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
const baseMessage=$('status').textContent;
let selected=0, mode='split', split=50, z=1, x=0,y=0, full=false;
const down=new Map();
let action='';
records.forEach((r,i)=>{
 const b=document.createElement('button');
 b.type='button';b.dataset.key=r.key;
 if(r.tile||i<2){
   const im=new Image(); im.alt=''; im.src=r.thumb;b.append(im);
 }
 if(r.tile){
   const t=r.title+' · '+r.count+' 条记录';
   b.append(String(r.count));b.title=t;b.setAttribute('aria-label',t);
   b.onmouseenter=b.onfocus=()=>{$('status').textContent=t};
   b.onmouseleave=b.onblur=restoreStatus;
   $('grid').append(b);
 }else if(i<2){
   const name=document.createElement('div'),label=document.createElement('small');
   label.textContent=r.label;name.append(label,r.title);b.append(name);$('priority').append(b);
 }else{
   b.title=r.title;b.textContent=r.label;$('details').append(b);
 }
 b.onclick=()=>{show(i);if(innerWidth<=1030)document.querySelector('article').scrollIntoView({block:'start'})};
 buttons.push(b);
});
function restoreStatus(){
 const r=records[selected];
 $('status').textContent=r.tile?r.title+' · '+r.count+' 条记录':baseMessage;
}
function show(i){
 selected=(i+records.length)%records.length;
 const r=records[selected];
 $('overline').textContent=String(selected+1).padStart(2,'0')+' / '+records.length+'　'+(r.tile?'全图选区':r.label);
 $('title').textContent=r.title;
 $('hint').textContent=r.hint;
 $('newpic').src=r.after;$('oldpic').src=r.before;
 $('newpic').alt=r.title+'修改后';$('oldpic').alt=r.title+'修改前';
 buttons.forEach((b,n)=>b.setAttribute('aria-pressed',String(n===selected)));
 z=1;x=y=0;split=50;
 restoreStatus();layout();display();
}
function layout(){
 const w=mat.clientWidth,h=full?mat.clientHeight:Math.max(300,innerHeight-286);
 const size=Math.min(w,h*records[selected].ratio);
 stage.style.width=size+'px';stage.style.height=size/records[selected].ratio+'px';
 transform();
}
function display(){
 const pct=mode==='split'?split:mode==='old'?100:0;
 $('layer').style.clipPath='inset(0 '+(100-pct)+'% 0 0)';
 drag.hidden=mode!=='split';drag.style.left=split+'%';drag.setAttribute('aria-valuenow',Math.round(split));
 $('oldtag').hidden=pct<10;$('newtag').hidden=pct>90;
 modes.forEach(b=>b.setAttribute('aria-pressed',String(mode===b.dataset.mode)));
}
function transform(){
 const mx=stage.clientWidth*(z-1)/2,my=stage.clientHeight*(z-1)/2;
 x=clamp(x,-mx,mx);y=clamp(y,-my,my);
 $('newpic').style.transform=$('oldpic').style.transform='translate('+x+'px,'+y+'px) scale('+z+')';
 stage.classList.toggle('pan',z>1);
 $('minus').disabled=z===1;$('plus').disabled=z===5;
 $('ratio').textContent=Math.round(z*100)+'%';
}
function zoom(next,a,b){
 const rect=stage.getBoundingClientRect();
 const u=a===undefined?0:a-rect.x-rect.width/2,v=b===undefined?0:b-rect.y-rect.height/2;
 const old=z;z=clamp(next,1,5);x=u+(x-u)*z/old;y=v+(y-v)*z/old;transform();
}
function at(clientX){
 const box=stage.getBoundingClientRect();
 split=clamp((clientX-box.left)*100/box.width,2,98);display();
}
function gap(){
 const [a,b]=down.values();
 return Math.max(1,Math.hypot(a.x-b.x,a.y-b.y));
}
stage.onpointerdown=e=>{
 if(e.button!==0)return;
 stage.setPointerCapture(e.pointerId);
 down.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(down.size===1){
  action=mode==='split'&&(z===1||drag.contains(e.target))?'slider':'pan';
  if(action==='slider')at(e.clientX);
 }else action='pinch';
};
stage.onpointermove=e=>{
 const prev=down.get(e.pointerId);if(!prev)return;
 const d=down.size===2?gap():0;
 down.set(e.pointerId,{x:e.clientX,y:e.clientY});
 if(d){
   const [a,b]=down.values();zoom(z*gap()/d,(a.x+b.x)/2,(a.y+b.y)/2);return;
 }
 if(action==='slider')at(e.clientX);
 if(action==='pan'){x+=e.clientX-prev.x;y+=e.clientY-prev.y;transform()}
};
stage.onpointerup=stage.onpointercancel=stage.onlostpointercapture=e=>{down.delete(e.pointerId);if(action==='pinch')action='pan'};
stage.addEventListener('wheel',e=>{e.preventDefault();zoom(z*Math.exp(-e.deltaY*.0016),e.clientX,e.clientY)},{passive:false});
stage.ondblclick=e=>zoom(z===1?2.4:1,e.clientX,e.clientY);
drag.onkeydown=e=>{
 if(e.key==='Home'||e.key==='End')split=e.key==='Home'?2:98;
 else if(e.key==='ArrowLeft'||e.key==='ArrowRight')split=clamp(split+(e.key==='ArrowLeft'?-3:3),2,98);
 else return;
 e.preventDefault();e.stopPropagation();display();
};
function expand(value){
 full=value;
 document.body.classList.toggle('large',full);
 document.querySelector('aside').inert=full;
 $('expand').title=full?'退出大图':'放大查看';
 $('expand').setAttribute('aria-label',$('expand').title);
 $('expicon').setAttribute('d',full?'M3 9h6V3M15 3v6h6M3 15h6v6M15 21v-6h6':'M3 9V3h6M15 3h6v6M3 15v6h6M15 21h6v-6');
 layout();
}
$('prev').onclick=()=>show(selected-1);$('next').onclick=()=>show(selected+1);
$('minus').onclick=()=>zoom(z/1.45);$('plus').onclick=()=>zoom(z*1.45);$('ratio').onclick=()=>zoom(1);
$('expand').onclick=()=>expand(!full);
modes.forEach(b=>b.onclick=()=>{mode=b.dataset.mode;display()});
document.onkeydown=e=>{
 if(e.altKey||e.ctrlKey||e.metaKey)return;
 if(e.key==='Escape'&&full)expand(false);
 if(e.key==='ArrowLeft')show(selected-1);
 if(e.key==='ArrowRight')show(selected+1);
};
window.addEventListener('resize',layout);
expand(false);show(0);
</script></body></html>"""

if __name__ == '__main__':
    build()
