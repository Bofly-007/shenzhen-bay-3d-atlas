// Test an extracted pair of APK assets over localhost, independent of signing.
// node viewer/test-touch.cjs <assets dir> <run name> [reference run]
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const {createServer}=require('node:http'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [dir,name,ref]=process.argv.slice(2);
const out=tag=>path.join(__dirname,'../dist/perf',tag);
const hash=b=>createHash('sha256').update(b).digest('hex');
const stats={model:hash(fs.readFileSync(path.join(dir,'model.glb.gz'))),pictures:{},motion:{}};
fs.mkdirSync(out(name),{recursive:true});
const http=createServer((req,res)=>{
  const model=req.url==='/model.glb.gz';
  if(!model&&!req.url.startsWith('/index.html')){res.writeHead(404);res.end();return}
  res.setHeader('Content-Type',model?'application/octet-stream':'text/html;charset=utf-8');
  fs.createReadStream(path.join(dir,model?'model.glb.gz':'index.html')).pipe(res);
});
async function verify(page){
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const cdp=await page.context().newCDPSession(page);
  const touch=(type,points)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:points.map(([x,y],id)=>({id:id+1,x,y}))});
  await page.goto('http://127.0.0.1:'+http.address().port+'/index.html?capture=1');
  await page.waitForFunction(()=>window.houhaiViewer?.error||window.houhaiViewer?.frames>0,null,{timeout:120000});
  stats.setup=await page.evaluate(()=>{
    const v=houhaiViewer;if(v.error)throw Error(v.error);
    const r=v.renderer,g=r.getContext(),s=v.stats();
    return {gpu:g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),
      size:[g.drawingBufferWidth,g.drawingBufferHeight],ratio:r.getPixelRatio(),aa:g.getContextAttributes().antialias,
      shadows:r.shadowMap.enabled,map:v.scene.children.find(c=>c.castShadow&&c.shadow)?.shadow.mapSize.toArray(),
      meshes:s.meshes,triangles:s.triangles,inventory:s.inventory,parcels:v.review.state.total};
  });
  console.log(stats.setup);
  assert(stats.setup.shadows&&stats.setup.aa&&stats.setup.ratio===2);
  const next=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>resolve(houhaiViewer.frames))));
  async function picture(key){
    await next();
    const shot=await page.evaluate(check=>{
      const v=houhaiViewer,c=v.camera,r=v.renderer;
      if(r.getContext().isContextLost()||!r.shadowMap.enabled||r.getPixelRatio()!==2)throw Error('graphics state');
      const image=r.domElement.toDataURL().split(',')[1];
      // Re-render the very same frame, with the original scene and all
      // original draw paths. Rebuild shadows in both directions as well.
      let baseImage, repeat;
      if(check){
        const scene=v.scene, fn=scene.atlasOpaque, parts=[];
        if(!fn)throw Error('Missing optimized renderer');
        scene.traverse(m=>{if(m.atlasPart){parts.push([m,m.atlasPart]);m.atlasPart=null}});
        if(!parts.length)throw Error('No batches');
        scene.atlasOpaque=null;
        r.shadowMap.needsUpdate=true;
        r.render(scene,c);
        const base=r.domElement.toDataURL().split(',')[1];
        for(const [m,part] of parts)m.atlasPart=part;
        scene.atlasOpaque=fn;
        r.shadowMap.needsUpdate=true;
        r.render(scene,c);
        const rerender=r.domElement.toDataURL().split(',')[1];
        if(image!==base)baseImage=base;
        repeat=image===rerender;
      }
      return {camera:[...c.position.toArray(),...v.controls.target.toArray(),c.zoom],view:v.view,
        labels:[...document.querySelectorAll('.atlas-name:not([hidden])')].map(el=>[el.textContent,el.style.left,el.style.top]),
        image,baseImage,repeat};
    },process.env.ATLAS_COMPARE==='1');
    const png=Buffer.from(shot.image,'base64');
    fs.writeFileSync(path.join(out(name),key+'.png'),png);
    if(shot.baseImage){
      fs.writeFileSync(path.join(out(name),key+'-original.png'),Buffer.from(shot.baseImage,'base64'));
      console.log('Mismatch',key,shot.repeat);
      errors.push(key);
      shot.baseImage=undefined;
    }
    if(shot.repeat===false)errors.push('repeat '+key);
    stats.pictures[key]={...shot,image:hash(png)};
    return shot.camera;
  }
  const sample=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>{
    const v=houhaiViewer,r=v.renderer;
    resolve([performance.now(),v.frames,r.info.render.calls,r.info.render.triangles]);
  })));
  for(const [view,gesture] of [['all','pinch'],['super','pan'],['greenCampus','rotate'],['waveArea','pinch'],['waveArea','pan']]){
    const key=view+'-'+gesture;
    await page.evaluate(view=>{
      const v=houhaiViewer;
      if(view==='all'||view==='super')return v.viewTo(view);
      const group=document.getElementById('parcelCategory');
      group.value='重点地块';group.dispatchEvent(new Event('change'));
      const item=document.getElementById('parcelChoice');
      const idx=[...item.options].findIndex(o=>o.value===view);
      if(idx<0)throw Error(view);
      v.review.choose(idx);
    },view);
    await next();
    const start=await picture(key+'-start');
    const offset=await page.evaluate(gesture=>{
      const base=gesture==='pinch'?[[147,415],[243,415]]:gesture==='pan'?[[115,380],[220,460]]:[[115,420]];
      for(let i=0;i<=180;i+=12)for(const dy of [i,-i]){
        if(base.every(([x,y])=>document.elementFromPoint(x,y+dy)===houhaiViewer.renderer.domElement))return dy;
      }
      throw Error('touch targets obstructed');
    },gesture);
    const points=t=>(gesture==='pinch'?[[195-48-96*t,415],[195+48+96*t,415]]:
      gesture==='pan'?[[115+92*t,380+125*t],[220+92*t,460+125*t]]:[[115+140*t,420-92*t]]).map(([x,y])=>[x,y+offset]);
    await touch('touchStart',points(0));
    await next();
    assert.equal(await page.evaluate(()=>houhaiViewer.controls._pointers.length),points(0).length);
    const samples=[];
    for(let half=0;half<2;half++){
      let [last,frame]=await sample();
      const steps=process.env.ATLAS_SOFTWARE?2:12;
      for(let i=1;i<=steps;i++){
        // Deliver each pair in a fixed order. CDP can otherwise coalesce
        // one finger across two frames, changing the pan/zoom trajectory.
        await page.evaluate(points=>{
          const v=houhaiViewer,ids=v.controls._pointers;
          points.forEach(([x,y],id)=>v.renderer.domElement.dispatchEvent(new PointerEvent('pointermove',
            {pointerId:ids[id],pointerType:'touch',buttons:1,clientX:x,clientY:y,bubbles:true})));
        },points((half*steps+i)/(2*steps)));
        let [now,count,calls,triangles]=await sample();
        if(count===frame)[now,count,calls,triangles]=await sample();
        samples.push({ms:now-last,calls,triangles,frames:count-frame});
        last=now;frame=count;
      }
      await picture(key+'-'+half);
    }
    await touch('touchEnd',[]);
    await next();
    const end=await picture(key+'-end');
    assert.notDeepEqual(start,end,key+' gesture ignored');
    if(gesture==='pinch')assert(end[6]>start[6]*2);
    if(gesture==='pan')assert.notDeepEqual(start.slice(3,6),end.slice(3,6));
    const median=k=>samples.map(s=>s[k]).sort((a,b)=>a-b)[samples.length/2];
    stats.motion[key]={medianMs:+median('ms').toFixed(2),meanMs:+(samples.reduce((t,s)=>t+s.ms,0)/samples.length).toFixed(2),
      calls:median('calls'),triangles:median('triangles'),frames:samples.reduce((n,s)=>n+s.frames,0)};
    console.log(key,stats.motion[key]);
  }
  for(const theme of [0,1,2]){
    await page.evaluate(t=>{
      const v=houhaiViewer;v.review.setStage(t);v.review.light(t);v.viewTo('houhai');v.clean(t===1);
    },theme);
    await picture('light-stage-'+theme);
  }
  await page.evaluate(()=>{
    const v=houhaiViewer;v.clean(false);v.review.light(0);
    for(const id of ['showprojects','showbuildings'])document.getElementById(id).click();
  });
  await picture('layers');
  fs.writeFileSync(path.join(out(name),'stats.json'),JSON.stringify(stats,null,2));
  assert.deepEqual(errors,[]);
  if(process.env.ATLAS_COMPARE==='1')console.log('Exact frame matches against unbatched renderer',Object.keys(stats.pictures).length);
  if(ref){
    const before=JSON.parse(fs.readFileSync(path.join(out(ref),'stats.json')));
    assert.equal(stats.model,before.model);assert.deepEqual(stats.setup,before.setup);
    const fields=({camera,view,labels})=>JSON.stringify({camera,view,labels});
    const changed=Object.keys(stats.pictures).filter(key=>fields(stats.pictures[key])!==fields(before.pictures[key]));
    console.log('Camera and label differences',changed,'of',Object.keys(stats.pictures).length);
    assert.deepEqual(changed,[]);
  }
}
(async()=>{
  await new Promise(r=>http.listen(0,'127.0.0.1',r));
  const b=await chromium.launch({executablePath:process.env.ATLAS_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--ignore-gpu-blocklist',...(process.env.ATLAS_SOFTWARE?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:[])]});
  try{await verify(await b.newPage({viewport:{width:390,height:844},deviceScaleFactor:3,isMobile:true,hasTouch:true}))}
  finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>http.close());
