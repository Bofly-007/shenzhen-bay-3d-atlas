// Run on the same browser, adapter, viewport and model before and after changes.
// node viewer/test-motion.cjs baseline   then   node viewer/test-motion.cjs result baseline
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto');
const root=path.join(__dirname,'..'),file=path.join(root,'全景建筑版','深圳湾_全景建筑.html');
const [tag='current',reference]=process.argv.slice(2);
const folder=name=>path.join(root,'dist','perf',name);
const out=folder(tag);
fs.mkdirSync(out,{recursive:true});
const frames=Number(process.env.ATLAS_FRAMES||36);
const data={frames,views:{}};
async function test(page){
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const start=Date.now();
  await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:120000});
  await page.waitForFunction(()=>window.houhaiViewer?.error||window.houhaiViewer?.frames>0,null,{timeout:150000});
  data.setup=await page.evaluate(()=>{
    const v=window.houhaiViewer;
    if(v.error)throw Error(v.error);
    const r=v.renderer,g=r.getContext(),s=v.stats();
    return {gpu:g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),
      size:[g.drawingBufferWidth,g.drawingBufferHeight],ratio:r.getPixelRatio(),aa:g.getContextAttributes().antialias,
      shadows:r.shadowMap.enabled,map:v.scene.children.find(c=>c.castShadow&&c.shadow)?.shadow.mapSize.toArray(),
      meshes:s.meshes,triangles:s.triangles,inventory:s.inventory,parcels:v.review.state.total};
  });
  console.log('First frame (ms)',Date.now()-start,data.setup);
  assert(data.setup.shadows&&data.setup.aa);
  if(reference)assert.deepEqual(data.setup,JSON.parse(fs.readFileSync(path.join(folder(reference),'stats.json'))).setup);
  for(const view of ['all','super','ctSouth','huiCourt','night','stage','solo','mobile']){
    if(view==='mobile')await page.setViewportSize({width:390,height:844});
    const {image,labels,calls,triangles}=await page.evaluate(async view=>{
      const v=window.houhaiViewer,r=v.renderer;
      const tick=()=>new Promise(resolve=>requestAnimationFrame(resolve));
      const count=v.frames;
      if(view==='night'){v.review.light(2);v.viewTo('houhai')}
      else if(view==='stage'){v.review.light(1);v.review.setStage(0);v.viewTo('super')}
      else if(['ctSouth','huiCourt','solo'].includes(view)){
        if(view==='solo'){v.review.setStage(2);v.review.light(0)}
        const group=document.getElementById('parcelCategory'),key=view==='solo'?'bankEntry':view;
        group.value='重点地块';group.dispatchEvent(new Event('change'));
        const idx=[...document.getElementById('parcelChoice').options].findIndex(o=>o.value===key);
        if(idx<0)throw Error('missing parcel '+key);
        v.review.choose(idx);
        if(v.view!=='review-'+key)throw Error('wrong parcel '+key);
      }
      else v.viewTo(view==='mobile'?'all':view);
      await tick();await tick();
      if(v.frames===count||r.getContext().isContextLost())throw Error('no frame '+view);
      if(['all','super'].includes(view)&&v.view!==view)throw Error('unknown view '+view);
      const labels=[...document.querySelectorAll('.atlas-name:not([hidden])')].map(el=>[el.textContent,el.style.left,el.style.top]);
      return {image:r.domElement.toDataURL().split(',')[1],labels,calls:r.info.render.calls,triangles:r.info.render.triangles};
    },view);
    const png=Buffer.from(image,'base64'),hash=createHash('sha256').update(png).digest('hex');
    fs.writeFileSync(path.join(out,view+'.png'),png);
    const result=data.views[view]={calls,triangles,hash,labels};
    if(reference){
      const ref=JSON.parse(fs.readFileSync(path.join(folder(reference),'stats.json'))).views[view];
      result.samePicture=hash===ref.hash;
      result.sameLabels=JSON.stringify(labels)===JSON.stringify(ref.labels);
    }
    if(['all','super','ctSouth','huiCourt'].includes(view)){
      result.motion=await page.evaluate(async frames=>{
        const v=houhaiViewer,c=v.camera,r=v.renderer,controls=v.controls,g=r.getContext();
        const tick=()=>new Promise(resolve=>requestAnimationFrame(resolve));
        const finish=()=>g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(4));
        const pos=c.position.clone().sub(controls.target),up=c.up.clone(),zoom=c.zoom;
        const delta=[],calls=[],triangles=[];
        let previous,start,count;
        for(let i=-6;i<frames;i++){
          if(i===0){finish();count=v.frames;start=previous=performance.now()}
          const angle=(i+1)/frames*Math.PI*2;
          c.position.copy(pos).applyAxisAngle(up,.17*Math.sin(angle)).add(controls.target);
          c.zoom=zoom*(1.04+.04*Math.cos(angle));
          c.updateProjectionMatrix();controls.update();
          await tick();
          if(i>=0){
            const now=performance.now();delta.push(now-previous);previous=now;
            calls.push(r.info.render.calls);triangles.push(r.info.render.triangles);
          }
        }
        finish();
        const elapsed=performance.now()-start;
        if(v.frames-count!==frames||g.isContextLost())throw Error('missing frames '+(v.frames-count));
        const median=a=>a.sort((a,b)=>a-b)[Math.floor(a.length/2)];
        return {ms:+(elapsed/frames).toFixed(2),medianMs:+median(delta).toFixed(2),
          p95Ms:+delta[Math.floor(frames*.95)].toFixed(2),medianCalls:median(calls),medianTriangles:median(triangles)};
      },frames);
    }
    console.log(view,calls,triangles,result.samePicture,result.sameLabels,result.motion||'');
    fs.writeFileSync(path.join(out,'stats.json'),JSON.stringify(data,null,2));
  }
  assert.deepEqual(errors,[]);
  if(reference)for(const [name,v] of Object.entries(data.views))assert(v.samePicture&&v.sameLabels,'pixel or label mismatch: '+name);
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    args:['--enable-webgl','--ignore-gpu-blocklist']});
  try{await test(await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1}))}
  finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
