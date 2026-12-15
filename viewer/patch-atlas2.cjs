const fs=require('node:fs');
const path=require('node:path');
module.exports=function patch2(page,replaceOnce){
  const content='<button type="button" id="reviewToggle" aria-expanded="false" aria-controls="parcelReview">地块复核<span id="stageBadge">含方案</span></button>';
  const controls=[
    '<section id="parcelReview" hidden class="ui" aria-label="地块复核">',
    '<header>地块复核 <small id="parcelCount"></small><button type="button" id="parcelClose" title="关闭" aria-label="关闭">×</button></header>',
    '<select id="parcelCategory" aria-label="地块类别"></select><select id="parcelChoice" aria-label="地块位置"></select>',
    '<div class="row"><button id="parcelPrev" title="上一处" aria-label="上一处">←</button><button id="parcelJump">定位</button><button id="parcelNext" title="下一处" aria-label="下一处">→</button></div>',
    '<p id="parcelFact" aria-live="polite"></p><small id="parcelXY"></small>',
    '<h2>建设情景</h2><div class="row"><button data-stage="0">底图参照</button><button data-stage="1">含在建</button><button data-stage="2">含方案</button></div>',
    '<p id="stageNote"></p><h2>光照</h2><div class="row"><button data-light="0" aria-pressed="true">日间</button><button data-light="1">黄昏</button><button data-light="2">夜景</button></div>',
    '<label><input type="checkbox" id="compactRender">流畅模式</label></section><span id="parcelLocation" hidden></span>'
  ].join('');
  const ui='<div id="atlas2Controls">'+controls+'</div>';
  const script='<script id="atlas2Source">'+fs.readFileSync(path.join(__dirname,'atlas2.js'),'utf8')+'</script>';
  const style='<style id="atlas2Style">'+fs.readFileSync(path.join(__dirname,'atlas2.css'),'utf8')+'</style>';
  if(!page.includes('id="atlas2Controls"')){
    page=replaceOnce(page,'<div class="ui edition">','<div class="ui edition">'+content);
    page=replaceOnce(page,'<div id="labels"></div>','<div id="labels"></div>'+ui);
    page=replaceOnce(page,'</head>',style+'</head>');
    page=replaceOnce(page,'<script id="model-data"',script+'<script id="model-data"');
    const anchor='if(Object.assign(Yr,{findBuilding:';
    page=replaceOnce(page,anchor,'const atlas2=installAtlas2({scene:e,model:f,camera:n,renderer:t,sun:l,fill:c,box:z,vector:He,define:Z,go:Ae,dirty:()=>{b=!0},extra:u.parser.json.extras,api:Yr,solo:Oe});'+anchor);
    const names='directory.renderNames(D,j,n,We,K,Qe,P?.visible);';
    page=replaceOnce(page,names,names+'atlas2.draw(D,j,We);');
    page=replaceOnce(page,'showGroup(node){for(let p=node;','showGroup(node){Yr.review?.reveal(node);for(let p=node;');
  }else{
    page=page.replace(/<script id="atlas2Source">[\s\S]*?<\/script>/,()=>script)
      .replace(/<style id="atlas2Style">[\s\S]*?<\/style>/,()=>style)
      .replace(/<div id="atlas2Controls">[\s\S]*?<\/span><\/div>/,()=>ui);
  }
  // Ground-level Wave views need a tighter frame than the city presets.
  const minimum='["towerbase","index","ctowerentry"].includes(D)?60:200';
  const plaza='["review-waveNorth","review-wavePlaza","review-waveEast"].includes(D)?54:'+minimum;
  if(!page.includes(plaza))page=replaceOnce(page,minimum,plaza);
  const phone='D==="all"&&De<.8&&(ie=He(1,1.55,.038).normalize(),de=1.04);';
  const anchor='D==="bay"&&De<.8&&(j=z(';
  if(!page.includes(phone))page=replaceOnce(page,anchor,phone+anchor);
  page=page.replace('<title>后海 × 深超总 · 深圳城市图集</title>','<title>深圳湾 3D 建筑图鉴 · 2.0 预览</title>');
  const labels='directory.renderNames(D,j,n,We,K,Qe,P?.visible);',pin='atlas2.draw(D,j,We);';
  return page.replace(labels+pin,pin+labels).replace('MODEL&nbsp; / &nbsp;01','MODEL&nbsp; / &nbsp;02')
    .replace('extra:u.parser.json.extras,api:Yr,solo:Oe','extra:u.parser.json.extras,api:Yr,focus:x,solo:Oe');
};
