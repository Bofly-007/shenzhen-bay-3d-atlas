const fs=require('node:fs');
const path=require('node:path');

// Upgrade the delivered metric shell once. All UI, catalogue and render scripts
// can then be rebuilt repeatedly without depending on the removed layer switches.
module.exports=function patch2(page,replaceOnce){
  const controls='<div id="atlas2Controls" role="group" aria-label="光照">'+[
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
    '<path d="M2 17h20M5 21h14M6 17a6 6 0 0 1 12 0M12 3v5m-2-2 2 2 2-2M3 10l2 2m16-2-2 2"/>',
    '<path d="M20.8 14.2A9 9 0 0 1 9.8 3.2a9 9 0 1 0 11 11Z"/>'
  ].map((svg,i)=>'<button type="button" data-light="'+i+'" aria-pressed="'+(i===0)+'"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'+svg+'</svg>'+['日间','黄昏','夜景'][i]+'</button>').join('')+'</div>';
  const script='<script id="atlas2Source">'+fs.readFileSync(path.join(__dirname,'atlas2.js'),'utf8')+'</script>';
  const style='<style id="atlas2Style">'+fs.readFileSync(path.join(__dirname,'atlas2.css'),'utf8')+'</style>';
  function replace(from,to){page=replaceOnce(page,from,to)}
  function replaceSpan(start,end,value){
    const i=page.indexOf(start),j=page.indexOf(end,i+start.length);
    if(i<0||j<0)throw Error('Cannot migrate viewer section '+start);
    replace(page.slice(i,j),value);
  }
  if(!page.includes('id="atlas2Source"')){
    replace('</head>',style+'</head>');
    replace('<script id="model-data"',script+'<script id="model-data"');
  }
  page=page.replace(/<script id="atlas2Source">[\s\S]*?<\/script>/,()=>script)
    .replace(/<style id="atlas2Style">[\s\S]*?<\/style>/,()=>style);
  if(!page.includes('id="atlas2Controls" role="group"')){
    page=page.replace(/<div id="atlas2Controls">[\s\S]*?<\/span><\/div>/,'');
    const info=page.match(/<button class="round" id="info"[^>]*>.*?<\/button>/)[0];
    replaceSpan('<div class="ui edition">','</div>','<div class="ui edition">'+controls);
    replace('</button></aside>','</button>'+info.replace('class="round" ','')+'</aside>');
    replaceSpan('<section id="layers"','</section>','<section id="layers" class="ui pop" hidden><h2>图层</h2><label>建筑与地标名称<input id="showlabels" autocomplete="off" type="checkbox"></label>');
    replace('let oe=u.parser.json.extras?.cityIndex||[]','let oe=(u.parser.json.extras?.cityIndex||[]).filter(row=>row[11]!=="仅底图参照")');
    replaceSpan('pe("#layers .key").textContent=','pe("#projectState").textContent=','');
    replaceSpan('pe(".edition .number").textContent=','pe(".place").textContent=','');
    replace('Ie=u.parser.json.extras?.edition==="street-atlas"', 'Ie=["street-atlas","panorama-building-atlas"].includes(u.parser.json.extras?.edition)');
    replaceSpan('let Ze=g(f,"Illustrative offices")','let It=pe("#places")','');
    replaceSpan('let qe=pe("#solo")','let We="bay"','');
    replaceSpan('Yr.view=D,Oe(!1),','wt&&(wt.visible=D==="index")','Yr.view=D,directory.focusView(D,K),');
    replaceSpan('pe("#showbuildings").onchange=', 'r.addEventListener("start"','');
    replaceSpan('selectRow:nt,solo:Oe,searchAliases:ct,','if(Object.assign(Yr,{findBuilding:',
      'selectRow:nt,searchAliases:ct,extra:u.parser.json.extras,scene:e,clear:()=>{K=null;if(wt)wt.visible=false;pe("#metricPanel").hidden=true;b=true}});'+
      'e.focusRay=new to;installAtlas2({scene:e,model:f,renderer:t,sun:l,fill:c,dirty:()=>{b=true},extra:u.parser.json.extras,api:Yr});');
    replace('pe("#metricClose").onclick=()=>{pe("#metricPanel").hidden=!0}','pe("#metricClose").onclick=directory.hideInfo');
    replace('if(!/buildings|landmarks|projects/.test(st))return;if(directory.pick(ft.object))',
      'if(directory.pick(ft.object))');
    replace('if(st.includes("towerc"))','if(!/buildings|landmarks|projects/.test(st))return;if(st.includes("towerc"))');
    replace('Ce&&(De(!1),nt(Ce))','Ce&&(De(!1),directory.selectCode(Ce[0])||nt(Ce))');
    replace('if(Ie&&L()&&!Qe)','if(Ie&&L())');
    replace('directory.renderNames(D,j,n,We,K,Qe,P?.visible);','directory.renderNames(D,j,n,We,K,P?.visible);');
    page=page.replace('atlas2.draw(D,j,We);','')
      .replace('规划图层包含公开设计方案与概念补全体量，不代表最终建成形态。','以公开方案展示未来街区，部分高度和景观为估绘，最终以实际建设为准。')
      .replace('沿深圳湾，将后海中心区、科技园、深圳大学粤海校区与深圳湾超级总部基地放入同一建成情景。','图鉴涵盖后海、科技园、深圳大学粤海校区和深超总。')
      .replaceAll('返回湾岸全景','返回全景');
  }else{
    page=page.replace(/<div id="atlas2Controls" role="group"[\s\S]*?<\/div>/,()=>controls);
  }
  // Navigation in a completed scene never exposes the displaced reference layer.
  const phone='D==="all"&&De<.8&&(ie=He(1,1.55,.038).normalize(),de=1.04);';
  const anchor='D==="bay"&&De<.8&&(j=z(';
  if(!page.includes(phone))replace(anchor,phone+anchor);
  return page.replace(/<title>.*?<\/title>/,'<title>深圳湾 3D 建筑图鉴 · 未来全景</title>');
};
