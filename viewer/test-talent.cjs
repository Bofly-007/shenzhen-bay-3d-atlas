const {chromium,_electron}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const path=require('node:path'), fs=require('node:fs'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'), {gunzipSync}=require('node:zlib');
const dir=path.resolve(__dirname,'../全景建筑版'), dest=path.resolve(__dirname,'../dist/talent');
const model='深圳湾_全景建筑', file=path.join(dir,model+'.html');
const glb=fs.readFileSync(path.join(dir,model+'.glb'));
const payload=fs.readFileSync(file,'utf8').match(/<script id="model-data"[^>]*>([A-Za-z0-9+/=]+)<\/script>/)[1];
assert(gunzipSync(Buffer.from(payload,'base64')).equals(glb));
const errors=[];
const pause=page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true)))));
async function capture(page,name){
  await pause(page);
  await page.screenshot({path:path.join(dest,name+'.jpg'),quality:91,timeout:50000});
}
async function check(page,mode){
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  if(['desktop','mobile'].includes(mode))await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:100000});
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:140000});
  const info=await page.evaluate(()=>[window.houhaiViewer.error,window.houhaiViewer.stats().inventory,window.houhaiViewer.review.state.total]);
  console.log(mode,info,errors);
  assert(!info[0]);assert.equal(info[1],JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)).toString()).extras.cityIndex.length);assert.equal(info[2],409);
  if(mode==='installed'){
    const hash=await page.evaluate(async()=>{
      const data=await fetch('./model.glb.gz');
      const model=await new Response(data.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',model))).map(x=>x.toString(16).padStart(2,'0')).join('');
    });
    assert.equal(hash,require('node:crypto').createHash('sha256').update(glb).digest('hex'));
  }
  async function site(id){
    await page.evaluate(key=>{
      const api=window.houhaiViewer.review;
      const el=document.getElementById('parcelChoice');
      api.choose([...el.options].findIndex(o=>o.value===key));
    },id);
    await page.waitForFunction(key=>window.houhaiViewer.view==='review-'+key,id,{timeout:10000});
  }
  await page.click('#reviewToggle');
  await site('talentLake');
  await capture(page,mode+'-lake');
  await page.evaluate(()=>window.houhaiViewer.review.open(false));
  if(mode==='desktop'){
    await page.evaluate(()=>window.houhaiViewer.clean(true));
    for(const key of ['talentLake','talentWest','talentSail','talentStar','talentTwin','talentWalk','parkShelter','nanyou','baiduParts','north','eiffel','culturePark']){
      await site(key);
      await capture(page,key);
      console.log(key);
    }
    await site('talentStar');
    await page.evaluate(()=>window.houhaiViewer.review.light(2));
    await capture(page,'star-night');
    await page.evaluate(()=>{window.houhaiViewer.review.light(0);window.houhaiViewer.clean(false)});
    await page.click('#reviewToggle');
    await page.selectOption('#parcelCategory','所有候选');
    await page.selectOption('#parcelChoice','Q072');
    assert.match(await page.textContent('#parcelFact'),/屋面/);
    await page.click('#parcelClose');
  }
  for(const id of ['B2982','B1295','B2538','B2903','B0596']){
    await page.evaluate(k=>window.houhaiViewer.findBuilding(k),id);
    await pause(page);
    assert.equal(await page.textContent('#metricCode'),id);
    assert(await page.textContent('#evidenceGrade'));
    if(id==='B2982' || (id==='B2538'&&mode==='desktop'))await capture(page,mode+id);
  }
  if(mode==='desktop'){
    await page.click('#lookupToggle',{timeout:6000});
    await page.fill('#lookupText','埃菲尔');
    const button=page.locator('#lookupResults button').filter({hasText:'埃菲尔'}).first();
    await button.click({timeout:6500});
    await pause(page);
    assert.equal(await page.textContent('#metricCode'),'B2982');
    await capture(page,'lookup');
    await page.click('#metricClose',{timeout:5000});
    assert(await page.isHidden('#metricPanel'));
    await page.click('#pickBuilding',{timeout:5000});
    const box=await page.locator('#scene canvas').boundingBox();
    const click=await page.evaluate(()=>{
      const v=window.houhaiViewer;
      const p=v.camera.position.clone().set(2409.75,38.35,-1985.82).project(v.camera);
      return [(p.x+1)/2,(1-p.y)/2];
    });
    await page.mouse.click(box.x+box.width*click[0],box.y+box.height*click[1]);
    await pause(page);
    assert(await page.isVisible('#metricPanel'));
    assert.equal(await page.textContent('#metricCode'),'B2982');
  }
  assert.deepEqual(errors,[]);
}
(async()=>{
 fs.mkdirSync(dest,{recursive:true});
 if(process.env.ATLAS_INSTALL_EXE){
   const app=await _electron.launch({executablePath:process.env.ATLAS_INSTALL_EXE,args:['--enable-unsafe-swiftshader'],timeout:70000});
   try{await check(await app.firstWindow({timeout:65000}),process.argv.includes('--portable')?'portable':'installed')}finally{await app.close()}
 }else{
   const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
   try{
     for(const mode of ['desktop','mobile']){
       const page=await browser.newPage({viewport:mode==='desktop'?{width:1140,height:760}:{width:390,height:844},hasTouch:mode==='mobile'});
       await check(page,mode);await page.close();
     }
   }finally{await browser.close()}
 }
 console.log('PASS');
})().catch(e=>{console.error(e,errors);process.exitCode=1});
