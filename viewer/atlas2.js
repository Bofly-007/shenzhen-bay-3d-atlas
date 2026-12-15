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
    if(node.userData.atlasStage||node.userData.referenceOnly)groups.push(node);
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
    for(const node of groups)node.visible=node.userData.referenceOnly?stage===0:node.userData.atlasStage<=stage;
    badge.textContent=stageTitle[stage];
    $('stageNote').textContent=stageNote[stage];
    panel.querySelectorAll('[data-stage]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.stage===stage)));
    renderer.shadowMap.needsUpdate=true;
    dirty();
  }
  function reveal(node){
    let need=stage;
    for(let p=node;p;p=p.parent){
      if(p.userData.referenceOnly){setStage(0,false);return}
      need=Math.max(need,p.userData.atlasStage||0);
    }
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
        if(/^Bay2 (lamp|light)$/.test(m.name)){
          m.emissive.set(m.name.endsWith('lamp')?'#ffe3ad':'#b0e9ff');
          m.emissiveIntensity=night?.84:.23;
        }else m.emissiveIntensity=(night?.26:.055)*[1,.65,.09,.4,.13][index++%5];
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
  const grade=document.createElement('small');
  grade.id='evidenceGrade';
  const code=$('metricCode');
  code.after(grade);
  const refreshGrade=()=>{
    const id=code.textContent.trim();
    grade.textContent=extra.evidenceGrades?.[id]||'';
    grade.hidden=!grade.textContent;
  };
  new MutationObserver(refreshGrade).observe(code,{childList:true,subtree:true,characterData:true});
  refreshGrade();
  const sites=[
    ["waveNorth","深圳潮 · 北侧架空层",2968,523,34,16,"从北侧复看网格入口和开放空间。外露支撑据建筑师方案估绘，背面位置待核。",-0.34,0.22,-1],
    ["wavePlaza","深圳潮 · 南面广场",2969,519,69,38,"按设计立面复核西侧漏斗、东侧金属支撑与弧形坡面。节点和进深为示意。",0.01,0.056,1],
    ["waveEast","深圳潮 · 东南角",2981,515,37,20,"从侧面核对直柱、斜撑与坡面的衔接。实际结构及落点待核。",0.85,0.159,1],
    ["greenRiver","大沙河东岸 · 多塘球道",1032,2410,431,22,"从东向西看河岸和高新区。南北球道沿原水塘展开，林带、沙坑和支路按航片估绘。",1,3.62,0.06],
    ["greenPonds","大沙河东岸 · 湖岛与沙坑",1022,2198,203,24,"沿水塘查看开阔草坪、岸边乔木和球车道。实际分区与树位待核。",0.69,1.95,1],
    ["greenFair","北段 · 深南大道两侧",1176,2852,190,27,"从北侧球道望向大道两侧。地形与草地纹理为示意。",-0.34,2.19,-1],
    ["greenSW","南山西部 · 带状林地",-2190,2302,271,25,"沿南山西侧林地查看密林与草地的过渡，保留现有步道。",0.58,2.65,1],
    ["greenCampus","深圳大学 · 校园湖岸",-1884,1516,228,30,"观察湖边低矮植被和林带，保留校园建筑与已建园路。",-0.28,2.34,1],
    ["greenCover","滨海大道 · 上盖草坪",2640,390,239,44,"保留开阔草坪，补充外围林缘和海岸植被。",0.1,1.47,1],
    ["greenBay","华侨城 · 湿地水岸",3413,1455,341,46,"依照水面与湿地底图分布补绘低矮植被。",-0.23,2.22,1],
    ["greenPark","白石洲 · 公园林带",2180,2090,288,38,"沿原有公园林地和场地边缘补植，保留开敞区域。",1,2.5,-0.16],
    ["greenOCT","华侨城 · 北部山林",3629,2701,348,37,"观察林地内部的冠层和道路退让，植被分布参考卫星底色。",-0.19,2.56,1],
    ["greenEast","东部 · 山地公园",5445,2530,280,30,"林带随地块和林缘变化，园路与已有设施保持通行空间。",0.57,2.25,1],
    ["greenReeds","东部 · 滨海绿带",5194,776,305,34,"查看湿地低灌丛、道路绿带与开阔水面的分界。",0.07,1.69,1],
    ["greenShore","大沙河 · 入海口",403,27,236,29,"查看河口湿地边缘、堤岸与滨海公路。树位和冠幅按植被类型估绘。",-0.92,1.91,0.47],
    ['shaheOverview','沙河高尔夫球场 · 全景',882,1148,500,35,'从南侧俯瞰大沙河以东的球场。沿湖分布的球道、果岭和林带依据航片估绘。',.145,4,1],
    ['shaheIslands','沙河球场 · 西北湖岛',707,1480,179,24,'湖岸和岛屿之间可见开阔草地，林带沿水边展开。树位和植被种类为示意。',.48,2.05,1],
    ['shaheClub','沙河球场 · 会所与跨水桥',1092,1559,132,39,'从球道一侧看临水会所和通往湖岸的桥。桥面宽度、桥头铺装和标高为估绘。',-.37,1.46,1],
    ['shaheFairways','沙河球场 · 中部球道和沙坑',870,1150,168,24,'沿树带之间的球道查看果岭和浅色沙坑。草坪分区与沙坑形状参考航片，未标注球洞编号。',1,2.18,.25],
    ['shaheSouth','沙河球场 · 南部湖岸',922,700,183,22,'沿南部湖岸看球道转向和林带分布。草地边界和水边树位为估绘。',.18,2.27,1],
    ['shaheWest','沙河球场 · 西侧球车道',593,925,128,24,'从球场内侧向西看林间球车道和相邻草地。道路宽度和沿线树位按影像估绘。',1,1.75,.33],
    ["shaheHomes","沙河球场 · 东侧临水建筑",1245,1190,170,36,"沿水面看东侧低层建筑、庭院与车道。屋面分段有航片依据，立面和层高为估绘。",-0.92,1.49,0.4],
    ["shaheSports","沙河球场 · 北侧运动场馆",904,1706,199,31,"根据屋顶轮廓、场地颜色和道路走向分区，场馆高度为估绘。",0.16,1.54,1],
    ["shaheFields","沙河球场 · 东南运动场",1169,619,137,23,"临滨海大道的球场及配套设施，建筑高度由影像比例估绘。",0.15,1.85,1],
    ["westPlan","深超总 · 西侧规划范围",1732,817,363,130,"查看西侧从学校运动场至中信金融中心一带。切换含方案与底图参照可对比规划示意。",0.17,2.88,1],
    ["westCivic","深超总 · 中信西侧与带状绿地",1716,630,142,70,"按地块用途表达步行联系与绿地。边界和设施细部待核。",-0.6,1.64,1],
    ["westNorth","深超总 · OPPO 周边街坊",1785,1123,211,93,"保留学校和现有建筑，沿街增加慢行与绿化联系。",-0.38,1.57,1],
    ["tunnelWest","滨海大道 · 西侧隧道口",1815,393,142,34,"从西侧看隧道引道、侧墙与绿地衔接。通行方向以路网为参照，洞口构造为估绘。",-1,1.43,0.24],
    ["tunnelEast","滨海大道 · 东侧隧道口",2980,406,116,34,"从东侧看主辅路隧道口和地面道路，结构细节为估绘。",1,1.53,0.15],
    ["tunnelAxis","滨海大道 · 下沉段全景",2360,403,443,81,"沿滨海大道查看东西两端隧道口及上方公共空间。",0.09,2.63,1],
    ['trailOverview','人才公园 · 从海滨望向环湖跑道',-175,-602,497,30,'从东南侧俯瞰星光桥、双曲桥和南岸栈道。蓝色跑道沿湖成环，浅色步道通向桥头和岸边。',1,1.85,.48],
    ['trailStarSouth','人才星光桥 · 南桥头',25,-773,58,16,'沿蓝色跑道从南岸上桥。浅色步道由桥头向东延伸，桥台边线按桥面宽度估绘。',1,1.77,.29],
    ['trailStarNorth','人才星光桥 · 北桥头',65,-546,60,16,'桥面跑道向西北转入岸边林带，向东可见通往海滨的步道。转弯半径与铺装为估绘。',.95,1.82,.1],
    ['trailDouble','人才公园 · 双曲桥两端',-110,-313,73,18,'沿水湾上方俯瞰曲线桥面，查看两端蓝色跑道与岸边弯道的衔接。桥台尺寸为估绘。',.36,2.52,1],
    ['trailNorthLawn','人才公园 · 北岸草坪小径',-225,-168,117,22,'从北岸草坪看林缘小径及通往环湖跑道的支路。林缘与草坪边界按影像估绘。',1,2.24,.32],
    ['trailSouthWalk','人才公园 · 南岸步道和栈道入口',-300,-1070,132,23,'南岸步道沿湖岸弯折，支路从蓝色跑道通向木栈道。路宽与桥头铺装为估绘。',.09,2.06,1],
    ['trailGroves','人才公园 · 西南岸服务区林地',-570,-933,110,30,'从湖边向西南看林下园路和服务设施周围的绿地。树位及路面细节为估绘。',.75,1.86,-.74],
    ['trailArc','滨海步道 · 弧桥与水岸',246,-691,136,23,'从海侧俯瞰弧桥、滨水步道和两端岸线。桥面曲率、坡度与支撑位置为示意。',1,1.7,.2],
    ['trailFan','滨海步道 · 北段扇形路网',325,-442,109,22,'从海侧看几条步道在林缘展开。转弯和交会位置按影像估绘。',1,2.12,.13],
    ['trailSeaLawn','滨海步道 · 南段草坪',288,-1020,132,22,'沿海侧俯瞰开阔草坪与临水步道。保留草坪视野，林带和园路宽度为估绘。',1,1.79,.38],
    ['inlet','人才公园 · 双曲桥与北侧水湾',-36,-265,174,18,'桥下水色顺接湖面。西岸保留开阔草坪，东岸补绘林带和环水步道。树木分布为估绘。',.06,3.32,1],
    ['houhaiHomes','蔚蓝海岸、育德佳园与后海村',-1825,-590,513,149,'对照地图与航片重绘住宅楼翼、院落和操场。部分低层体块按影像与邻楼尺度估高。',-1,1.42,.07],
    ['t2Pond','联泰超总湾 T2 西北侧 · 塘边街坊',2616,1154,207,65,'以水塘和两排折线楼为参照。18 个部件原为通用 5 米，按航片分组估高，楼名待核。',1,3.6,.02],
    ['parkLawn','双曲桥 · 草坪与林下步道',-147,-245,134,26,'保留西侧草坪、桥面和原有蓝色跑道，补步道与临水植被。岸线宽度按比例估绘。',.34,1.3,1],
    ['inletWood','人才公园 · 北侧林地与水岸',49,-261,152,36,'树木集中于林地与岸边，留出原有小径。植被种类与树冠尺寸为示意。',-.5,1.75,1],
    ['village','后海村 · 街巷与屋顶',-2030,-820,126,40,'沿用底图平面，按航片估绘楼高、屋顶晒台和设备间。各栋楼层未实测。',1,1.04,.3],
    ['haiyi','海逸苑 · 楼间庭院',-2028,-1051,110,44,'保留楼间开敞地带，补屋顶、立面和林荫，楼高按相邻建筑比例估绘。',.1,1.2,1],
    ['yude','育德佳园与瑞铧苑',-1750,-531,177,93,'保留小区房号和底图标高，窗格、屋面设备和庭院细节为估绘。',.74,1.43,.36],
    ['azure','蔚蓝海岸 · 弧形庭院与操场',-1570,-850,227,113,'按地图分栋重绘窗带、阳台与楼间景观。部分低楼层数暂缺，沿用原模型。',.7,1.65,.49],
    ['bihai','碧海天家园与云海天城世家',-2060,-360,196,135,'原有住宅高度保持不变，按影像补充楼间绿地和屋顶设备区。',.8,1.46,.44],
    ['t2Terraces','塘边街坊 · 坡顶与折线楼',2633,1156,145,59,'低层联排与长条楼分开表现。保留水塘，建筑用途及标高仍待核实。',.3,1.1,1],
    ['bayInterchange','滨海大道 · 跨河立交',475,547,222,29,'车行桥面和匝道统一采用与主路相同的灰色，保留原有车道线、水面、步道和绿地。',-.205,2.6,1],
    ['cocoonEast','深圳湾体育中心 · 春茧全景',-107,144,243,51,'从东向西看体育场、中央漏斗和两馆采光顶。保留北侧室外运动场，外缘步道和绿化按航片估绘。',1,4.6,.08],
    ['cocoonRoof','春茧 · 连续网壳与两馆',-112,157,170,51,'银白色网壳参考建筑实景，开孔从实体屋面向边缘和中段逐渐加密。网孔和标高按图估绘。',.02,2.5,1],
    ['cocoonBowl','春茧 · 主场与八道跑道',46,155,95,45,'浅蓝跑道、北端练习场和草坪按影像复原。看台排数、步梯和出口配置为示意。',1,3.9,.11],
    ['cocoonFunnel','春茧 · 大树广场上方',-128,178,73,46,'网格向中央下收，两馆的浅色采光面与实面屋盖分开建模。局部格栅和漏斗深度为估绘。',.14,1.23,1],
    ['cocoonGarden','春茧 · 南侧广场和林带',-178,62,118,49,'补充广场铺地和弧形步道，保留已有道路与树带。绿植位置为估绘。',.14,.89,1],
    ['cocoonPond','春茧 · 东侧水岸',165,151,112,51,'保留地图水线和北区球场，沿岸步道与树位为估绘。影像时点待核。',1,1.21,.14],
    ['polySouth','保利剧院南侧 · 校园与水道',-1500,32,262,100, '从东向西看商业区、水岸与校园。结合航片补两岸树带、过水步道和操场北端棚顶。',1,2.65,.27],
    ['yuehaiBlocks','粤海街道文体中心 · 周边街坊',-141,902,282,103,'从东向西看两座田径场、文体中心、卓越浅水湾与珑御府。部分校舍高度按航片估绘。',1,2.24,.012],
    ['polyCampus','保利剧院南侧 · 教学楼与球棚',-1628,-96,94,44,'教学楼沿用底图楼层。操场、北端棚顶和低层楼房按航片估绘，学校名称待核。',1,1.45,.3],
    ['guanhaitai','观海台 · 长院与楼翼',-1365,-164,116,57,'观海台按院内地图点位标注。楼翼方位为暂称，屋顶和庭院按航片估绘。',.27,1.22,1],
    ['canalBank','后海 · 水岸步道与商业屋面',-1495,23,202,84,'沿底图水道补步道、岸线、林荫和过水铺装，树木及设施位置按航片估绘。',.25,2,1],
    ['retailNorth','海岸城西座周边 · 商业街区',-1435,220,206,159,'重绘商业楼的窗格、屋面与设备区。东端低层基座估高 18 米，避开塔楼和车行道。',.36,1.32,1],
    ['yuehaiFields','粤海街道文体中心 · 田径场',-78,811,179,84,'体育场地及校舍高度按航片估绘。文体中心保留地图 12 层、80 米记录，实际高度待核。',.19,2.05,1],
    ['yuehaiHall','粤海街道文体中心 · 大跨屋顶',-12,847,92,83,'大跨浅色屋顶与机房区按航片细化，点位在该楼轮廓内，尚未核实整栋用途。',.81,.95,.7],
    ['shallowBay','卓越浅水湾 · 住宅庭院',-384,814,157,111,'按原有楼体轮廓区分高层与低层部分，补楼层、屋面和院内绿植，种植为示意。',.63,1.33,1],
    ['longyu','珑御府 · 住宅与楼间花园',-142,1101,127,95,'按地图部件与影像估绘楼间小径、住宅外墙和屋顶层次。',.77,1.19,1],
    ['ecoHomes','科技生态园相邻住宅 · 庭院',200,1047,123,114,'临街楼房和院落参照底图修订，树木和屋顶设备为估绘。',.62,1.32,1],
    ['donghai','东海万豪广场 · 商业基座与住宅',-6,985,76,35,'两层商业基座与上方六个住宅部件分开。1 号楼按点位邻近关系标注，具体对应待核。',.23,2.15,1],
    ['aeroReverse','航空航天大厦 2 号楼 · 软件产业基地一侧',-900,1180,225,108,'由西北向东南看航空航天大厦周边。按航片分出曲线楼翼、屋面、在建场地和行道树，局部高度为估算。',-.84,1.65,-.72],
    ['aeroWest','航空航天大厦 · 西侧三栋办公楼',-1011,1091,148,101,'按原底图轮廓及楼高复核塔楼和院落，设备层位置按航片估绘。',-.76,1.3,-.7],
    ['waveArea','中兴深圳潮与中国电子总部',2892,613,185,154,'中兴东侧为航片可辨的施工平台和道路。其余八个概念体量可切至「含方案」对照。',.05,2,1],
    ['wave','中兴深圳潮 · 曲面屋顶',2969,521,66,59.9,'五道错动悬挑与屋面菱形格网参考建筑师方案，曲率和西侧圆形屋面按影像估绘。',.22,.94,1],
    ['waveFront','中兴深圳潮 · 架空入口',2969,521,61,59.9,'从滨海一侧看漏斗状入口、架空层与起伏的檐口。幕墙分格和节点尺寸待核。',0,.12,1],
    ['cec','中国电子总部 · 环廊与四塔',2761,552,88,150,'根据结构封顶报道调整为「含在建」可见。四塔与弧形连廊细节为估绘，尚未核实竣工状态。',.34,1.19,1],
    ['cCourt','深超总 C 塔 · 北侧开放庭院',2155,897,87,130,'由北向南看双塔底部。按方案和展模修正四角层板与退台，连廊及花园尺度为估绘。',.03,.43,-1],
    ['cReverse','深超总 C 塔 · 南侧入口',2155,867,100,124,'由南向北看弧形玻璃裙房与塔脚。保留中央通行空间，最高绿化露台面约 16.85 米。',.25,.38,1],
    ['springFields','春茧北区 · 球场与滨海大道',-112,399,213,18,'左侧为春茧，右侧为滨海大道。底图有九处轮廓与航片中的球场和树带冲突，可切换「底图参照」核对。',1,4.8,.045],
    ['springOver','春茧北区 · 场地分布',-112,399,165,18,'西侧网球场、中部篮球场、东侧足球场与弧形天井。场线及局部球场划分按航片估绘。',.1,3.15,1],
    ['springTennis','春茧北区 · 网球场和篮球场',-220,411,101,18,'补绘球网、篮架、拱棚、围网和照明杆。拱棚位置参照航片，棚顶弧度及高度为估绘。',.12,1.3,1],
    ['springFootball','春茧北区 · 足球场与院落楼',23,389,95,23,'浅色屋顶楼的天井、场边围栏与绿化参照航片。楼名按方位暂称，高度未实测。',1,1.52,.35],
    ['aero','航空航天大厦与产学研片区',-805,1250,238,108,'七处原为 5 米通用体块，按航片和邻楼投影估高。施工区域按影像时点展示。',.78,1.92,.76],
    ['aeroCourts','创新大厦东侧 · 曲线楼群',-688,1321,144,88,'三组曲线屋顶、内院和工地按航片估绘，具体楼名及标高待核。',.44,1.35,1],
    ['szuPhysics','深圳大学 · 物理与光电大楼周边',-1356,1095,124,62,'弧形楼翼与三层底座分开建模，补上屋面格栅、双排楼翼和院落。原楼名沿用点位，设备布置估绘。',-.35,1.28,-1],
    ['szuWest','粤海校区 · 苏铁轩与乔木阁',-1917,1196,198,88,'保留宿舍原楼名和层数依据，补阳台、屋顶、篮球场及翰熙典居周边。绿化按航片估绘。',.06,1.1,-1],
    ['szuArc','深圳大学 · 弧形楼与屋顶庭院',-1442,1093,62,35,'三层平台仅在楼翼外露的部分增加细节，屋面绿化和种植形式为估绘。',-.81,.84,-1],
    ['szuEast','沧海校区 · 东侧宿舍',-914,1655,105,56,'按底图轮廓和层数补绘窗带、楼间绿地及屋面，具体宿舍楼号待核。',-.17,1.5,-1],
    ['yinghaiPair','深超总 · 迎海南北塔',2626,642,92,249.3,'北塔调整 S 形竖缝、弧形塔冠，南塔按公示总图保留 26 层。按方案展示。',-1,.35,.52],
    ['yinghaiGarden','迎海大厦 · 南塔空中庭院',2622,595,56,129.45,'南塔采用公示图标高 129.45 米，报道另载 128.35 米。展示波浪挑檐、屋顶庭院与东侧裙房。',-1,.75,1],
    ['hqAStudy','深超总 A 塔 · 塔冠与两级露台',2152,686,80,499,'保留原轴线和 499 米方案高度，按设计资料补上屋顶及两级露台，局部构造估绘。',.65,.58,1],
    ['hqCStudy','深超总 C 塔 · 双塔立面',2158,903,112,400,'按概念图表达高度变化的遮阳构件与塔冠，保留原双塔位置及共用裙房。',.3,.4,1],
    ['hqCluster','深超总 · 地标与绿轴',2323,792,529,450,'在建项目与方案同屏对照。上方切换分期可以核对不同情景。',.09,1.58,1],
    ['worldPark','世界之窗 · 林地和园路',2320,2044,390,108,'根据航片和底图补场馆、水池、花坛、园路与林地。位置和绿化细节估绘。',.1,2.2,1],
    ['ringTheatre','世界之窗 · 环形剧场',2446,2080,103,38,'按影像补绘环形座席、舞台圆顶与棚架，名称按外观暂称，模型高度约 26 米。',.38,1.24,-1],
    ['baishiVillage','白石洲 · 街坊屋面',1830,1920,236,116,'依原有建筑轮廓补立面和屋顶层次。低层的实际层数和当前施工情况待核。',.19,1.8,1],
    ['baishiHomes','白石洲南侧 · 高层住宅院落',1906,1655,145,121,'住宅窗带、屋顶构件和庭院按影像估绘，楼体主体标高沿用原模型。',.26,.8,1],
    ['coastalHomes','蔚蓝海岸 · 住宅楼群',-1590,-920,198,97,'利用现有楼体轮廓和高度添加屋面收边、阳台侧框与设备细部，未逐栋实测。',.37,1.38,1],
    ['labDistrict','高新区 · 国家工程实验室周边',-234,2092,174,110,'沿原有屋面和立面外缘补估绘细节，避开已建模设备。',.18,1.5,1],
    ['riverGroves','大沙河 · 城市绿廊',447,1018,263,66,'按地图林地与植被分布补树，保留绿道、水道、球场和开敞草地。',-.28,2.7,1],
    ['octHomes','华侨城 · 东组团',4109,2400,203,73,'分区补林下绿化和建筑收边。细部按建筑用途及尺度估绘。',-.46,1.53,1],
    ['hospitalPark','东部 · 医院和公园',4640,905,245,61,'沿原建筑边界补屋面和楼层细节，周边绿地按现状底图和植被密度估绘。',.4,1.62,1],
    ['tencentRoof','腾讯滨海大厦 · 双塔屋顶',-1604,736,94,246,'双塔保留原标高，设备层下沉，浅银边框与深灰百叶分层。设备与连桥铺装为估绘。',.95,1.83,.33],
    ['software','软件产业基地 · 屋面和庭院',-1235,845,209,84,'按航片区分设备带、屋面边框与庭院。机房布置、绿化和立面估绘。',.18,2.4,1],
    ['canghai','深圳大学 · 沧海校区',-1128,1427,232,57,'致理楼周边保留原有建筑轮廓，补绘屋面格栅、窗带及庭院绿化。楼层细部为估绘。',.91,1.34,.85],
    ['zhili','沧海校区 · 致理楼',-1110,1381,101,48,'按楼翼分段处理遮阳、设备机房和屋面格栅。设备类型和颜色待核。',1,.87,.41],
    ['yuehai','深圳大学 · 粤海校区',-1520,1928,364,51,'图书馆、教学区、宿舍和运动场周边，保留校内道路及湖岸。树冠和楼顶细部为估绘。',-.26,2.2,1],
    ['northLib','粤海校区 · 图书馆北馆',-1541,1898,100,28,'北馆保留方形平面和抬高的中央天窗，教学楼与院落分区表达。',.31,.92,1],
    ['dorms','粤海校区 · 宿舍与林荫道',-1349,1932,112,37,'阳台、外墙色带及楼间林荫参照影像估绘。',.42,.92,1],
    ['riverside','漾日湾畔 · 弧形住宅与操场',-1268,436,193,91,'按沿街弧形屋顶估绘五段住宅，东南侧在原底座上补楼。分段不代表楼栋编号，高度待核。',.09,1.48,1],
    ['window','滨海之窗 · 庭院及住宅',-1497,461,91,75,'沿用地图轮廓，补南侧弧形楼体、东北侧住宅、池边及庭院。高度参照邻栋估算。',-.37,1.2,1],
    ['overseas','中国海外大厦 · 北侧裙房',-950,-230,82,57,'沿街低层屋顶和内院按航片估绘。高楼投影有偏移，未据此增加塔楼。',.77,3.6,-.37],
    ['dajiaCourt','大家保险总部 · 西侧入口',-920,80,94,64,'入口车道、回转区、雨棚及花园，铺装和位置按航片估绘。',-1,3.65,-.13],
    ['springWest','春茧 · 西侧台地',-410,190,84,24,'西侧绿地、折线台阶与广场，标高和具体用途待核。',-1,2,.46],
    ['steelMuseum','中国钢结构博物馆 · 西侧工地',-1181,-771,192,48,'圆顶、施工坑及临建按航片时点估绘，尚未核实当前施工进度。',.18,2.6,1],
    ['oppoForm','OPPO 国际总部 · 四塔',1833,1093,84,200,'按施工照片调整肩部、塔冠、内凹连接和裙房。主峰 199.75 米，其余标高估绘。',-.29,.47,1],
    ['oppoCourt','OPPO 国际总部 · 入口及退台',1833,1092,129,198,'四个体量和架空入口，周边道路与景观按影像及方案示意。',.9,1.11,.41],
    ['bayBFront','深湾金融中心 B 塔 · 正立面',2519,694,85,395,'按提供的概念图校正为左高右低，外缘保持直立。中段弯缝、低翼和裙房尺寸为估绘。',0,.024,1],
    ['bayBAngle','深湾金融中心 B 塔 · 斜侧面',2513,694,115,395,'建筑高度沿用 394.4 米，塔冠斜度和分缝按图估绘。',.58,.21,1],
    ['greenAxis','深超总 · 中央绿轴',2310,719,253,39,'现有步道与水池旁增加草坪分区、林缘、休憩平台和灯。按设计情景展示。',.14,3.3,1],
    ['greenCoast','深超总 · 滨海林带',2292,324,269,28,'补海岸林带和蓝色骑行道。植被密度估绘，步道和车行道分别保留。',.16,1.02,1],
    ['talentLake','人才公园 · 环湖全景',-240,-602,465,31,'蓝色跑道经星光桥、双曲桥环湖，西岸为阶梯广场，南岸设弧形栈道。树木、灯光和岸线为估绘。',.26,3.25,1],
    ['talentWest','人才公园 · 西岸剧场与亲水台阶',-435,-536,113,22,'保留西岸平台折角。环形看台、木平台和林带按航片估绘。',1,1.46,.24],
    ['talentSail','人才公园 · 北岸张拉篷',-355,-325,68,21,'按原始地图轮廓和航片重做白色轻质篷顶与临湖铺装，篷布曲率为估绘。',.38,.76,1],
    ['talentStar','人才星光桥 · 跑道与桥面',46,-658,125,20,'沿地图桥轴设置蓝色跑道、木色铺面和灯带，结构及标高为示意。',1,.62,.37],
    ['talentTwin','人才公园 · 双曲桥',-110,-315,67,18,'连接北岸与东岸，坡度和支撑为估绘。',.2,1.25,1],
    ['talentWalk','人才公园 · 南岸栈道',-232,-963,86,20,'沿湖南岸弯折，桥面参考步行桥线，两端接入环湖步道。',-.14,.76,-1],
    ['nanyou','南油 · 恒大天璟周边',-2473,-749,110,208,'南楼为恒大天璟 B 栋，北楼使用方位暂称。两者沿用地图高度和楼层数。',1,.72,.2],
    ['baiduParts','百度国际大厦 · 东塔',-733,939,72,189,'B2903 与 B2904 的四层截面分别约有 93% 和 100% 落入东塔。保留编号并共用主塔模型。',.4,.39,1],
    ['parkShelter','东侧园路 · 架空廊架',5306,760,73,16,'三段标为 roof 的部件覆盖园路。改为有柱顶棚，净空与柱位为估绘。',1,.74,.34],
    ['eiffel','世界之窗 · 埃菲尔铁塔',2410,1986,57,108,'底图标高 170 米。按塔脚尺度及约三分之一比例估绘为约 108 米，非实测。',.68,.35,1],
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
    ['citic','中信西侧 · 两处待核',1747,606,165,35,'Q072 和 Q253 周围可见临时屋面与施工痕迹，航片日期、永久用途及公园边界待核。',0,6,1],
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
    if(['antiya','east','greenAxis','hqCluster','hqAStudy','westPlan','westCivic','westNorth'].includes(id))setStage(2);
    if(id==='waveArea'||id==='cec')setStage(extra.atlasStages?.B2541||1);
    if(['waveNorth','wavePlaza','waveEast','wave','waveFront','cCourt','cReverse','springFields','springOver','springTennis','springFootball'].includes(id)&&stage<1)setStage(1);
    if(['oppoForm','oppoCourt','bayBFront','bayBAngle','yinghaiPair','yinghaiGarden','hqCStudy'].includes(id)&&stage<1)setStage(1);
    for(const name of ['showbuildings','showprojects']){
      if($(name)&&!$(name).checked)$(name).click();
    }
    const key='review-'+id;
    const single=id.startsWith('lexinTower')?'Lexin Headquarters Building':
        ['cultureNorth','cultureSouth'].includes(id)?'Shenzhen Bay Culture Park':
      {waveNorth:'H0101',wavePlaza:'H0101',waveEast:'H0101',wave:'H0101',waveFront:'H0101',cCourt:'Tower C',cReverse:'Tower C',yinghaiPair:'Yinghai',yinghaiGarden:'I0104',hqAStudy:'Shenzhen Bay Tower A',hqCStudy:'Tower C',
       excellence:'Excellence Houhai Financial Center',atrium:'I0614',oppoForm:'OPPO Headquarters',bayBFront:'Shenzhen Bay Financial Center B',bayBAngle:'Shenzhen Bay Financial Center B'}[id];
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
