// Exercise the actual navigation in the packaged offline viewer, not viewTo().
const {chromium}=require('playwright-core'),fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const file=path.resolve(process.argv[2]||'全景建筑版/深圳湾_全景建筑.html');
const out=path.resolve(process.argv[3]||'dist/field-review/lens');fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:810}}),errors=[];
  p.on('pageerror',e=>{console.error(e.message);errors.push(e.message)});
  await p.goto(require('node:url').pathToFileURL(file).href,{timeout:160000});
  await p.waitForFunction(()=>window.houhaiViewer?.frames||window.houhaiViewer?.error,null,{timeout:165000});
  const settle=()=>p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))));
  assert.equal(await p.evaluate(()=>houhaiViewer.view),'all');
  const original=await p.evaluate(()=>houhaiViewer.stats().center);
  const poses=[['houhai',[-337,84,122],[.85,.56,1],817,2640],['super',[2240,151,-628],[.676,.614,1],948,2900]];
  for(const [width,height] of [[1440,810],[1072,947],[390,844]]){
    await p.setViewportSize({width,height});await settle();
    for(const [key,target,dir,h,dist] of poses){
      await p.locator(`[data-view="${key}"]`).first().click();await p.waitForTimeout(830);await settle();
      const info=await p.evaluate(()=>{const a=houhaiViewer,c=a.lens.active;return {target:a.stats().center,pos:c.position.toArray(),scale:c.top-c.bottom,view:a.view,dist:c.position.distanceTo(a.controls.target),fov:c.fov,visible:a.stats().renderedTriangles}});
      console.log(width,key,info);assert.equal(info.view,key);assert(info.visible>10000);assert(Math.abs(info.dist-dist)<1e-5);
      for(let k=0;k<3;k++){assert(Math.abs(info.target[k]-target[k])<1e-5);assert(Math.abs(info.pos[k]-target[k]-dir[k]/Math.hypot(...dir)*dist)<1e-4)}
      if(width===1440)assert(Math.abs(info.scale-h)<.001&&Math.abs(Math.tan(info.fov*Math.PI/360)*dist*2-h)<.01);
      await p.screenshot({path:path.join(out,key+'-'+width+'.jpg'),quality:94});
      if(width===1440){await p.click('#in');await settle();assert(await p.evaluate(()=>houhaiViewer.lens.active.zoom>1));await p.click('#out');await settle()}
    }
    await p.emulateMedia({reducedMotion:'reduce'});await p.click('#reset');await settle();assert.deepEqual(await p.evaluate(()=>houhaiViewer.stats().center),original);
    assert(await p.evaluate(()=>houhaiViewer.lens.active===houhaiViewer.camera&&houhaiViewer.view==='all'));
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
