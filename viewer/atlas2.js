/* Controls for the delivered orthographic atlas, shared by file and app builds. */
function installAtlas2({scene,model,camera,renderer,sun,fill,box,vector,define,go,dirty,extra,api,focus,solo}) {
  const $=id=>document.getElementById(id);
  const trigger=$('reviewToggle'),panel=$('parcelReview'),marker=$('parcelLocation');
  if(!extra.openParcels){trigger.hidden=true;trigger.style.display='none';return {draw(){}}}
  const rows=extra.openParcels, choices=$('parcelChoice'),category=$('parcelCategory');
  const count=$('parcelCount'),snippet=$('parcelFact'),badge=$('stageBadge');
  const materials=new Map(),groups=[];
  const hemi=scene.children.find(obj=>obj.isHemisphereLight);
  const sunlight=sun.color.clone(),sky=scene.background.clone(),fillColor=fill.color.clone();
  const defaults=[sun.intensity,fill.intensity,hemi?.intensity,scene.environmentIntensity];
  let stage=2,location=null,options=[],selected='',theme=0;
  model.traverse(node=>{
    if(node.userData.atlasStage)groups.push(node);
    if(!node.isMesh)return;
    for(const mat of [node.material].flat()){
      if(!mat.emissive||materials.has(mat))continue;
      if(/window|glass|glaz|lobby|lantern|illumin|lamp|light strip|curtain/i.test(mat.name))
        materials.set(mat,[mat.emissive.clone(),mat.emissiveIntensity]);
    }
  });
  const stageTitle=['底图参照','含在建','含方案'];
  const stageNote=['保留基础街区和未分期建筑，未逐栋确认竣工。','施工项目按设计体量显示，实际进度待核。','含规划、推演和暂停项目，建筑按方案表达。'];
  function setStage(value,reset=true){
    if(reset){
      solo(false);
      $('metricPanel').hidden=true;
    }
    stage=Number(value);
    for(const node of groups)node.visible=node.userData.atlasStage<=stage;
    badge.textContent=stageTitle[stage];
    $('stageNote').textContent=stageNote[stage];
    panel.querySelectorAll('[data-stage]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.stage===stage)));
    renderer.shadowMap.needsUpdate=true;
    dirty();
  }
  function reveal(node){
    let need=stage;
    for(let p=node;p;p=p.parent)need=Math.max(need,p.userData.atlasStage||0);
    if(need!==stage)setStage(need,false);
  }
  function light(value){
    theme=Number(value);
    const dusk=theme===1,night=theme===2;
    scene.background.copy(sky);
    sun.color.copy(sunlight);fill.color.copy(fillColor);
    if(dusk||night){
      scene.background.set(night?'#1b3044':'#f5dfc5');
      sun.color.set(night?'#9ebcfe':'#ffbb78');
      fill.color.set(night?'#6f98c8':'#e0eafa');
    }
    const info=night?[.27,.15,.20,.075]:dusk?[1.47,.34,.78,.17]:defaults;
    sun.intensity=info[0];fill.intensity=info[1];if(hemi)hemi.intensity=info[2];scene.environmentIntensity=info[3];
    sun.userData.atlasTime=theme;
    let index=0;
    for(const [m,[color,power]] of materials){
      m.emissive.copy(color);m.emissiveIntensity=power;
      if(theme){
        m.emissive.set(index%4===1?'#8dd4eb':'#ffd38a');
        m.emissiveIntensity=(night?.26:.055)*[1,.65,.09,.4,.13][index++%5];
      }
    }
    panel.querySelectorAll('[data-light]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.light===theme)));
    document.body.dataset.time=['day','dusk','night'][theme];
    renderer.shadowMap.needsUpdate=true;
    dirty();
  }
  function open(state){
    panel.hidden=!state;
    trigger.setAttribute('aria-expanded',String(state));
    document.body.classList.toggle('review-open',state);
    if(state){
      for(const id of ['about','lookupBox','layers']){
        const el=$(id);
        if(el&&!el.hidden){
          const button=document.querySelector('[aria-controls="'+id+'"][aria-expanded="true"]');
          button?.click();
        }
      }
    }
    dirty();
  }
  const sites=[
    ['culturePark','深圳湾文化广场 · 全景',-578,-467,180,43,'北馆高耸，南馆低展，中央草坡和浅水池朝人才公园展开。建筑高度与景观细节为估绘。',1,3.7,.23],
    ['cultureNorth','文化广场 · 北馆',-580,-396,54,43,'北馆东侧横窗与上部弧形天窗。南侧小馆向主馆抬升，曲率与开口尺度按实拍估绘。',1,.39,.19],
    ['cultureSouth','文化广场 · 南馆屋顶',-625,-522,45,30,'沿折返步道经台阶到观景亭。三道弧形采光缝、栏杆与亭顶开口按实拍估绘。',-.58,.72,-1],
    ['culturePool','文化广场 · 草坡与浅水池',-541,-494,72,25,'池岸、环形庭院、草坡与林带参考建成航片。水深与地下空间未测绘。',1,.92,.24],
    ['curve','文化广场 · 滨水弯道',-577,-614,113,14,'按航片调整下穿口、侧墙、慢行道与草坡退界，入口构件高度估绘。',-.23,2.9,.9],
    ['excellence','卓越后海金融中心 · 弧形斜面',-806,298,52,210,'外伸幕墙与主塔连续，弧形转折与立面细部参考实拍估绘。',.48,.21,1],
    ['lexinTower','乐信大厦 · 主楼',-724,-18,42,150,'东北角的折带跨越东、北两面。切换上方分类到「乐信大厦四面」可逐面看。',1.14,.11,-1],
    ['atrium','中金大厦 · 倒三角中庭',-615,128,47,150,'银色倒三角跨过两面圆角玻璃，斜撑置于幕墙内。中庭尺度按实拍估绘。',1,.18,-.57],
    ['backcourt','联想后海中心 · 东南街坊',-952,-91,113,59,'参照航片分区，受楼影遮挡的退台、庭院和屋面细部为估绘。',.26,2.8,-1],
    ['lenovo','联想后海中心 · 两塔',-1030,8,95,202,'按近景重做银色立柱和玻璃分格。反射色随视角和光照变化。',-.24,.33,1],
    ['skywalk','文化广场 · 万象城步桥',-539,-279,69,17,'桥头接入公园步道。桥面坡度、护栏和桥墩位置为估绘。',1,1.28,.02],
    ['lexin','乐信大厦 · 北侧街坊',-676,53,111,80,'四栋低层楼按方位暂称。中金大厦依写字楼点位暂定，约 150 米为估算。施工场地按影像时点展示。',1,3.1,.06],
    ['poly','深圳保利剧院 · 商业街区',-1415,92,213,37,'剧院曲面和商场屋顶参照航片，立面分格、连廊和架空段为估绘。',.24,1.56,1],
    ['sunshine','阳光金融大厦 · 街坊',-735,379,174,117,'庭院与慢行通道为估绘。临建依影像时点展示，当前进度未核实。',1,2.6,.16],
    ['avenue','A8 音乐大厦 · 滨海大道',-1143,595,197,32,'中央道路衔接、顶盖及跨路步桥参照航片，未复原地下段。',1,3.7,.11],
    ['bayhomes','滨海之窗 · 3 至 6 栋',-1615,501,116,78,'分翼住宅的阳台和机房按航片估绘。',-.38,.87,1],
    ['retail','深圳湾万象城 · 商业街区',-509,-91,174,47,'屋顶平台、绿化与商场入口细节为估绘。',-.87,2,.18],
    ['skinline','恒裕与联想后海中心',-1059,-152,219,311,'塔楼轮廓及高度沿用项目清单，外墙分格与机电顶为估绘。',.92,.63,.46],
    ['ecocity','深圳湾科技生态园 · 楼群',205,1488,258,170,'办公楼顶框和设备分区参照航片估绘。',.38,.98,1],
    ['antiya','安缇雅苑 · 平台与中庭',2088,1246,72,108,'总平面图近似落位，四个单元、平台和入口大堂按许可方案展示。',-.57,1.62,-1],
    ['court','深圳湾 1 号 · 南庭院',-833,-1158,46,15,'T07 与 T08 之间保留水景和分层种植，水池边线及树位估绘。',-.12,2.9,1],
    ['inner','深圳湾 1 号 · 裙房内院',-843,-1057,67,15,'按 B2763 内环留空，景观为示意。',.08,4.7,1],
    ['citic','中信西侧 · 两处待核',1747,606,165,35,'Q072 和 Q253 的地表信号不同，规划公园边界和两处用地尚未一一对应。',0,6,1],
    ['east','中兴东侧 · 待核地块',3155,624,154,60,'三条源轮廓覆盖率低于 25%。八个示意体量仅在含方案情景显示。',0,5,1],
    ['north','华润置地大厦 · 相邻部件',790,2935,95,230,'两处 215 米轮廓与相邻部件接边，独立楼栋数量仍待核。',.55,.85,1]
  ];
  const streets=extra.streetAtlas.map(([name,x,y,type],i)=>['street'+i,name,x,y,218,55,type==='water'?'水系地名参考点':'道路地名参考点',0,4,1]);
  // Use the mapped wall normals. The footprint is oblique to the map axes.
  const lexinViews=[
    ['East','东面','左端是东南角。上部折带在这里折返，中段和下段从右端接向北面。',.969,.247],
    ['North','北面','左端接东面。两道折带在右侧西北角合拢，上部是分排短斜片。',.249,-.969],
    ['West','西面','左端接西北角，右下为西南门厅。中段被斜片遮挡，按设计图和邻面折点估绘。',-.965,-.262],
    ['South','南面','左下为逸湖五街一侧的三角门厅。上部折带在右侧东南角与东面相接。',-.500,.866]
  ].map(([id,name,desc,dx,dz])=>['lexinTower'+id,'乐信大厦 · '+name,-724,-18,36,150,desc,dx,.045,dz]);
  const byType=new Map([['重点地块',sites],['乐信大厦四面',lexinViews],['所有候选',rows]]);
  for(const row of rows){
    if(!byType.has(row.cover))byType.set(row.cover,[]);
    byType.get(row.cover).push(row);
  }
  byType.set('道路与水系',streets);
  for(const [key,list] of byType)category.add(new Option(key+' · '+list.length,key));
  function choose(index,move=true){
    const item=options[(index+options.length)%options.length];
    if(!item)return;
    const [id,name,x,y,r,h,desc,a,b,c]=Array.isArray(item)?item:[
      item.id,item.id+' · '+item.cover,item.e,item.n,Math.max(65,item.r*2.6),20,
      item.review?'初筛时净距约 '+item.r+' m。'+item.review:
        '净距约 '+item.r+' m · 核心 '+item.area+' m² · '+item.samples+' 个参考像元'+(item.edge?' · 临近图界':'')+
        '。地表分类来自 2026-10-07 影像，用途待核。',0,6,1];
    selected=id;choices.value=id;
    count.textContent=(choices.selectedIndex+1)+' / '+options.length;
    snippet.textContent=desc;
    $('parcelXY').textContent='E '+x+' m    N '+y+' m';
    if(!move)return;
    if(id==='antiya'||id==='east')setStage(2);
    for(const name of ['showbuildings','showprojects']){
      if($(name)&&!$(name).checked)$(name).click();
    }
    const key='review-'+id;
    const single=id.startsWith('lexinTower')?'Lexin Headquarters Building':
        ['cultureNorth','cultureSouth'].includes(id)?'Shenzhen Bay Culture Park':
      {excellence:'Excellence Houhai Financial Center',atrium:'I0614'}[id];
    if(single&&focus)model.traverse(n=>{if((n.userData.name||n.name).replaceAll('_',' ')===single)focus[key]=n});
    define(key,box(x-r,0,-y-r,x+r,h,-y+r),vector(a,b,c).normalize(),1.14);
    location={key,point:vector(x,.8,-y),label:name};
    marker.textContent=id.startsWith('Q')?name:'';
    marker.classList.toggle('pin-only',!marker.textContent);
    go(key,true);
    if(single&&focus?.[key])solo(true);
    if(innerWidth<700)open(false);
    dirty();
  }
  function refresh(move){
    options=byType.get(category.value);
    choices.replaceChildren(...options.map(o=>Array.isArray(o)?new Option(o[1],o[0]):
      new Option(o.id+' · '+o.cover+(o.review?' · 已复核':' · '+o.r+' m'),o.id)));
    choose(0,move);
  }
  function draw(w,h,current){
    const show=location&&current===location.key&&!document.body.classList.contains('clean');
    marker.hidden=true;
    if(!show)return;
    const point=location.point.clone().project(camera);
    const x=(1+point.x)*w/2,y=(1-point.y)*h/2;
    if(x<30||x>w-30||y<46||y>h-10||Math.abs(point.z)>1)return;
    marker.hidden=false;
    marker.style.left=x+'px';marker.style.top=y+'px';
  }
  trigger.onclick=()=>open(panel.hidden);
  $('parcelClose').onclick=()=>{open(false);trigger.focus()};
  document.addEventListener('keydown',ev=>{if(!panel.hidden&&ev.key==='Escape')open(false)});
  document.addEventListener('pointerdown',ev=>{
    if(!panel.hidden&&!trigger.contains(ev.target)&&!panel.contains(ev.target)&&ev.target.closest('.ui'))open(false);
  },true);
  panel.querySelectorAll('[data-stage]').forEach(el=>el.onclick=()=>setStage(el.dataset.stage));
  panel.querySelectorAll('[data-light]').forEach(el=>el.onclick=()=>light(el.dataset.light));
  $('parcelPrev').onclick=()=>choose(choices.selectedIndex-1);
  $('parcelNext').onclick=()=>choose(choices.selectedIndex+1);
  $('parcelJump').onclick=()=>choose(choices.selectedIndex);
  choices.onchange=()=>choose(choices.selectedIndex);
  category.onchange=()=>refresh(true);
  $('compactRender').onchange=ev=>{
    const low=ev.target.checked;
    renderer.setPixelRatio(Math.min(devicePixelRatio||1,low?1:2));
    renderer.shadowMap.enabled=!low;
    renderer.shadowMap.needsUpdate=true;
    dirty();
  };
  setStage(2,false);refresh(false);
  api.review={setStage,light,choose,open,reveal,get state(){return {stage,theme,selected,total:rows.length,staged:groups.length}}};
  return {draw};
}
