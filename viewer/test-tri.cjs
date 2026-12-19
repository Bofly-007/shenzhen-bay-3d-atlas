// node viewer/test-tri.cjs [offline HTML] [output JSON]
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const file=path.resolve(process.argv[2]||process.env.ATLAS_HTML||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(process.argv[3]||'dist/tri/search.json');
const cases=[
  ['B2726','百度国际大厦西塔',-901,933,145],
  ['B2740','百度国际大厦东塔',-732,926,185],
  ['B2914','荣超总部中心',-784.6,1011.7,227],
  ['P0006','大疆智能航空系统全球总部',2146.2,579.7,250],
];
(async()=>{
 const b=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
 args:['--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
 const errors=[];
 try{
   const p=await b.newPage({viewport:{width:1280,height:760},reducedMotion:'reduce'});
   p.on('pageerror',e=>errors.push(String(e)));
   await p.goto(pathToFileURL(file).href+'?capture=1',{timeout:150000});
   await p.waitForFunction(()=>window.houhaiViewer?.frames>0||window.houhaiViewer?.error,null,{timeout:150000});
   const settle=()=>p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
   assert.equal(await p.isChecked('#showlabels'),false);
   await p.click('#layer');await p.check('#showlabels');await p.click('#layer');
   const data=[];
   for(const [id,word,x,north,y] of cases){
     if(!await p.isVisible('#lookupText'))await p.click('#lookupToggle');
     await p.fill('#lookupText',word);
     const result=p.locator('#lookupResults button').filter({hasText:id}).first();
     await result.click({timeout:8500});
     await settle();
     if(await p.isVisible('#lookupText'))await p.click('#lookupToggle');
     assert.equal(await p.textContent('#metricCode'),id);
     await p.evaluate(([x,north,y])=>{
       const a=houhaiViewer,c=a.camera,r=a.controls;
       r.target.set(x,y*.85,-north);
       c.position.set(.18,3,1).normalize().multiplyScalar(14000).add(r.target);
       c.left=-128;c.right=128;c.bottom=-76;c.top=76;c.zoom=1;
       c.lookAt(r.target);c.updateProjectionMatrix();r.update();r.dispatchEvent({type:'change'});
     },[x,north,y]);
     await settle();
     const labels=await p.locator('.atlas-name:visible').allTextContents();
     const title=await p.locator('#places option:checked').textContent();
     console.log(id,title,labels.filter(n=>n.includes(word)));
     assert(title.includes(word),title);
     assert(labels.some(n=>n.includes(word)),JSON.stringify(labels.slice(0,8)));
     // Clear the original selection first. A click that fails to hit the
     // model must not pass because the search already selected that ID.
     await p.click('#metricClose');
     await settle();
     assert.equal(await p.evaluate(()=>houhaiViewer.scene.atlasSelection.triangles),0);
     await p.evaluate(([x,north,y])=>{
       const a=houhaiViewer,c=a.camera,r=a.controls;
       r.target.set(x,y,-north);
       c.position.set(0,15,1).normalize().multiplyScalar(14000).add(r.target);
       c.left=-128;c.right=128;c.bottom=-76;c.top=76;c.zoom=1;
       c.lookAt(r.target);c.updateProjectionMatrix();r.update();r.dispatchEvent({type:'change'});
     },[x,north,y]);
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
   assert.equal(await p.evaluate(()=>houhaiViewer.renderer.getContext().getError()),0);
   assert.deepEqual(errors,[]);
   fs.mkdirSync(path.dirname(out),{recursive:true});
   fs.writeFileSync(out,JSON.stringify(data,null,2));
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
