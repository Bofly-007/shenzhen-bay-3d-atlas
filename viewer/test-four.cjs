// Validate real search, label placement and canvas selection for the four rebuilt towers.
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const file=path.resolve('全景建筑版/深圳湾_全景建筑.html');
const cases=[['B2676','A8音乐大厦'],['B2877','盈峰中心'],['B2677','爱尔眼科大厦'],['B2900','荣超后海大厦']];
(async()=>{
 const b=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
 args:['--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
 const errors=[];
 try{
 const p=await b.newPage({viewport:{width:1280,height:760},reducedMotion:'reduce'});
 p.on('pageerror',e=>errors.push(String(e)));
 await p.goto(pathToFileURL(file).href+'?capture=1',{timeout:150000});
 await p.waitForFunction(()=>window.houhaiViewer?.frames>0,null,{timeout:150000});
 const settle=()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
 await p.click('#layer');await p.check('#showlabels');await p.click('#layer');
 const data=[];
 for(const [id,word] of cases){
   if(!await p.isVisible('#lookupText'))await p.click('#lookupToggle');
   await p.fill('#lookupText',word);
   const result=p.locator('#lookupResults button').filter({hasText:id}).first();
   await result.click({timeout:7500});
   await settle();
   assert.equal(await p.textContent('#metricCode'),id);
   const labels=await p.locator('.atlas-name:visible').allTextContents();
   const title=await p.locator('#places option:checked').textContent();
   console.log(id,title,labels.filter(n=>n.includes(word)));
   assert(title.includes(word),title);
   assert(labels.some(n=>n.includes(word)),JSON.stringify(labels.slice(0,5)));
   await p.evaluate(()=>{
     const a=houhaiViewer,c=a.camera,r=a.controls;
     c.position.set(0,8,1).normalize().multiplyScalar(14000).add(r.target);
     c.lookAt(r.target);r.update();r.dispatchEvent({type:'change'});
   });
   await settle();await p.click('#pickBuilding');await p.mouse.click(640,380);
   await settle();
   assert.equal(await p.textContent('#metricCode'),id);
   assert.equal(await p.getAttribute('#pickBuilding','aria-pressed'),'false');
   const triangles=await p.evaluate(()=>houhaiViewer.scene.atlasSelection.triangles);
   assert(triangles>0);
   data.push({id,word,title,triangles});
 }
 await p.click('#layer');await p.uncheck('#showlabels');await p.click('#layer');
 await p.selectOption('#places','building-B2907');await settle();
 assert.equal(await p.textContent('#metricCode'),'B2907');
 assert.deepEqual(errors,[]);
 fs.writeFileSync('dist/four/search.json',JSON.stringify(data,null,2));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
