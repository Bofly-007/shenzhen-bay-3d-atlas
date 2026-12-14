const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {gunzipSync}=require('node:zlib');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const dir=path.resolve(__dirname,'../dist/crossings');
const model='深圳湾_全景建筑';
const views={
  walk:[-539,8,280,1,1.75,0,205],
  low:[-532,5,299,.85,.45,-.14,66],
  lexin:[-669,43,-51,1,3.25,.06,253],
  shops:[-1417,23,-92,.21,2.8,1,408],
  theatre:[-1240,20,-24,-.4,.66,1,133],
  sun:[-736,55,-370,1,2.5,.15,373],
  landing:[-545,4,319,.45,1.05,1,44],
  court:[-1440,11,-111,-.23,1.05,1,205],
  plaza:[-732,8,-342,.19,3.35,.95,160]
};
const errors=[];
const folder=path.join(dir,'views');
fs.mkdirSync(folder,{recursive:true});
const pause=page=>page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))));
async function load(browser,version,mobile=false){
  const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1140,height:760},hasTouch:mobile});
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const file=path.join(dir,version,model+'.html');
  const match=fs.readFileSync(file,'utf8').match(/<script id="model-data"[^>]*>([a-zA-Z0-9+/=]+)<\/script>/);
  assert(match&&gunzipSync(Buffer.from(match[1],'base64')).equals(fs.readFileSync(path.join(dir,version,model+'.glb'))));
  await page.goto(pathToFileURL(file).href+'?capture=1',{timeout:110000});
  await page.waitForFunction(()=>window.houhaiViewer?.ready||window.houhaiViewer?.error,null,{timeout:110000});
  assert.equal(await page.evaluate(()=>window.houhaiViewer.stats().inventory),version==='base'?5585:5590);
  await pause(page);
  return page;
}
async function capture(page,name){
  await pause(page);
  const n=await page.evaluate(()=>{
    const c=document.createElement('canvas');c.width=140;c.height=100;
    const ctx=c.getContext('2d');ctx.drawImage(window.houhaiViewer.renderer.domElement,0,0,140,100);
    const data=ctx.getImageData(0,0,140,100);
    return new Set(new Uint32Array(data.data.buffer)).size;
  });
  assert(n>90,name+' blank '+n);
  await page.screenshot({path:path.join(folder,name+'.png'),timeout:60000});
  console.log(name,n);
}
function camera([x,y,z,dx,dy,dz,h]){
  const v=window.houhaiViewer,c=v.camera,r=v.controls;
  v.clean(true);
  r.target.set(x,y,z);
  c.position.set(dx,dy,dz).normalize().multiplyScalar(7500).add(r.target);
  c.left=-h*.75;c.right=h*.75;c.top=h*.5;c.bottom=-h*.5;c.zoom=1;c.lookAt(r.target);c.updateProjectionMatrix();
  r.update();r.dispatchEvent({type:'change'});
  return [...c.projectionMatrix.elements,...c.position.toArray(),...c.quaternion.toArray()];
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  try{
    let baseline={};
    for(const version of ['next','base']){
      const page=await load(browser,version);
      for(const [key,site] of Object.entries(views)){
        const params=await page.evaluate(camera,site);
        if(version==='next')baseline[key]=params;
        else assert.deepEqual(baseline[key],params);
        await capture(page,key+'-'+version);
      }
      if(version==='next'){
        await page.evaluate(()=>{window.houhaiViewer.clean(false);window.houhaiViewer.viewTo('all',true)});
        await page.click('#reviewToggle');
        for(const k of ['skywalk','lexin','poly','sunshine']){
          await page.selectOption('#parcelChoice',k);
          assert.equal(await page.evaluate(()=>window.houhaiViewer.view),'review-'+k);
        }
        await page.selectOption('#parcelCategory','所有候选');
        for(const k of ['Q014','Q039','Q110','Q322']){
          await page.selectOption('#parcelChoice',k);
          assert.match(await page.textContent('#parcelFact'),/初筛时/);
        }
        await page.selectOption('#parcelCategory','重点地块');
        await page.selectOption('#parcelChoice','skywalk');
        await capture(page,'desktop');
        await page.click('#parcelClose');
        const menu=page.locator('select[aria-label="按首字母选择建筑"]');
        await menu.selectOption({label:'中金大厦'});
        assert.equal(await page.textContent('#metricCode'),'I0614');
        assert.match(await page.textContent('#metricHeight'),/估高/);
        await menu.selectOption({label:'深圳保利剧院'});
        assert.equal(await page.textContent('#metricCode'),'B2821');
        for(const k of ['I0610','I0611','I0612','I0613','I0614','B2821','B2813','B2804','B2770','B2771','B2540','B2874','B0483','B2808']){
          await page.evaluate(k=>window.houhaiViewer.findBuilding(k),k);
          await pause(page);
          assert.equal(await page.textContent('#metricCode'),k);
        }
      }
      await page.close();
    }
    const phone=await load(browser,'next',true);
    await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','skywalk');
    assert.equal(await phone.evaluate(()=>window.houhaiViewer.view),'review-skywalk');
    await capture(phone,'phone');
    await phone.click('#reviewToggle');await phone.selectOption('#parcelChoice','poly');
    await capture(phone,'phone-poly');
    await phone.evaluate(()=>window.houhaiViewer.findBuilding('I0610'));
    assert.equal(await phone.textContent('#metricCode'),'I0610');
    await phone.close();
    assert.deepEqual(errors,[]);
    console.log('PASS same cameras, picks, road views, mobile and desktop scenes');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
